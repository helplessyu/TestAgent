"""Numeric run metrics; independent of debug logging and model prompts."""
from collections import defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from functools import wraps
import time

_ACTIVE = ContextVar('run_metrics', default=None)
_STAGE = ContextVar('metrics_stage', default='run')
TOKEN_FIELDS = ('prompt_tokens', 'completion_tokens', 'total_tokens',
                'prompt_cache_hit_tokens', 'prompt_cache_miss_tokens')


def timestamp():
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='milliseconds')


def _reported_usage(value):
    value = value if isinstance(value, dict) else {}
    fields = {k: v for k, v in value.items() if k in TOKEN_FIELDS and type(v) is int and v >= 0}
    cached = (value.get('prompt_tokens_details') or {}).get('cached_tokens') if isinstance(value.get('prompt_tokens_details'), dict) else None
    if 'prompt_cache_hit_tokens' not in fields and type(cached) is int and cached >= 0:
        fields['prompt_cache_hit_tokens'] = cached
    return fields


def _usage(value):
    fields = _reported_usage(value)
    if 'prompt_tokens' in fields and 'completion_tokens' in fields:
        fields.setdefault('total_tokens', fields['prompt_tokens'] + fields['completion_tokens'])
    if 'prompt_tokens' in fields and 'prompt_cache_hit_tokens' in fields:
        miss = fields['prompt_tokens'] - fields['prompt_cache_hit_tokens']
        if miss >= 0:
            fields.setdefault('prompt_cache_miss_tokens', miss)
    return fields


def summarize_calls(calls):
    result = {k: 0 for k in TOKEN_FIELDS}
    result.update(requests=len(calls), requests_with_complete_usage=0,
                  requests_with_partial_usage=0, requests_without_usage=0, failed_requests=0,
                  field_coverage={k: 0 for k in TOKEN_FIELDS})
    for call in calls:
        usage = _usage(call.get('usage'))
        for key, value in usage.items():
            result[key] += value
            result['field_coverage'][key] += 1
        category = ('requests_with_complete_usage' if all(k in usage for k in TOKEN_FIELDS[:3])
                    else 'requests_with_partial_usage' if usage else 'requests_without_usage')
        result[category] += 1
        result['failed_requests'] += bool(call.get('failed'))
    result['usage_complete'] = result['requests_with_complete_usage'] == len(calls) and not result['failed_requests']
    return result


class RunMetrics:
    def __init__(self):
        self.started_at, self.ended_at = timestamp(), None
        self.started = time.monotonic()
        self.duration_seconds = None
        self.calls, self.stage_timings = [], defaultdict(float)

    def finish(self):
        if self.ended_at is None:
            self.ended_at = timestamp()
            self.duration_seconds = round(time.monotonic() - self.started, 3)

    def snapshot(self):
        by_stage, by_service = defaultdict(list), defaultdict(list)
        for call in self.calls:
            by_stage[call['stage']].append(call)
            by_service[call['service']].append(call)
        return {'started_at': self.started_at, 'ended_at': self.ended_at,
                'duration_seconds': self.duration_seconds if self.ended_at else round(time.monotonic() - self.started, 3),
                'stage_timings': {k: round(v, 3) for k, v in self.stage_timings.items()},
                'model_usage': summarize_calls(self.calls),
                'by_stage': {k: summarize_calls(v) for k, v in by_stage.items()},
                'by_service': {k: summarize_calls(v) for k, v in by_service.items()},
                'model_calls': [{k: v for k, v in c.items() if k != '_started'} for c in self.calls]}


@contextmanager
def collect_metrics():
    tracker = RunMetrics()
    token = _ACTIVE.set(tracker)
    try:
        yield tracker
    finally:
        tracker.finish()
        _ACTIVE.reset(token)


def start_model_request(service, model=None):
    tracker = _ACTIVE.get()
    if tracker is None:
        return None
    call = {'service': service, 'model': model, 'stage': _STAGE.get(), 'usage': {},
            'failed': False, 'completed': False, 'duration_seconds': None, '_started': time.monotonic()}
    tracker.calls.append(call)
    return call


def observe_usage(call, usage):
    if call is not None:
        # Streaming usage is cumulative; replace fields, never sum chunks.
        update = _reported_usage(usage)
        previous = call['usage']
        for dependent, sources in [('total_tokens', ('prompt_tokens', 'completion_tokens')),
                                   ('prompt_cache_miss_tokens', ('prompt_tokens', 'prompt_cache_hit_tokens'))]:
            if dependent not in update and any(k in update and update[k] != previous.get(k) for k in sources):
                previous.pop(dependent, None)
        previous.update(update)


def finish_model_request(call, *, failed=False, completed=True):
    if call is not None:
        call.update(failed=failed, completed=completed,
                    duration_seconds=round(time.monotonic() - call['_started'], 3))


def tracked_node(name, function):
    @wraps(function)
    def invoke(*args, **kwargs):
        tracker = _ACTIVE.get()
        token = _STAGE.set(name)
        started = time.monotonic()
        try:
            return function(*args, **kwargs)
        finally:
            if tracker is not None:
                tracker.stage_timings[name] += time.monotonic() - started
            _STAGE.reset(token)
    return invoke


def aggregate_metrics(values):
    values = list(values)
    known = [v for v in values if isinstance(v, dict)]
    calls = [call for v in known for call in v.get('model_calls', [])]
    by_stage, by_service, timings = defaultdict(list), defaultdict(list), defaultdict(float)
    for call in calls:
        by_stage[call['stage']].append(call)
        by_service[call['service']].append(call)
    for value in known:
        for stage, seconds in value.get('stage_timings', {}).items():
            timings[stage] += seconds
    usage = summarize_calls(calls)
    missing = len(values) - len(known)
    usage['usage_complete'] = usage['usage_complete'] and not missing
    return {'case_duration_seconds': round(sum(v.get('duration_seconds') or 0 for v in known), 3),
            'unmetered_cases': missing, 'model_usage': usage,
            'stage_timings': {k: round(v, 3) for k, v in timings.items()},
            'by_stage': {k: summarize_calls(v) for k, v in by_stage.items()},
            'by_service': {k: summarize_calls(v) for k, v in by_service.items()}}
