import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

RUN = '11111111-1111-4111-8111-111111111111'


class MediaCleanupTests(TestCase):
    def test_media_cleanup_is_called_without_an_attachment_mapping(self):
        from tools.data_control import DataControl
        from types import SimpleNamespace
        env=Mock()
        from adapters import load_platform
        env.platform = load_platform('4gaboards')
        data_control=DataControl(env,SimpleNamespace(run_id=RUN,evidence_dir=Path('.')))
        with patch('config._settings',return_value={}), patch('adapters.fourgaboards.media_cleanup.cleanup_media') as media:
            data_control._cleanup_files()
        media.assert_called_once_with(env,{},RUN,None)

    def test_both_kinds_and_replaced_directories_removed_before_confirmation(self):
        from adapters.fourgaboards.media_cleanup import cleanup_media
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            avatar, background = root / 'avatars', root / 'backgrounds'
            avatar.mkdir(); background.mkdir()
            for folder, name in ((avatar, 'old'), (avatar, 'new'), (background, 'image')):
                (folder / name).mkdir(); (folder / name / 'original.png').write_bytes(b'owned')
            (avatar / 'unrelated').mkdir()
            rows = [{'kind': kind, 'dirname': name, 'shared': False} for kind, name in
                    [('avatar', 'old'), ('avatar', 'new'), ('background', 'image')]]
            env = Mock()
            def query(sql):
                if 'confirm_media_cleanup' in sql:
                    self.assertFalse((avatar / 'old').exists())
                    self.assertFalse((avatar / 'new').exists())
                    self.assertFalse((background / 'image').exists())
                    return RUN
                return json.dumps(rows)
            env.query.side_effect = query
            cleanup_media(env, {'E2E_USER_AVATAR_ROOT': str(avatar),
                                'E2E_PROJECT_BACKGROUND_ROOT': str(background)}, RUN)
            self.assertTrue((avatar / 'unrelated').is_dir())

    def test_missing_mapping_shared_and_invalid_paths_never_confirm(self):
        from adapters.fourgaboards.media_cleanup import cleanup_media
        for row in ({'kind':'avatar','dirname':'owned','shared':False},
                    {'kind':'avatar','dirname':'../escape','shared':False},
                    {'kind':'avatar','dirname':'owned','shared':True}):
            env = Mock(); env.query.return_value = json.dumps([row])
            with self.subTest(row=row), self.assertRaises(ValueError):
                cleanup_media(env, {}, RUN)
            self.assertEqual(env.query.call_count, 1)

    def test_link_in_later_target_prevents_all_deletions(self):
        from adapters.fourgaboards.media_cleanup import cleanup_media
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'owned').mkdir(); (root / 'link').mkdir()
            env = Mock(); env.query.return_value = json.dumps([
                {'kind':'avatar','dirname':name,'shared':False} for name in ('owned','link')])
            original = Path.is_symlink
            with patch.object(Path,'is_symlink',lambda p: p.name == 'link' or original(p)):
                with self.assertRaises(ValueError):
                    cleanup_media(env, {'E2E_USER_AVATAR_ROOT': str(root)}, RUN)
            self.assertTrue((root / 'owned').exists())
            self.assertEqual(env.query.call_count, 1)

    def test_bad_confirmation_is_failure_even_when_files_already_absent(self):
        from adapters.fourgaboards.media_cleanup import cleanup_media
        with TemporaryDirectory() as tmp:
            env = Mock(); env.query.side_effect = [json.dumps([
                {'kind':'background','dirname':'already-gone','shared':False}]), 'wrong']
            with self.assertRaises(RuntimeError):
                cleanup_media(env, {'E2E_PROJECT_BACKGROUND_ROOT': tmp}, RUN)

    def test_container_failure_or_unverified_mount_never_confirms(self):
        import subprocess
        from adapters.fourgaboards.media_cleanup import cleanup_media
        row = {'kind':'avatar','dirname':'owned','shared':False}
        for effect in (subprocess.CalledProcessError(1,'docker'), Mock(stdout='[]')):
            env=Mock(); env.query.return_value=json.dumps([row])
            with patch('runtime.file_storage.subprocess.run') as execute:
                if isinstance(effect, Exception): execute.side_effect=effect
                else: execute.return_value=effect
                with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                    cleanup_media(env, {'E2E_FILE_STORAGE_CONTAINER':'4gaBoards'}, RUN)
            self.assertEqual(env.query.call_count,1)


