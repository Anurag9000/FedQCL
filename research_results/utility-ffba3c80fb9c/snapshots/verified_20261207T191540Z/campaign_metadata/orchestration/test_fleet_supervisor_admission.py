import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SUPERVISOR = Path(__file__).with_name('fleet_supervisor.py')
spec = importlib.util.spec_from_file_location('fleet_supervisor_admission_tested', SUPERVISOR)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DeviceCapacityTests(unittest.TestCase):
    def test_mtech_empirical_peak_profile_reduces_unsupported_growth_reservation(self):
        job={'config':{'clients':10,'counterfactual_rounds':[1,2],'selection_mode':'fixed'}}
        uuid='mtech-gpu'
        profiles={uuid+':'+module.memory_class(job):{
            'runs':16,'peak_mib':3356,'expected_vram_mib':7224}}
        self.assertEqual(module.device_expected(job,uuid,profiles,'mtech'),4380)
        # The Mtech-specific sample count does not lower V100's separate gate.
        self.assertEqual(module.device_expected(job,uuid,profiles,'v100'),7224)
        profiles[uuid+':'+module.memory_class(job)]['runs']=50
        # A qualified V100 profile keeps its original 256 MiB cushion.
        self.assertEqual(module.device_expected(job,uuid,profiles,'v100'),3612)

    def test_unverified_ledger_job_cannot_be_satisfied_by_stale_runner_status(self):
        import sys
        sys.path.insert(0, str(SUPERVISOR.parent))
        import coordinator
        with tempfile.TemporaryDirectory() as tmp:
            c=coordinator.connect(Path(tmp)/'campaign.sqlite3')
            c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,config_hash,source_commit,
                dependencies_json,command_json,working_directory,current_state,priority)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                ('job','semantic','fixed','train','hash','commit','[]','[]','/repo','RETRY_READY',1))
            with patch.object(module,'RECEIPTS',Path(tmp)/'receipts'):
                self.assertIsNone(module.ensure_entry(c,'job',{'job':{'id':'job','semantic_id':'semantic','dependencies':[]}},
                                                       {'job':{'status':'completed','exit_code':0}}))
            c.close()

    def test_remote_receipt_takes_precedence_over_local_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipts=Path(tmp);receipts.mkdir(exist_ok=True)
            (receipts/'job.json').write_text(json.dumps({'runner_entry':{'status':'completed','origin':'remote'}}))
            with patch.object(module,'RECEIPTS',receipts):
                self.assertEqual(module.get_entry('job',{'job':{'status':'completed','origin':'local'}})['origin'],'remote')

    def test_dependency_upload_ignores_but_preserves_stale_partial(self):
        class Attr:
            st_size=1
        class FakeSFTP:
            def __init__(self):
                self.files={'/remote/job/checkpoint.pt.partial':b'abandoned'}
                self.dirs={'/'}
            def stat(self,path):
                if path in self.files:return Attr()
                if path in self.dirs:return Attr()
                raise FileNotFoundError(path)
            def mkdir(self,path):self.dirs.add(path)
            def put(self,local,path,confirm=True):self.files[path]=Path(local).read_bytes()
            def rename(self,src,dst):self.files[dst]=self.files.pop(src)
            def remove(self,path):del self.files[path]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'source';root.mkdir();(root/'checkpoint.pt').write_bytes(b'verified checkpoint')
            sftp=FakeSFTP()
            with patch.object(module,'remote_exec',return_value=''):
                module.upload_tree(object(),sftp,root,'/remote/job')
            self.assertEqual(sftp.files['/remote/job/checkpoint.pt.partial'],b'abandoned')
            self.assertEqual(sftp.files['/remote/job/checkpoint.pt'],b'verified checkpoint')
            self.assertFalse(any(path.endswith('.partial') and path!='/remote/job/checkpoint.pt.partial'
                                 for path in sftp.files))

    def test_analysis_dependency_paths_are_attempt_isolated(self):
        overrides={'/remote/repo/results/source':'/remote/attempt/dependencies/source-id'}
        value={'artifact':'/remote/repo/results/source/checkpoint.pt',
               'nested':['/remote/repo/results/source/config.json','/remote/repo/data/manifest.json']}
        self.assertEqual(module.relocate_paths(value,overrides),{
            'artifact':'/remote/attempt/dependencies/source-id/checkpoint.pt',
            'nested':['/remote/attempt/dependencies/source-id/config.json','/remote/repo/data/manifest.json']})

    def test_oom_in_runner_status_is_classified_even_when_session_log_is_empty(self):
        self.assertEqual(module.classify_remote_failure('', "OutOfMemoryError('CUDA out of memory')"), 'CUDA_OOM')
        self.assertEqual(module.classify_remote_failure('ValueError: bad input', ''), 'REMOTE_RUNNER_FAILED')

    def test_kakarot_is_not_an_analysis_execution_host(self):
        self.assertFalse(module.LOCAL_ANALYSIS_EXECUTION_ALLOWED)
        with self.assertRaisesRegex(RuntimeError, 'local campaign analysis is forbidden'):
            module.claim_analysis(None, {})

    def test_analysis_ram_reservation_tracks_stage(self):
        self.assertEqual(module.analysis_ram_requirement({'stage': 'calibration'}), 8192)
        self.assertEqual(module.analysis_ram_requirement({'stage': 'postprocess'}), 65536)

    def test_host_ram_admission_uses_live_available_memory_and_keeps_safety_floor(self):
        self.assertTrue(module.host_ram_has_capacity(34_000,2_048))
        self.assertFalse(module.host_ram_has_capacity(10_239,2_048))
        self.assertTrue(module.host_ram_has_capacity(73_728,65_536))
        self.assertFalse(module.host_ram_has_capacity(73_727,65_536))

    def test_post_launch_gpu_floors_match_requested_host_limits(self):
        self.assertEqual(module.minimum_post_launch_free_mib('mtech'), 2_862)
        self.assertEqual(module.minimum_post_launch_free_mib('v100'), 2_862)
        self.assertEqual(module.minimum_post_launch_free_mib('iiitd'), 14_306)
        self.assertTrue(module.preserves_vram_floor(20_000, 15_232, 4_768))
        self.assertFalse(module.preserves_vram_floor(20_000, 15_233, 4_768))
        self.assertTrue(module.preserves_vram_floor(30_000, 20_463, 9_537))
        self.assertFalse(module.preserves_vram_floor(30_000, 20_464, 9_537))
        self.assertFalse(module.preserves_vram_floor(30_000, 20_463, 9_537, 1))
        self.assertTrue(module.h100_combined_free_after_candidate(
            [{'free': 60_000}, {'free': 10_000}], 46_158))
        self.assertFalse(module.h100_combined_free_after_candidate(
            [{'free': 60_000}, {'free': 10_000}], 46_159))

    def test_l40_inventory_lookup_accepts_user_table_spacing(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory=Path(tmp)/'machines.md'
            inventory.write_text('| l40| 192.168.3.160 | route | account; auth configured |\n')
            with patch.object(module,'INVENTORY',inventory):
                row=module.inventory_row('l40')
            self.assertEqual(row[0],'l40')
            self.assertEqual(row[1],'192.168.3.160')

    def test_remote_analysis_paths_are_attempt_isolated(self):
        repo = '/local/project'
        output = repo + '/research_results/campaign/analysis'
        job = {
            'id': 'analysis-job', 'semantic_id': 'utility-analysis',
            'command': ['/local/python', 'scripts/analyze.py', '--ledger', '/tmp/campaign.jsonl', '--output', output],
            'artifacts': [output + '/matrix.csv'], 'config': {},
        }
        cfg = {'repo': '/remote/project', 'python': '/remote/python'}
        with patch.object(module, 'REPO', Path(repo)):
            mapped = module.remote_analysis_job(job, cfg, '/remote/attempt', '/remote/ledger.jsonl')
        self.assertEqual(mapped['command'][0], '/remote/python')
        self.assertEqual(mapped['command'][mapped['command'].index('--ledger') + 1], '/remote/ledger.jsonl')
        self.assertEqual(mapped['command'][-1], '/remote/attempt/output')
        self.assertEqual(mapped['artifacts'], ['/remote/attempt/output/matrix.csv'])

    def test_self_contained_remote_archive_analysis_needs_no_inner_ledger(self):
        repo = '/local/project'
        output = repo + '/research_results/campaign/archive_audit'
        job = {
            'id': 'archive-job', 'semantic_id': 'utility-archive-audit',
            'command': ['/local/python', 'scripts/archive_utility_audit.py', '--output', output],
            'artifacts': [output + '/archive_summary.json'], 'config': {},
        }
        cfg = {'repo': '/remote/project', 'python': '/remote/python'}
        with patch.object(module, 'REPO', Path(repo)):
            mapped = module.remote_analysis_job(job, cfg, '/remote/attempt', '/remote/ledger.jsonl')
        self.assertEqual(mapped['command'], [
            '/remote/python', 'scripts/archive_utility_audit.py', '--output', '/remote/attempt/output'])
        self.assertEqual(mapped['artifacts'], ['/remote/attempt/output/archive_summary.json'])
        self.assertIn('archive', module.REMOTE_ANALYSIS_STAGES)

    def test_remote_cpu_reservations_are_included_in_host_budgets(self):
        with tempfile.TemporaryDirectory() as tmp:
            aid = 'analysis-attempt'; attempt_dir = Path(tmp) / aid
            attempt_dir.mkdir()
            (attempt_dir / 'attempt.json').write_text(json.dumps({
                'expected_ram_mib': 65536, 'expected_disk_bytes': 90 * 1024**3,
            }))
            rows = [
                {'attempt_id': aid, 'logical_job_id': 'analysis-job'},
                {'attempt_id': 'gpu-attempt', 'logical_job_id': 'train-job'},
            ]
            by_id = {
                'analysis-job': {'config': {}, 'stage': 'postprocess'},
                'train-job': {'config': {'clients': 5}},
            }
            with patch.object(module, 'ATTEMPTS', Path(tmp)):
                self.assertEqual(module.host_resource_reservations(rows, by_id),
                                 (65536 + 2048, 90 * 1024**3 + 2 * 1024**3))

    def test_h100_is_excluded_and_remote_analysis_uses_other_servers(self):
        self.assertEqual(module.DISABLED_DISPATCH_HOSTS, {'h100'})
        self.assertEqual(module.REMOTE_ANALYSIS_HOSTS, {'mtech', 'v100', 'iiitd'})
        self.assertNotIn('h100', module.REMOTE)

    def test_h100_dispatch_returns_before_inspecting_or_claiming_work(self):
        with patch.object(module, 'log') as log:
            self.assertFalse(module.dispatch_available_on_host(None, 'h100', None, {}))
        log.assert_called_once_with('REMOTE_DISPATCH_DISABLED', host='h100', reason='user_directive')

    def test_remote_analysis_claim_is_atomic_and_cpu_only(self):
        import sys
        sys.path.insert(0, str(SUPERVISOR.parent))
        import coordinator
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'campaign.sqlite3'
            c = coordinator.connect(db)
            c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,config_hash,source_commit,
                dependencies_json,command_json,working_directory,current_state,priority)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                ('analysis-job','utility-calibration','calibration','analysis','hash','commit','[]','[]','/repo','READY',0))
            job = {'id':'analysis-job','semantic_id':'utility-calibration','stage':'calibration',
                   'kind':'analysis','command':['python','fit.py'],'artifacts':['/repo/output/result.json']}
            with patch.object(module, 'coord', coordinator):
                claimed = module.claim_remote_analysis(c, job, 'mtech')
                self.assertIsNotNone(claimed)
                row = c.execute('SELECT host,gpu_index,gpu_uuid,state FROM attempts WHERE attempt_id=?',
                                (claimed['attempt_id'],)).fetchone()
                self.assertEqual(tuple(row), ('MtechDEServer1','cpu',None,'CLAIMED'))
                self.assertIsNone(module.claim_remote_analysis(c, job, 'mtech'))
                with self.assertRaisesRegex(ValueError, 'analysis is disabled on host h100'):
                    module.claim_remote_analysis(c, job, 'h100')
            c.close()

    def test_migration_checkpoint_is_bound_to_its_staged_remote_device(self):
        targets = [
            {'host': 'MtechDEServer1', 'gpu_uuid': 'v100-a'},
            {'host': 'Additional GPU server', 'gpu_uuid': 'l40-a'},
        ]
        self.assertEqual(module.matching_migration_target(
            targets, {'label': 'Additional GPU server'}, {'uuid': 'l40-a'}), targets[1])
        self.assertIsNone(module.matching_migration_target(
            targets, {'label': 'V100-server'}, {'uuid': 'v100-a'}))
        self.assertIsNone(module.matching_migration_target(
            targets, {'label': 'MtechDEServer1'}, {'uuid': 'wrong-device'}))

    def test_cross_host_checkpoint_migration_is_not_assumed_compatible(self):
        import sys
        sys.path.insert(0, str(SUPERVISOR.parent))
        import coordinator
        with tempfile.TemporaryDirectory() as tmp:
            c=coordinator.connect(Path(tmp)/'campaign.sqlite3')
            c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,config_hash,source_commit,
                dependencies_json,command_json,working_directory,current_state,priority)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                ('job','semantic','fixed','train','hash','commit','[]','[]','/repo','INTERRUPTED',1))
            c.execute("""INSERT INTO attempts(attempt_id,logical_job_id,attempt_number,state,host,gpu_index,
                gpu_uuid,expected_vram_mib,reserved_vram_mib,exact_command_json,working_directory,submitted_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                ('source','job',1,'INTERRUPTED','Kakarot','0','local-gpu',5000,0,'[]','/repo',1.0))
            attempt_dir=Path(tmp)/'source';attempt_dir.mkdir()
            (attempt_dir/'migration.json').write_text(json.dumps({
                'logical_job_id':'job','semantic_id':'semantic','source_attempt_id':'source',
                'destination_host':'MtechDEServer1','destination_gpu_uuid':'remote-gpu',
                'checkpoint_sha256':'digest'}))
            with patch.object(module,'ATTEMPTS',Path(tmp)):
                self.assertEqual(module.migration_targets(c,{'id':'job','semantic_id':'semantic'}),[])
            c.close()

    def test_admits_when_profiled_peak_estimate_fits_raw_free_memory(self):
        self.assertTrue(module.device_has_capacity(60_237, 18_172, 5_936))

    def test_rejects_when_candidate_peak_exceeds_raw_free_memory(self):
        self.assertFalse(module.device_has_capacity(5_951, 0, 5_952))

    def test_existing_peak_growth_reservations_reduce_admissible_vram(self):
        self.assertFalse(module.device_has_capacity(10_000, 20_000, 5_904))
        self.assertTrue(module.device_has_capacity(30_000, 20_000, 5_904))

    def test_exact_boundary_is_admitted(self):
        self.assertTrue(module.device_has_capacity(35_904, 30_000, 5_904))

    def test_profiled_and_fallback_jobs_share_reservation_aware_capacity_gate(self):
        self.assertTrue(module.device_has_capacity(40_336, 30_000, 10_336))
        self.assertFalse(module.device_has_capacity(40_335, 30_000, 10_336))
        self.assertFalse(module.device_has_capacity(10_335, 0, 10_336))

    def test_unprofiled_candidate_can_use_exact_raw_estimated_capacity(self):
        self.assertTrue(module.device_has_capacity(4_400, 0, 4_400))

    def test_h100_admission_preserves_25_gb_combined_raw_free_floor(self):
        gpus=[{'free':60_000},{'free':30_000}]
        self.assertTrue(module.h100_combined_free_after_candidate(gpus,5_000))
        self.assertFalse(module.h100_combined_free_after_candidate(gpus,66_159))
        self.assertTrue(module.h100_combined_free_after_candidate(gpus,66_158))
        self.assertFalse(module.h100_combined_free_after_candidate(gpus,5_000,61_159))
        self.assertTrue(module.h100_combined_free_after_candidate(gpus,5_000,61_158))

    def test_atomic_claim_can_use_raw_free_vram_without_forecasts(self):
        import sys
        sys.path.insert(0, str(SUPERVISOR.parent))
        import coordinator
        with tempfile.TemporaryDirectory() as tmp:
            c = coordinator.connect(Path(tmp) / 'campaign.sqlite3')
            for jid, semantic, state in [('active-job','active-semantic','RUNNING'),
                                          ('ready-job','ready-semantic','READY')]:
                c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,config_hash,
                    source_commit,dependencies_json,command_json,working_directory,current_state,priority)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (jid,semantic,'fixed','train','hash','commit','[]','[]','/repo',state,1))
            c.execute("""INSERT INTO attempts(attempt_id,logical_job_id,attempt_number,state,host,gpu_index,
                gpu_uuid,expected_vram_mib,reserved_vram_mib,exact_command_json,working_directory,submitted_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                ('active-attempt','active-job',1,'RUNNING','remote','0','gpu',5000,4000,'[]','/repo',1.0))
            c.execute("UPDATE jobs SET active_attempt_id='active-attempt' WHERE logical_job_id='active-job'")
            claimed = coordinator.claim(c,'remote','0','gpu',5000,5000,8000,['ready-job'],2048,
                                        subtract_reservations=False)
            self.assertIsNotNone(claimed)
            c.close()


class RemoteReconcileTests(unittest.TestCase):
    def test_corrected_retries_precede_new_ready_jobs(self):
        import sys
        sys.path.insert(0, str(SUPERVISOR.parent))
        import coordinator
        with tempfile.TemporaryDirectory() as tmp:
            c=coordinator.connect(Path(tmp)/'campaign.sqlite3')
            for jid,state,priority in (('new','READY',0),('retry','RETRY_READY',99)):
                c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,config_hash,source_commit,
                    dependencies_json,command_json,working_directory,current_state,priority)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (jid,jid,'fixed','train','hash','commit','[]','[]','/repo',state,priority))
            by_id={jid:{'id':jid,'semantic_id':jid,'dependencies':[],'kind':'train'} for jid in ('new','retry')}
            with patch.object(module,'coord',coordinator):
                self.assertEqual([x['id'] for x in module.candidate_jobs(c,by_id)],['retry','new'])
            c.close()

    def test_fresh_attempt_outputs_are_isolated_from_stale_checkpoints(self):
        root='/local/project/research_results/utility/run-a'
        job={'id':'job','semantic_id':'run-a','command':['/local/python','main.py','--sync-output',root],
             'artifacts':[root+'/final_summary.json',root+'/checkpoint.pt'],
             'config':{'sync_output':root}}
        cfg={'repo':'/remote/project','python':'/remote/python'}
        with patch.object(module,'REPO',Path('/local/project')):
            mapped,output=module.attempt_output_job(job,cfg,'/remote/attempt-123')
        self.assertEqual(output,'/remote/attempt-123/output')
        self.assertEqual(mapped['command'][-1],output)
        self.assertEqual(mapped['artifacts'],[output+'/final_summary.json',output+'/checkpoint.pt'])
        self.assertEqual(mapped['config']['sync_output'],output)
        self.assertEqual(job['artifacts'][1],root+'/checkpoint.pt')

    def test_terminal_attempt_releases_vram_before_artifact_collection(self):
        import sys
        sys.path.insert(0, str(SUPERVISOR.parent))
        import coordinator
        with tempfile.TemporaryDirectory() as tmp:
            c=coordinator.connect(Path(tmp)/'campaign.sqlite3')
            c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,config_hash,source_commit,
                dependencies_json,command_json,working_directory,current_state,priority,reserved_vram_mib)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                ('job','semantic','fixed','train','hash','commit','[]','[]','/repo','RUNNING',1,5484))
            c.execute("""INSERT INTO attempts(attempt_id,logical_job_id,attempt_number,state,host,gpu_index,
                gpu_uuid,expected_vram_mib,reserved_vram_mib,exact_command_json,working_directory,submitted_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                ('attempt','job',1,'RUNNING','MtechDEServer1','0','gpu',5484,5484,'[]','/repo',1.0))
            c.execute("UPDATE jobs SET active_attempt_id='attempt' WHERE logical_job_id='job'")
            self.assertEqual(module.release_terminal_vram(c,'attempt','terminal validator passed'),5484)
            self.assertEqual(c.execute("select reserved_vram_mib from attempts where attempt_id='attempt'").fetchone()[0],0)
            self.assertEqual(c.execute("select reserved_vram_mib from jobs where logical_job_id='job'").fetchone()[0],0)
            self.assertEqual(c.execute("select event from events where attempt_id='attempt'").fetchone()[0],
                             'GPU_RESERVATION_RELEASED')
            c.close()

    def test_immediate_host_refill_rechecks_after_each_launch(self):
        snapshot={'gpus':[{'index':0,'uuid':'gpu-a','model':'V100','total':32768,'free':20000}],
                  'ram':64000,'disk':100*1024**3,'cpus':32}
        with patch.dict(module.REMOTE, {'mtech':{'db_host':'MtechDEServer1','repo':'/remote'}}), \
             patch.object(module, 'read_snapshot', return_value=snapshot) as read_snapshot, \
             patch.object(module, 'resource_sample') as resource_sample, \
             patch.object(module, 'current_remote_attempts', return_value=[]), \
             patch.object(module, 'dispatch_device', side_effect=[True, True, False]) as dispatch:
            progress=module.dispatch_available_on_host(unittest.mock.Mock(), 'mtech',
                                                       unittest.mock.Mock(), {})
        self.assertTrue(progress)
        self.assertEqual(dispatch.call_count, 3)
        self.assertEqual(read_snapshot.call_count, 4)
        self.assertEqual(resource_sample.call_count, 4)

    def test_attempts_are_grouped_for_one_connection_per_host(self):
        attempts = [{'attempt_id': str(i)} for i in range(3)]
        hosts = {'0': 'mtech', '1': 'v100', '2': 'iiitd'}
        groups = module.group_attempts_by_host(attempts, hosts)
        self.assertEqual({host: len(rows) for host, rows in groups.items()},
                         {'mtech': 1, 'v100': 1, 'iiitd': 1})

    def test_finalizer_keeps_shared_host_connection_open_for_running_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            aid = 'attempt-1'
            attempt_dir = Path(tmp) / aid
            attempt_dir.mkdir()
            meta = {
                'host': 'h100', 'remote_exit_file': '/remote/attempt/exit_code',
                'remote_pid_file': '/remote/attempt/worker.pid',
                'repo': '/repo', 'remote_attempt': '/remote/attempt',
            }
            (attempt_dir / 'attempt.json').write_text(json.dumps(meta))
            attempt = {
                'attempt_id': aid, 'logical_job_id': 'job-id', 'process_id': 4321,
                'state': 'RUNNING', 'environment_fingerprint': 'fp',
            }
            job = {'id': 'job-id', 'semantic_id': 'semantic-id'}
            gateway, client, sftp = (unittest.mock.Mock() for _ in range(3))

            def read_file(_sftp, path):
                if path == meta['remote_exit_file']:
                    raise OSError('still running')
                return '4321'

            command_result = '/repo/scripts/run_campaign.py --job-id job-id /remote/attempt/job_ledger_attempt.jsonl'
            with patch.object(module, 'ATTEMPTS', Path(tmp)), \
                 patch.object(module, 'read_remote_file', side_effect=read_file), \
                 patch.object(module, 'remote_exec', return_value=command_result):
                result = module.finalize_remote(None, attempt, {'job-id': job}, (gateway, client, sftp))

            self.assertFalse(result)
            gateway.close.assert_not_called()
            client.close.assert_not_called()
            sftp.close.assert_not_called()


class MigrationResumeTests(unittest.TestCase):
    def test_resume_state_is_mapped_and_checkpoint_hash_is_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            attempts = Path(tmp) / 'attempts'; source = attempts / 'source-attempt'
            source.mkdir(parents=True)
            entry = {
                'status': 'running', 'device': 'cuda', 'device_slot': '0',
                'command': ['/local/python', '--sync-fresh-start'],
                'dependency_artifacts': {'dep': {'/local/repo/data/manifest.json': 'digest'}},
            }
            (source / 'job_ledger_attempt.status.json').write_text(
                json.dumps({'job-id': entry}))
            job = {'id': 'job-id', 'dependencies': ['dep'],
                   'artifacts': ['/local/repo/results/job/final_summary.json']}
            cfg = {'repo': '/remote/repo', 'python': '/remote/python'}
            gpu = {'index': 0}
            target = {'source_attempt_id': 'source-attempt',
                      'checkpoint_sha256': 'checkpoint-digest'}
            sftp = unittest.mock.Mock()
            with patch.object(module, 'ATTEMPTS', attempts), \
                 patch.object(module, 'REPO', Path('/local/repo')), \
                 patch.object(module, 'remote_exec', return_value='checkpoint-digest checkpoint.pt') as remote_exec:
                result = module.migration_resume_status(
                    job, cfg, gpu, target, sftp, unittest.mock.Mock(),
                    {'dep': {'artifact_sha256': {'/remote/repo/data/manifest.json': 'digest'}}})
            self.assertEqual(result['command'][0], '/remote/python')
            self.assertEqual(result['dependency_artifacts'],
                             {'dep': {'/remote/repo/data/manifest.json': 'digest'}})
            remote_exec.assert_called_once()
            sftp.stat.assert_called_once_with('/remote/repo/results/job/status.json')

    def test_resume_rejects_a_checkpoint_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            attempts = Path(tmp) / 'attempts'; source = attempts / 'source-attempt'
            source.mkdir(parents=True)
            (source / 'job_ledger_attempt.status.json').write_text(json.dumps({
                'job-id': {'status': 'running', 'device': 'cuda', 'device_slot': '0',
                           'dependency_artifacts': {}}}))
            job = {'id': 'job-id', 'dependencies': [],
                   'artifacts': ['/local/repo/results/job/final_summary.json']}
            with patch.object(module, 'ATTEMPTS', attempts), \
                 patch.object(module, 'REPO', Path('/local/repo')), \
                 patch.object(module, 'remote_exec', return_value='wrong-digest checkpoint.pt'):
                with self.assertRaisesRegex(RuntimeError, 'checksum'):
                    module.migration_resume_status(
                        job, {'repo': '/remote/repo', 'python': '/remote/python'},
                        {'index': 0}, {'source_attempt_id': 'source-attempt',
                                       'checkpoint_sha256': 'expected-digest'},
                        unittest.mock.Mock(), unittest.mock.Mock(), {})


if __name__ == '__main__':
    unittest.main()
