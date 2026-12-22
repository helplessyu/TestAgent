from tests.support import cleanup_sql
import json
import os
from dataclasses import replace
from runtime.state_store import write_json
from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import validate_data_plan

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch


class CaseBoundaryTests(unittest.TestCase):

    def test_record_write_retries_when_windows_temporarily_locks_destination(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / 'state.json'
            write_json({'attempt': 1}, output)
            replace_file = os.replace
            error = PermissionError('sharing violation')
            error.winerror = 32
            with patch('runtime.state_store.os.replace') as replace:
                def retry_once(source, target):
                    if replace.call_count == 1:
                        raise error
                    return replace_file(source, target)

                replace.side_effect = retry_once
                write_json({'attempt': 2}, output)
                self.assertEqual(replace.call_count, 2)
            self.assertEqual(json.loads(output.read_text(encoding='utf-8')), {'attempt': 2})


    def test_child_can_borrow_but_cannot_release_parent_lease(self):
        with TemporaryDirectory() as directory, patch('tools.data_control.DataControl._cleanup_files'):
            env=DirectEnvironment(); env.resources.lock=Path(directory)/'lease.json'; env.state={'app':{}}
            parent=RunContext('11111111-1111-4111-8111-111111111111','shared',Path(directory))
            child=RunContext('22222222-2222-4222-8222-222222222222','case',Path(directory),lease_id=parent.run_id)
            env.query=Mock(side_effect=[json.dumps({'run_id':parent.run_id,'status':'ACTIVE'}),
                                       json.dumps({'run_id':parent.run_id,'creator_run_id':child.run_id,'status':'ACTIVE'}),
                                       json.dumps({'run_id':parent.run_id,'creator_run_id':child.run_id,'status':'CLEAN','remaining':0}),
                                       json.dumps({'run_id':parent.run_id,'status':'CLEAN','remaining':0})])
            env.resources.acquire(parent); env.resources.acquire(child); env.resources.release(child)
            self.assertTrue(env.resources.lock.exists())
            with self.assertRaises(Exception):
                env.resources.acquire(replace(child,lease_id=None))
            env.resources.release(parent)
            self.assertFalse(env.resources.lock.exists())

    def test_policy_exposes_tables_for_data_control_scoped_verification(self):
        marker='11111111-1111-4111-8111-111111111111'
        plan={'setupSql':f"INSERT INTO public.items (name) VALUES ('base-{marker}');",
              'teardownSql':cleanup_sql('items'),'expectedSetupRows':1}
        value=validate_data_plan(plan,marker,{'items'})
        self.assertEqual(value['tables'], ['items'])
