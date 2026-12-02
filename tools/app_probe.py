"""Optional case-owned application operations and observations for the data Agent."""
import json
import math
import re
from uuid import UUID

from config import _settings
from contracts.data_plan import sql_literal
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.state_store import write_json
from tools.application_api import ApplicationAPI


CATALOG = {
    'card': {
        'create': {'id': 'case-owned parent list ID', 'required': ['name', 'position'],
                   'optional': ['description']},
        'update': {'id': 'case-owned card ID', 'optional': ['name', 'description', 'position', 'listId'],
                   'note': 'Moving to another case-owned list requires listId and position.'},
        'delete': {'id': 'case-owned card ID'},
    },
    'list': {
        'create': {'id': 'case-owned parent board ID', 'required': ['name', 'position', 'isCollapsed'],
                   'optional': ['isCompleted']},
        'update': {'id': 'case-owned list ID', 'optional': ['name', 'position', 'isCollapsed', 'isCompleted']},
        'delete': {'id': 'case-owned list ID'},
    },
}

UNCERTAIN_MESSAGE = ('停止调用所有工具，不再探查或重试；立即返回 '
                     '{"status":"FAIL","reason":"说明本次探查失败及结果未确认的原因"}。')


class ApplicationProbe:
    def __init__(self, environment, context):
        self.environment, self.context = environment, context
        self.owner, self.creator = str(UUID(context.lease_id or context.run_id)), str(UUID(context.run_id))
        self.path = context.evidence_dir / 'app-probe.json'
        self.record = json.loads(self.path.read_text(encoding='utf-8')) if self.path.exists() else {
            'owner': self.owner, 'creator': self.creator, 'requests': []}
        if (self.record['owner'], self.record['creator']) != (self.owner, self.creator):
            raise ValueError('Application probe evidence belongs to another case')

    @staticmethod
    def validate(args):
        try:
            ApplicationProbe._validate(args)
        except (ValueError, TypeError, OverflowError) as error:
            raise ApplicationProbe._argument_error(error, args) from None

    @staticmethod
    def _argument_error(error, args):
        if '正确调用示例：' in str(error):
            return error
        action = args.get('action') if isinstance(args, dict) else None
        action = action if isinstance(action, str) else None
        resource = args.get('resource') if isinstance(args, dict) else None
        resource = resource if isinstance(resource, str) and resource in CATALOG else 'card'
        if action in {'create', 'update', 'delete'}:
            example = {'action': action, 'resource': resource, 'id': '123'}
            if action != 'delete':
                example['values'] = {'name': 'Probe'}
            if action == 'create':
                example['values']['position'] = 65535
                if resource == 'list':
                    example['values']['isCollapsed'] = False
            elif action == 'update' and resource == 'card' and isinstance(args.get('values'), dict) and 'listId' in args['values']:
                example['values'] = {'listId': '456', 'position': 65535}
            examples = [example]
        elif action == 'observe':
            examples = [{'action': 'observe', 'table': 'card', 'id': '123'}]
        else:
            examples = [{'action': 'catalog'}, {'action': 'catalog', 'resource': resource}]
        return ValueError(str(error) + '；示例中的 ID 须替换为本用例真实 ID。正确调用示例：'
                          + json.dumps(examples, ensure_ascii=False))

    @staticmethod
    def _validate(args):
        if not isinstance(args, dict):
            raise ValueError('Expected application probe arguments')
        action = args.get('action')
        if action == 'catalog':
            if set(args) - {'action', 'resource'} or ('resource' in args and (
                    not isinstance(args['resource'], str) or args['resource'] not in CATALOG)):
                raise ValueError('catalog accepts only action and optional resource=card/list')
            return
        if action == 'observe' and set(args) == {'action', 'table', 'id'}:
            if not isinstance(args['table'], str) or not re.fullmatch('[a-z][a-z0-9_]*', args['table']):
                raise ValueError('Invalid table')
        elif action in {'create', 'update', 'delete'} and args.get('resource') in CATALOG:
            expected = {'action', 'resource', 'id'} | ({'values'} if action != 'delete' else set())
            if set(args) != expected:
                raise ValueError('Use only the documented operation arguments')
            contract = CATALOG[args['resource']][action]
            values = args.get('values', {})
            if not isinstance(values, dict) or (action != 'delete' and not values):
                raise ValueError('values must contain documented fields')
            if set(values) - set(contract.get('required', []) + contract.get('optional', [])):
                raise ValueError('Unsupported application field; consult catalog')
            if set(contract.get('required', [])) - set(values):
                raise ValueError('Missing required application fields; consult catalog')
            for key, value in values.items():
                if key == 'listId':
                    ApplicationProbe._id(value)
                    if 'position' not in values:
                        raise ValueError('Moving a card requires position')
                elif key == 'position':
                    if type(value) not in (int, float) or not math.isfinite(value):
                        raise ValueError('position must be finite')
                elif key.startswith('is'):
                    if type(value) is not bool:
                        raise ValueError(key + ' must be boolean')
                elif not (key == 'description' and value is None):
                    if not isinstance(value, str) or not value.strip() or len(value) > 1000:
                        raise ValueError(key + ' must be a nonempty string of at most 1000 characters')
        else:
            raise ValueError('Use catalog, create, update, delete or observe; no arbitrary API requests')
        ApplicationProbe._id(args.get('id'))

    @staticmethod
    def _id(value):
        if not isinstance(value, str) or not re.fullmatch('[1-9][0-9]{0,18}', value) or int(value) > 2**63 - 1:
            raise ValueError('ID must be a positive bigint decimal string')

    def _predicate(self):
        return (f"r.run_id='{self.owner}'::uuid AND r.creator_run_id='{self.creator}'::uuid "
                'AND NOT r.retired')

    def _owned(self, table, row_id, *, present=True):
        self._id(row_id)
        if not re.fullmatch('[a-z][a-z0-9_]*', table):
            raise ValueError('Invalid registered table')
        join = f' JOIN public."{table}" t ON t.id=r.row_id' if present else ''
        valid = self.environment.query('SELECT EXISTS (SELECT 1 FROM e2e_rope.resources r' + join
            + ' WHERE ' + self._predicate() + f' AND r.table_name={sql_literal(table)} AND r.row_id={row_id})::text;')
        if valid != 'true':
            raise ValueError('Target/reference must be an existing record owned by this case')

    def _registry(self):
        rows = set()
        for offset in range(0, 501, 20):
            page = json.loads(self.environment.query(
                "SELECT coalesce(json_agg(x),'[]'::json)::text FROM (SELECT table_name,row_id::text AS id "
                'FROM e2e_rope.resources r WHERE ' + self._predicate()
                + f' ORDER BY table_name,row_id LIMIT 20 OFFSET {offset}) x;'))
            rows.update((row['table_name'], row['id']) for row in page)
            if len(rows) > 500:
                raise ValueError('Application probe registration budget exceeded')
            if len(page) < 20:
                return rows
        raise ValueError('Application probe registration budget exceeded')

    def _row(self, table, row_id):
        if table in {'session', 'user_account', 'user_prefs'}:
            return {'omitted': 'authentication data'}
        columns = self.environment.table_structure(table)['columns']
        rows = self.environment.case_data.sample_rows(table, columns, context=self.context,
                                                     sample_filter=('id', row_id))
        return rows[0] if rows else None

    @property
    def unsettled(self):
        return any(r['status'] != 'PASS' for r in self.record['requests'])

    def _changes(self, before, args, target_before):
        new = sorted(self._registry() - before)
        return {'target_before': target_before,
                'target_after': None if args['action'] == 'create' else self._row(args['resource'], args['id']),
                'new_records': [{'table': table, 'id': row_id, 'row': self._row(table, row_id)}
                                for table, row_id in new[:20]],
                'additional_records': [{'table': table, 'id': row_id} for table, row_id in new[20:]],
                'scope': 'New case-owned registrations and target snapshots; not all application side effects.'}

    @staticmethod
    def _compact(evidence, args):
        """Model view only; keep full snapshots and responses in the local journal."""
        target = {'table': args['resource']}
        row_id = args['id'] if args['action'] != 'create' else None
        if args['action'] == 'create' and 'response' in evidence:
            response = evidence['response']
            if not isinstance(response, dict) or not isinstance(response.get('item'), dict):
                raise ValueError('Application create response has no verified target ID')
            row_id = response['item'].get('id')
            ApplicationProbe._id(row_id)
        if row_id is not None:
            target['id'] = row_id
        if args['action'] != 'create' and 'target_after' in evidence:
            target['exists'] = evidence['target_after'] is not None
        result = {'target': target, 'new_records': []}
        for record in evidence.get('new_records', []):
            if record['table'] == 'session':
                continue
            item = {'table': record['table'], 'id': record['id']}
            row = record.get('row')
            if isinstance(row, dict):
                # Project columns, never prune values inside business JSON (including nulls).
                fields = {key: value for key, value in row.items()
                          if (key in {'name', 'type', 'scope', 'data', '__sample_omitted__', 'reason'}
                              or key.endswith('_id')) and (value is not None or key == 'data')}
                if fields:
                    item['row'] = fields
            result['new_records'].append(item)
        additional = [row for row in evidence.get('additional_records', []) if row['table'] != 'session']
        if additional:
            result['additional_records'] = additional
        return result

    def run(self, args):
        entry = None
        try:
            self.validate(args)
            if args['action'] == 'catalog':
                history = []
                for request in self.record['requests']:
                    if 'resource' in args and request['arguments'].get('resource') != args['resource']:
                        continue
                    observed = request.get('result', request.get('observed_after_failure', {}))
                    summary = {'arguments': {key: value for key, value in request['arguments'].items() if key != 'values'},
                        'status': request['status'],
                        'phase': request.get('phase'), 'cause': request.get('error_code'),
                        'records': [{'table': row['table'], 'id': row['id']}
                                    for row in [*observed.get('new_records', []), *observed.get('additional_records', [])]
                                    if row['table'] != 'session'],
                        'observation_error': request.get('observation_error')}
                    history.append({key: value for key, value in summary.items() if value is not None})
                catalog = {args['resource']: CATALOG[args['resource']]} if 'resource' in args else CATALOG
                data = {**catalog, 'previous_requests': history}
                if self.unsettled:
                    data['instruction'] = UNCERTAIN_MESSAGE
                return {'ok': True, 'data': data}
            if args['action'] == 'observe':
                self._owned(args['table'], args['id'], present=False)
                return {'ok': True, 'data': self._row(args['table'], args['id'])}
            if self.unsettled:
                raise ValueError('Unsettled application probe')
            if len(self.record['requests']) >= 12:
                raise ValueError('Application probe mutation budget exhausted')
            env, action, resource = self.environment, args['action'], args['resource']
            state = env.ensure()
            worker, account = state.get('worker', {}), env.case_account
            if (self.context.resource_plan is not None or worker.get('sandbox') is not True
                    or not isinstance(account, dict) or account['user_id'] != worker.get('user_id')):
                raise ValueError('Application probes require an unrestricted current-case sandbox actor')
            self._owned('user_account', worker['user_id'])
            parent = 'list' if resource == 'card' else 'board'
            self._owned(parent if action == 'create' else resource, args['id'])
            values = args.get('values')
            if values and 'listId' in values:
                self._owned('list', values['listId'])
            token = env.resources.browser_owner_token(self.context)
            if not token:
                raise ValueError('Signed application ownership is required')
            env.resources.verify_parallel_target(env.resources.signing_key or _settings().get('E2E_ROPE_SIGNING_KEY'))
            before = self._registry()
            target_before = None if action == 'create' else self._row(resource, args['id'])
            entry = {'arguments': args, 'status': 'STARTED', 'phase': 'login'}
            self.record['requests'].append(entry)
            write_json(self.record, self.path)
            headers = {'Cookie': 'e2eRopeOwner=' + token}
            app = state['app']
            public = ApplicationAPI('4gaBoards', app['baseUrl'], headers=headers, timeout=15)
            access = public.request('POST', '/api/access-tokens', {
                'emailOrUsername': app['username'], 'password': app['password']})['item']
            api = ApplicationAPI('4gaBoards', app['baseUrl'],
                                 headers={**headers, 'Authorization': 'Bearer ' + access}, timeout=15)
            method = {'create': 'POST', 'update': 'PATCH', 'delete': 'DELETE'}[action]
            path = (f'/api/{parent}s/{args["id"]}/{resource}s' if action == 'create'
                    else f'/api/{resource}s/{args["id"]}')
            operation_failed = False
            try:
                entry['phase'] = 'operation'
                response = api.request(method, path, values)
            except Exception:
                operation_failed = True
                raise
            finally:
                try:
                    if not operation_failed:
                        entry['phase'] = 'logout'
                    api.request('DELETE', '/api/access-tokens/me')
                except IntegrationError as error:
                    entry['logout_error'] = error.code
                    if not operation_failed:
                        raise
            entry['phase'] = 'observation'
            result = {'response': response, **self._changes(before, args, target_before)}
            compact = self._compact(result, args)
            entry.update(status='PASS', result=result)
            return {'ok': True, 'data': compact}
        except (ValueError, IntegrationError, IntegrationNotConfigured, KeyError, TypeError) as error:
            if entry is not None:
                entry.update(status='UNCERTAIN', error=type(error).__name__, error_code=getattr(error, 'code', None))
                try:
                    entry['observed_after_failure'] = self._changes(before, args, target_before)
                except (ValueError, IntegrationError, KeyError, TypeError):
                    entry['observation_error'] = 'Unable to verify all post-request records'
            uncertain = self.unsettled
            details = {'code': 'PROBE_UNCERTAIN' if uncertain else 'PROBE_REJECTED',
                       'phase': entry.get('phase') if entry else 'validation',
                       'message': UNCERTAIN_MESSAGE if uncertain else str(self._argument_error(error, args)) if isinstance(error, ValueError)
                       else 'Application probe unavailable; do not retry writes.'}
            if getattr(error, 'code', None):
                details['cause'] = error.code
            result = {'ok': False, 'error': details}
            if entry is not None and 'observed_after_failure' in entry:
                result['observations'] = self._compact(entry['observed_after_failure'], args)
            return result
        finally:
            if entry is not None:
                try:
                    write_json(self.record, self.path)
                except OSError:
                    entry.update(status='UNCERTAIN', error_code='EVIDENCE_WRITE_FAILED')
                    raise
