"""Temporary probe data under a document lease, separate from the SQL candidate."""
from dataclasses import replace
from uuid import uuid4

from exceptions import IntegrationError, IntegrationNotConfigured
from adapters import get_platform
from runtime.state_store import write_json


class PlanningProbeScope:
    def __init__(self, environment, context, directory):
        self.environment = environment
        self.context = replace(context, run_id=str(uuid4()), case_id=context.case_id + '#probe',
                               lease_id=context.lease_id or context.run_id, evidence_dir=directory)
        self.path = directory / 'probe-scope.json'
        self.target, self.sandbox = None, None
        self.record = {'run_id': self.context.lease_id, 'creator_run_id': self.context.run_id,
                       'status': 'NOT_REQUIRED'}

    def start(self):
        if self.target is not None:
            return
        if self.sandbox is not None:
            raise IntegrationError('Planning probe', 'PROBE_INITIALIZATION_FAILED')
        resources = self.environment.resources
        if (resources.lease_run != self.context.lease_id or not resources.signing_key
                or resources.pending_probe is not None or resources.data_control is None
                or resources.data_control.record.get('scope') != 'tagged_database_writes'):
            raise IntegrationNotConfigured('临时探查需要当前文档租约、DATA_CONTROL_SIGNING_KEY 和空闲探查身份')
        resources.verify_parallel_target(resources.signing_key)
        self.sandbox = get_platform(self.environment).create_sandbox(self.environment, self.context)
        resources.pending_probe = self.context
        self.record['status'] = 'PREPARING'
        write_json(self.record, self.path)
        try:
            self.target = self.sandbox.open_case(self.context)
            self.record.update(status='ACTIVE', target=self.target)
        except Exception as error:
            self.record.update(status='DIRTY', error=str(error))
            raise
        finally:
            write_json(self.record, self.path)

    def close(self, *, stopped):
        if not stopped:
            self.environment.resources.pending_probe = self.context
            self.record.update(status='DIRTY', error='探查工具或浏览器未确认停止')
            write_json(self.record, self.path)
            raise IntegrationError('Planning probe', 'PROBE_STOP_NOT_CONFIRMED')
        if self.sandbox is None:
            return
        try:
            self.sandbox.close()
        except Exception as error:
            self.record.update(status='DIRTY', error=str(error))
            write_json(self.record, self.path)
            raise IntegrationError('Planning probe', 'PROBE_CLEANUP_NOT_VERIFIED') from error
        self.record['status'] = 'CLEAN'
        write_json(self.record, self.path)
        self.environment.resources.pending_probe = None
