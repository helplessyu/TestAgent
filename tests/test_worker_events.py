import json
import sys
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from exceptions import IntegrationError
from tools.opencode_process import OpenCodeProcess


class LiveWorkerEventsTests(TestCase):
    def test_read_handle_failure_closes_the_temporary_writer(self):
        from runtime.worker_events import WorkerEvents
        writer = tempfile.NamedTemporaryFile(mode='w+b')
        self.addCleanup(writer.close)
        with patch('runtime.worker_events.tempfile.NamedTemporaryFile', return_value=writer), \
                patch('builtins.open', side_effect=OSError('read handle unavailable')):
            with self.assertRaises(OSError):
                WorkerEvents(lambda event: None)
        self.assertTrue(writer.closed)

    def test_partial_utf8_and_json_lines_are_delivered_exactly_once(self):
        from runtime.worker_events import WorkerEvents
        seen = []
        stream = WorkerEvents(seen.append)
        self.addCleanup(stream.close)
        expected = {'type': 'step_start', 'text': '描述'}
        data = json.dumps(expected, ensure_ascii=False).encode('utf-8')
        cut = data.index('描'.encode('utf-8')) + 1
        stream.writer.write(data[:cut]); stream.writer.flush(); stream.poll()
        self.assertEqual(seen, [])
        stream.writer.write(data[cut:] + b'\n'); stream.writer.flush(); stream.poll()
        self.assertEqual(seen, [expected])
        self.assertEqual(stream.finish(), data.decode('utf-8') + '\n')
        self.assertEqual(seen, [expected])

    def runner(self):
        runner = OpenCodeProcess()
        runner.config = SimpleNamespace(timeout=4)
        runner._abort_event = threading.Event()
        return runner

    def test_events_arrive_before_exit_with_large_stdin_and_complete_output(self):
        runner = self.runner()
        with tempfile.TemporaryDirectory() as directory:
            ack = Path(directory) / 'ack'
            seen = []
            def event(value):
                seen.append(value['type'])
                if value['type'] == 'step_start':
                    ack.write_text('received')
            runner._on_worker_event = event
            script = ('import json,pathlib,sys,time; data=sys.stdin.read(); '
                      'print(json.dumps({"type":"step_start"}),flush=True); '
                      'p=pathlib.Path(sys.argv[1]); end=time.monotonic()+2; '
                      'exec("while not p.exists() and time.monotonic()<end: time.sleep(.01)"); '
                      'print(json.dumps({"type":"text","value":"delivered" if p.exists() else "missed",'
                      '"size":len(data),"unicode":"描述"})); sys.stderr.write("diagnostic\\n")')
            with patch.object(runner, '_command', return_value=[sys.executable, '-X', 'utf8', '-c', script, str(ack)]), \
                    patch('tools.opencode_process.prepare_dependencies'):
                stdout, stderr, code = runner._execute('x' * 25000, Path(directory), {}, {})
            values = [json.loads(line) for line in stdout.splitlines()]
            self.assertEqual(code, 0)
            self.assertEqual(values[-1]['value'], 'delivered')
            self.assertEqual(values[-1]['size'], 25000)
            self.assertEqual(values[-1]['unicode'], '描述')
            self.assertEqual(seen, ['step_start', 'text'])
            self.assertIn('diagnostic', stderr)

    def test_live_event_abort_keeps_partial_stdout_stderr_and_cause(self):
        runner = self.runner()
        def event(value):
            runner._abort_cause = 'INITIALIZATION_FAILED'
            runner._abort_event.set()
        runner._on_worker_event = event
        script = ('import json,sys,time; sys.stdin.read(); sys.stderr.write("diagnostic\\n"); '
                  'sys.stderr.flush(); print(json.dumps({"type":"step_start"}),flush=True); time.sleep(60)')
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(runner, '_command', return_value=[sys.executable, '-c', script]), \
                patch('tools.opencode_process.prepare_dependencies'):
            with self.assertRaises(IntegrationError) as caught:
                runner._execute('input', Path(directory), {}, {})
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        self.assertEqual(caught.exception.cause, 'INITIALIZATION_FAILED')
        self.assertEqual(json.loads(caught.exception.stdout)['type'], 'step_start')
        self.assertIn('diagnostic', caught.exception.stderr)

    def test_completed_tool_round_stops_worker_without_waiting_for_final_text(self):
        runner = self.runner()
        runner._worker_complete_event = threading.Event()
        runner._on_worker_event = lambda event: runner._worker_complete_event.set()
        script = ('import json,sys,time; sys.stdin.read(); sys.stderr.write("diagnostic\\n"); '
                  'sys.stderr.flush(); print(json.dumps({"type":"step_finish"}),flush=True); time.sleep(60)')
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(runner, '_command', return_value=[sys.executable, '-c', script]), \
                patch('tools.opencode_process.prepare_dependencies'):
            stdout, stderr, code = runner._execute('input', Path(directory), {}, {})
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stdout)['type'], 'step_finish')
        self.assertIn('diagnostic', stderr)

    def test_unconfirmed_completion_stop_remains_an_error(self):
        runner = self.runner()
        runner._worker_complete_event = threading.Event()
        runner._on_worker_event = lambda event: runner._worker_complete_event.set()
        stop = runner._stop
        def unconfirmed(process, job):
            stop(process, job)
            raise IntegrationError('OpenCode', 'STOP_NOT_CONFIRMED')
        script = ('import json,sys,time; sys.stdin.read(); '
                  'print(json.dumps({"type":"step_finish"}),flush=True); time.sleep(60)')
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(runner, '_command', return_value=[sys.executable, '-c', script]), \
                patch('tools.opencode_process.prepare_dependencies'), \
                patch.object(runner, '_stop', side_effect=unconfirmed) as stopping:
            with self.assertRaisesRegex(IntegrationError, 'STOP_NOT_CONFIRMED'):
                runner._execute('input', Path(directory), {}, {})
            stopping.assert_called_once()