@skipUnless(os.environ.get('E2E_MEDIA_INTEGRATION')=='1', 'opt-in real database and image storage')
class LiveMediaCleanupTests(TestCase):
    def test_image_history_and_real_volume_files_are_reclaimed(self):
        import subprocess
        from uuid import uuid4
        from schemas import RunContext
        from tools.direct_environment import DirectEnvironment
        from adapters.fourgaboards.sandbox import DocumentSandbox
        from config import _settings
        from contracts.data_plan import sql_literal
        from adapters.fourgaboards.media_cleanup import STORAGE
        container=_settings()['E2E_FILE_STORAGE_CONTAINER']
        owner,case=str(uuid4()),str(uuid4())
        names=[str(uuid4()) for _ in range(3)]
        controls=[str(uuid4()),str(uuid4())]
        paths=[{'root':STORAGE[k][1],'dirname':name} for k,name in
               [('avatar',names[0]),('avatar',names[1]),('background',names[2]),
                ('avatar',controls[0]),('background',controls[1])]]
        def node(script,payload):
            return subprocess.run(['docker','exec','-i',container,'node','-e',script],
                input=json.dumps(payload),capture_output=True,text=True,check=True,timeout=30).stdout
        create="""const fs=require('fs'),p=require('path');for(const t of JSON.parse(fs.readFileSync(0,'utf8'))){
          if(!['/app/public/user-avatars','/app/public/project-background-images'].includes(t.root)
             || !/^[a-f0-9-]{36}$/.test(t.dirname))throw Error('unsafe');
          const d=p.join(t.root,t.dirname);fs.mkdirSync(d);fs.writeFileSync(p.join(d,'original.png'),'owned fixture');} """
        check="""const fs=require('fs'),p=require('path');process.stdout.write(JSON.stringify(
          JSON.parse(fs.readFileSync(0,'utf8')).map(t=>fs.existsSync(p.join(t.root,t.dirname)))));"""
        with TemporaryDirectory() as tmp:
            env=DirectEnvironment()
            context=RunContext(case,'media#1',Path(tmp)/'case',lease_id=owner)
            context.evidence_dir.mkdir()
            sandbox=DocumentSandbox(env,RunContext(owner,'media',Path(tmp)))
            created=False
            try:
                sandbox.open(); target=sandbox.open_case(context)
                node(create,paths); created=True
                def image(name): return sql_literal(json.dumps({'dirname':name,'extension':'png'}))+'::jsonb'
                for name in names[:2]:
                    env.resources.execute_setup(f"UPDATE public.user_account SET avatar={image(name)} WHERE id={target['user_id']};",context)
                env.resources.execute_setup(f"UPDATE public.user_account SET avatar=NULL WHERE id={target['user_id']};"
                    f"UPDATE public.project SET background_image={image(names[2])} WHERE id={target['project_id']};",context)
                self.assertEqual(env.query(f"SELECT count(*)::text FROM data_control.media_files WHERE run_id='{owner}'::uuid AND NOT cleaned;"),'3')
                foreign=str(uuid4())
                env.resources.execute_setup(f"INSERT INTO data_control.media_files(run_id,creator_run_id,kind,dirname) "
                          f"VALUES('{owner}'::uuid,'{foreign}'::uuid,'avatar','{names[0]}');",context)
                try:
                    with self.assertRaises(ValueError):
                        env.resources.data_control._cleanup_files(case)
                    with self.assertRaises(Exception):
                        env.query(f"SELECT data_control.confirm_media_cleanup('{owner}'::uuid,'{case}'::uuid,"
                                  +sql_literal(json.dumps([{'kind':'avatar','dirname':names[0]}]))+'::jsonb)::text;')
                    self.assertEqual(json.loads(node(check,paths)),[True]*5)
                finally:
                    env.resources.execute_setup(f"DELETE FROM data_control.media_files WHERE run_id='{owner}'::uuid AND creator_run_id='{foreign}'::uuid;",context)
                with self.assertRaises(Exception):
                    env.query(f"SELECT data_control.cleanup_resources('{owner}'::uuid,'{case}'::uuid)::text;")
                sandbox.finish_case()
                self.assertEqual(json.loads(node(check,paths)),[False,False,False,True,True])
                self.assertEqual(env.query(f"SELECT count(*)::text FROM data_control.media_files WHERE run_id='{owner}'::uuid AND NOT cleaned;"),'0')
            finally:
                sandbox.close()
                if created:
                    script=Path('runtime/remove_media_dirs.js').read_text(encoding='utf-8')
                    node(script,paths[3:])
            self.assertFalse(env.resources.lock.exists())
