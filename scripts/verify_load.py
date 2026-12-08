"""Frozen three-round normal-API load acceptance; isolated real DB/Engine evidence."""
import csv
from datetime import datetime
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
import time
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from verify_worker import WorkerRun, ROOT, DOCKER, BASE
sys.path.insert(0, str(ROOT / 'tests'))
from load_http import traced_open
from load_analysis import engine_ns, execution_curve, reservation_peaks, curve_svg

PROTOCOL = ROOT / 'tests/m3_load_protocol.json'
P = json.loads(PROTOCOL.read_text())
GATES = ['frozen environment and evidence tests', 'isolated PostgreSQL', 'migration and transaction ledger',
         'immutable image and API', '20 submissions and two ordinary Workers', 'complete reconciliation and exact peaks',
         'owned cleanup, HTTP diagnostics and retained evidence']


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + '\n')


def csv_file(path, rows, fields):
    with path.open('w') as handle:
        out = csv.DictWriter(handle, fields, extrasaction='ignore')
        out.writeheader()
        out.writerows(rows)


class LoadRun(WorkerRun):
    def __init__(self, batch, index, dataset, image):
        super().__init__()
        self.batch, self.index, self.dataset, self.reuse_image = batch, index, dataset, image
        self.data.update(kind='m3-fixed-load', batch=batch.name, round=index, protocol=P)
        for path in (PROTOCOL, ROOT / 'tests/m3_load_ledger.sql'):
            self.data['source_sha256'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.save()

    def environment(self):
        self.command(['git', 'ls-files', '--', 'runs', '.local'])
        self.command([sys.executable, '-m', 'pip', 'check'])
        self.command([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_load_evidence.py'])
        self.data['dependencies'] = {n:importlib.metadata.version(n) for n in ('fastapi','pydantic','psycopg','uvicorn')}
        _, head, _ = self.command(['git', 'rev-parse', 'HEAD'])
        _, engine, _ = self.command(DOCKER + ['info','--format','{{.NCPU}} {{.MemTotal}} {{.ServerVersion}}'])
        cpu, memory, version = engine.split()
        assert int(cpu) >= P['minimum_engine']['cpus'] and int(memory) >= P['minimum_engine']['memory_mb']*1024**2
        _, host_memory, _ = self.command(['sysctl','-n','hw.memsize'])
        self.data['machine'] = dict(os=platform.system(), release=platform.release(), architecture=platform.machine(),
                                    host_cpus=os.cpu_count(), host_memory_bytes=int(host_memory.strip()),
                                    engine_cpus=int(cpu), engine_memory_bytes=int(memory), engine_version=version)
        self.data['git_head'] = head.strip()
        self.command(['docker','context','show'])
        self.command(DOCKER + ['buildx','ls'])
        self.save()

    def migration(self):
        super().migration()
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("UPDATE researchdock.nodes SET cpu=2,memory_mb=512,user_limit=2 WHERE id='local'")
            conn.execute((ROOT / 'tests/m3_load_ledger.sql').read_text())
        self.data['ledger_scope'] = 'Test-only AFTER-state triggers; same local node lock; sequence allocated under lock; committed rows only; RUNNING and UNKNOWN charged. No production schema change.'

    def start_api(self):
        self.listener = socket.socket()
        self.listener.bind(('127.0.0.1',0)); self.listener.listen(128)
        self.url = f'http://127.0.0.1:{self.listener.getsockname()[1]}'
        env = os.environ.copy()
        env.update(PYTHONDONTWRITEBYTECODE='1', RESEARCHDOCK_DATABASE_URL=self.app_dsn,
                   RESEARCHDOCK_DEV_TOKENS=json.dumps({self.passwords[2]:'user-a',self.passwords[3]:'user-b'}))
        self.generation = 1
        self.api_log_path = self.private / 'api-1.log'
        self.api_log = self.api_log_path.open('w'); os.chmod(self.api_log_path,0o600)
        args = [sys.executable,'-m','uvicorn','load_api:create_app','--app-dir','tests','--factory',
                '--fd',str(self.listener.fileno()),'--no-access-log']
        self.api_process = subprocess.Popen(args,cwd=ROOT,env=env,pass_fds=(self.listener.fileno(),),stdout=self.api_log,stderr=self.api_log)
        self.data['api_processes'] = [dict(argv=args,pid=self.api_process.pid,started=self.now())]
        deadline = time.monotonic()+P['http_timeouts_s']['api_startup']
        while time.monotonic()<deadline:
            assert self.api_process.poll() is None, 'API startup failed'
            try:
                urlopen(self.url+'/jobs/00000000-0000-0000-0000-000000000000',timeout=1)
            except HTTPError as exc:
                if exc.code == 401:
                    return
            except (URLError,TimeoutError):
                pass
            time.sleep(.05)
        raise RuntimeError('API startup timed out')

    def image(self):
        if not self.reuse_image:
            self.command(DOCKER+['build','--platform','linux/arm64','--build-arg','BASE_IMAGE='+BASE,'--tag',self.image_tag('load'),'tasks/statistics'],timeout=600)
        target = self.reuse_image or self.image_tag('load')
        _, out, _ = self.command(DOCKER+['image','inspect',target,'--format','{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}'])
        image, architecture, user = out.strip().split()
        assert architecture=='linux/arm64' and user=='10001:10001'
        self.normal_image=image
        self.data['statistics_image']=dict(base=BASE,id=image,platform=architecture,user=user)
        self.execution=dict(image=image,deployment=self.name,node='local',artifacts=str((self.folder/'artifacts').resolve()),
                            dataset=str(self.dataset.resolve()),dataset_sha256=hashlib.sha256(self.dataset.read_bytes()).hexdigest())
        self.data['dataset_sha256']=self.execution['dataset_sha256']
        self.control=dict(self.execution,database_url=self.control_dsn,worker_tokens={self.passwords[5]:'worker-a',self.passwords[6]:'worker-b'})
        self.control_file=self.private_json('control.json',self.control)
        os.environ['RESEARCHDOCK_CONTROL_CONFIG']=str(self.control_file)
        os.environ['RESEARCHDOCK_EXECUTION_LOG']=str(self.folder/'control-docker.jsonl')
        self.start_api()
        self.workers=[dict(self.execution,url=self.url,token=self.passwords[n]) for n in (5,6)]
        freeze=dict(protocol=P,source_sha256=self.data['source_sha256'],dataset_sha256=self.data['dataset_sha256'],
                    image=image,database_image=self.data['database_image'],machine=self.data['machine'],dependencies=self.data['dependencies'])
        frozen=self.batch/'frozen.json'
        if frozen.exists():
            assert json.loads(frozen.read_text())==freeze, 'batch snapshot/configuration drift'
        else:
            write(frozen,freeze)
        self.data['freeze_sha256']=hashlib.sha256(frozen.read_bytes()).hexdigest()
        self.sentinel=self.image_tag('sentinel')
        sentinel=P['sentinel']
        self.command(DOCKER+['run','-d','--name',self.sentinel,'--label','researchdock.load-sentinel='+self.name,
                            '--network','none','--cpus',str(sentinel['cpu']),'--memory',str(sentinel['memory_mb'])+'m',
                            '--entrypoint','python',image,'-c',f"import time; time.sleep({sentinel['sleep_s']})"])
        self.save()

    def request(self,method,path,body=None,key=None,worker=False,correlation=None,raw=False):
        headers={'Authorization':'Bearer '+self.passwords[5 if worker else 2],'Content-Type':'application/json'}
        if key: headers['Idempotency-Key']=key
        req=Request(self.url+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
        with traced_open(req,P['http_timeouts_s']['client'],self.folder/'client-http.jsonl',correlation or {}) as response:
            value=response.read()
            return value if raw else json.loads(value)

    def rows(self,query,args=()):
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(self.admin_dsn,row_factory=dict_row) as conn:
            return conn.execute(query,args).fetchall()

    def launch_driver(self,index,gate):
        config=self.private_json(f'load-worker-{index}.json',self.workers[index])
        log=self.folder/f'worker-{index}.log'
        env=os.environ.copy()
        for key in ('RESEARCHDOCK_CONTROL_CONFIG','RESEARCHDOCK_DATABASE_URL','RESEARCHDOCK_DEV_TOKENS'):
            env.pop(key,None)
        env['RESEARCHDOCK_EXECUTION_LOG']=str(log.with_suffix('.docker.jsonl'))
        ready=self.private/f'ready-{index}'
        args=[sys.executable,'tests/load_worker_entry.py',str(config),str(ready),str(gate),
              str(self.folder/f'worker-{index}-http.jsonl'),str(P['workers']['maximum_claims_per_process'])]
        with log.open('w') as handle:
            proc=subprocess.Popen(args,cwd=ROOT,env=env,stdout=handle,stderr=handle)
        entry=dict(argv=args,pid=proc.pid,started=self.now(),log=log.name)
        self.processes.append((proc,entry,log)); self.data.setdefault('worker_processes',[]).append(entry)
        self.save()
        return ready

    def load(self):
        self.submissions=[dict(logical_id=f'{self.name}:{i:02}',idempotency_key=f'{self.name}-{i:02}') for i in range(20)]
        write(self.folder/'submissions.json',self.submissions)
        last=0
        for row in self.submissions:
            time.sleep(max(0,P['submission_min_interval_s']-(time.monotonic()-last)))
            last=time.monotonic(); row['submitted_at']=self.now()
            try:
                reply=self.request('POST','/jobs',P['request'],key=row['idempotency_key'],correlation=row)
                row['job_id']=reply['id']
            except Exception as exc:
                row['first_error']=type(exc).__name__
                # Only uncertain submission responses can be reconciled; never retry execution/report.
                try:
                    reply=self.request('POST','/jobs',P['request'],key=row['idempotency_key'],correlation=dict(row,reconciliation=True))
                    row['job_id']=reply['id']; row['reconciled_by_same_key']=True
                except Exception as retry_exc:
                    row['reconciliation_error']=type(retry_exc).__name__
            write(self.folder/'submissions.json',self.submissions)
        before=self.rows("SELECT status,count(*) n FROM researchdock.jobs GROUP BY status")
        self.data['before_workers']=before
        assert before==[dict(status='QUEUED',n=20)], before
        gate=self.private/'execute-gate'
        ready=[self.launch_driver(i,gate) for i in range(2)]
        deadline=time.monotonic()+P['workers']['initial_claim_barrier_timeout_s']
        while not all(p.exists() for p in ready):
            assert time.monotonic()<deadline, 'first claims barrier timed out'
            assert all(proc.poll() is None for proc,_,_ in self.processes), 'Worker exited before barrier'
            time.sleep(.02)
        initial=self.rows('SELECT * FROM researchdock.load_events ORDER BY seq DESC LIMIT 1')[0]
        assert initial['charged']==2 and initial['queued']==18
        assert self.request('POST','/control/claim',{},worker=True,correlation={'capacity_probe':True}) is None
        self.data['initial_barrier']=dict(held=initial['holdings'],queued=18,capacity_denied=True)
        gate.write_text('release\n')
        deadline=time.monotonic()+P['drain_timeout_s']
        for proc,entry,log in self.processes:
            entry['exit_code']=proc.wait(timeout=max(1,deadline-time.monotonic()))
            entry['ended']=self.now()
        self.save()

    def audit(self):
        ledger=self.rows('SELECT * FROM researchdock.load_events ORDER BY seq')
        write(self.folder/'reservation-ledger.json',ledger)
        committed=[]
        for row in ledger:
            if committed and committed[-1]['txid']==row['txid']:
                committed[-1]=row
            else:
                assert row['txid'] not in {x['txid'] for x in committed}, 'nonserialized ledger transaction'
                committed.append(row)
        csv_file(self.folder/'resource-curve.csv',committed,['seq','at','txid','event','job_id','attempt_id','old_state','new_state','charged','cpu','memory_mb','queued'])
        (self.folder/'resource-curve.svg').write_text(curve_svg(committed))
        peaks=reservation_peaks(ledger,P['node'])
        assert reservation_peaks(committed,P['node'])==peaks
        intervals={}; api_exits=set()
        for path in self.folder.glob('*docker.jsonl'):
            for line in path.read_text().splitlines():
                value=json.loads(line)
                args=value['argv']
                if 'inspect' not in args or value.get('exit_code')!=0: continue
                observed=json.loads(value['stdout'])
                if isinstance(observed,list): observed=observed[0]
                state=observed['State']
                if state['Running'] or state['Status'] not in ('exited','dead'): continue
                name=args[args.index('inspect')+1]
                attempt=name.removeprefix('researchdock-attempt-')
                assert state['ExitCode']==0
                interval=dict(started_at=state['StartedAt'],finished_at=state['FinishedAt'],exit_code=state['ExitCode'])
                assert attempt not in intervals or intervals[attempt]==interval
                intervals[attempt]=interval
                if path.name=='control-docker.jsonl': api_exits.add(attempt)
        write(self.folder/'execution-intervals.json',intervals)
        curve,execution_peak=execution_curve(intervals)
        csv_file(self.folder/'execution-curve.csv',curve,['engine_ns','executing','attempt_id','delta'])
        anomalies=[]; jobs=[]; downloads=0; successes=0
        for submission in self.submissions:
            found=self.rows('SELECT id,status,created_at FROM researchdock.jobs WHERE user_id=%s AND idempotency_key=%s',('user-a',submission['idempotency_key']))
            record=dict(submission)
            if len(found)!=1:
                anomalies.append(dict(submission=submission['logical_id'],problem='missing or duplicate job')); jobs.append(record); continue
            job=found[0]; job_id=str(job['id']); record.update(job_id=job_id,status=job['status'])
            if submission.get('job_id')!=job_id: anomalies.append(dict(submission=submission['logical_id'],problem='client response identity unknown or different',database_job=job_id))
            attempts=self.rows('SELECT id,state,attempt_no,started_at,finished_at FROM researchdock.attempts WHERE job_id=%s ORDER BY attempt_no',(job_id,))
            record['attempts']=attempts
            if len(attempts)!=1 or attempts[0]['attempt_no']!=1:
                anomalies.append(dict(job=job_id,problem='not exactly first attempt')); jobs.append(record); continue
            a=attempts[0]; aid=str(a['id'])
            record['queue_wait_s']=(a['started_at']-job['created_at']).total_seconds()
            if aid in intervals:
                record['execution_s']=(engine_ns(intervals[aid]['finished_at'])-engine_ns(intervals[aid]['started_at']))/1e9
            if job['status']=='SUCCEEDED' and a['state']=='SUCCEEDED': successes+=1
            else: anomalies.append(dict(job=job_id,problem='unexpected terminal',state=job['status']))
            if aid not in api_exits: anomalies.append(dict(job=job_id,problem='no API-captured exit evidence'))
            try:
                status=self.request('GET','/jobs/'+job_id,correlation={'job_id':job_id})
                assert status['status']=='SUCCEEDED' and status['result']['termination_confirmed'] and status['result']['exit_code']==0
                history=self.request('GET',f'/jobs/{job_id}/attempts',correlation={'job_id':job_id})
                assert len(history['attempts'])==1 and history['attempts'][0]['id']==aid
                contents={filename:self.request('GET',f'/jobs/{job_id}/artifacts/{filename}',raw=True,correlation={'job_id':job_id,'attempt_id':aid}) for filename in ('summary.json','summary.csv')}
                assert json.loads(contents['summary.json'])=={'groups':P['expected_groups']}
                parsed=list(csv.DictReader(io.StringIO(contents['summary.csv'].decode())))
                assert len(parsed)==2
                assert [dict(group=r['group'],count=int(r['count']),**{k:float(r[k]) for k in ('mean','min','max')}) for r in parsed]==P['expected_groups']
                record['download_sha256']={k:hashlib.sha256(v).hexdigest() for k,v in contents.items()}
                downloads+=1
            except Exception as exc:
                anomalies.append(dict(job=job_id,problem='owner readback/download validation',exception=type(exc).__name__))
            jobs.append(record)
        write(self.folder/'reconciliation.json',dict(jobs=jobs,anomalies=anomalies))
        final=self.rows("SELECT count(*) FILTER(WHERE status='QUEUED') queued,count(*) FILTER(WHERE status IN ('RUNNING','CANCEL_REQUESTED','UNKNOWN')) active_jobs FROM researchdock.jobs")[0]
        final.update(self.rows("SELECT count(*) active_attempts,coalesce(sum(cpu),0) cpu,coalesce(sum(memory_mb),0) memory_mb FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')")[0])
        first=[x['id'] for x in self.data['initial_barrier']['held']]
        overlap=all(x in intervals for x in first) and max(engine_ns(intervals[x]['started_at']) for x in first)<min(engine_ns(intervals[x]['finished_at']) for x in first)
        self.data['summary']=dict(submissions=20,accounted_jobs=len({j['job_id'] for j in jobs if 'status' in j}),successes=successes,downloads=downloads,
                                  execution_peak=execution_peak,reservation_peaks=peaks,final=final,two_executing_with_others_queued=overlap,
                                  anomalies=anomalies,clock_contract='DB queue wait; Docker same-Engine start/finish execution intervals. No cross-clock subtraction.')
        self.save()
        assert all(p['exit_code']==0 for p in self.data['worker_processes']), 'Worker failure; inspect its HTTP and Docker logs'
        assert not anomalies and successes==downloads==20
        assert len(intervals)==20 and execution_peak==2 and overlap
        assert peaks==dict(attempts=2,cpu=2,memory_mb=512)
        assert not any(final.values()), final
        assert ledger[-1]['charged']==0

    def cleanup(self):
        super().cleanup()
        if hasattr(self,'sentinel'):
            _, state, _=self.command(DOCKER+['inspect',self.sentinel,'--format','{{index .Config.Labels "researchdock.load-sentinel"}} {{.State.Running}}'])
            assert state.strip()==self.name+' true', 'unrelated sentinel affected by Job cleanup'
            self.data['sentinel_survived_job_cleanup']=True
            self.command(DOCKER+['stop','--time','2',self.sentinel])
            _, state, _=self.command(DOCKER+['inspect',self.sentinel,'--format','{{.State.Running}}'])
            assert state.strip()=='false'
            self.command(DOCKER+['rm',self.sentinel])
        events=[]
        for path in self.folder.glob('*http.jsonl'):
            events.extend(dict(json.loads(line),source=path.name) for line in path.read_text().splitlines())
        errors=[v for v in events if v['event']=='error']
        api_path=self.folder/'api-1.log'
        server=[]
        if api_path.exists():
            for line in api_path.read_text().splitlines():
                try: value=json.loads(line)
                except ValueError: continue
                if value.get('load_trace'): server.append(value)
        traces={v['trace_id'] for v in events}
        error_ids={v['trace_id'] for v in errors}
        for v in server:
            if v.get('trace_id') in traces and (v['event']=='request_exception' or (v.get('http_status') or 0)>=400):
                error_ids.add(v['trace_id'])
        for index,error in enumerate(errors,1):
            at=datetime.fromisoformat(error['at'])
            window=[v for v in server if v['trace_id']==error['trace_id'] or abs((datetime.fromisoformat(v['at'])-at).total_seconds())<=2]
            write(self.folder/f'http-error-{index:02}-window.json',dict(client=error,server_window=window,full_server_log='api-1.log'))
        write(self.folder/'http-diagnostics.json',dict(errors=errors,error_request_count=len(error_ids),
              requests=len(traces),server_traces=len(server),historical_disconnect='runs/researchdock-api-20261130T163058-96a2b215 retained; no root cause inferred when not reproduced'))
        self.data.setdefault('summary',{})['http_errors']=len(error_ids)
        self.save()
        assert not error_ids, 'HTTP errors retained; reconciliation does not erase first failures'

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.load,self.audit],GATES)


def main():
    batch=ROOT/'runs'/('researchdock-load-batch-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8])
    batch.mkdir()
    write(batch/'protocol.json',P)
    dataset=batch/'synthetic.csv'
    with dataset.open('w') as handle:
        handle.write(P['dataset']['header']); handle.write(P['dataset']['block']*P['dataset']['block_repetitions'])
    dataset.chmod(0o444)
    report=dict(batch=batch.name,status='RUNNING',rounds=[],protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest())
    write(batch/'results.json',report)
    image=None
    for index in range(1,P['rounds']+1):
        run=LoadRun(batch,index,dataset,image)
        code=run.run()
        report['rounds'].append(dict(run_id=run.name,status=run.data['status'],summary=run.data.get('summary',{})))
        write(batch/'results.json',report)
        if code:
            report['status']='FAILED_OR_BLOCKED'; write(batch/'results.json',report); return 1
        image=run.normal_image
    report['status']='PASSED'; write(batch/'results.json',report)
    print(f'PASSED: runs/{batch.name}/results.json',flush=True)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
