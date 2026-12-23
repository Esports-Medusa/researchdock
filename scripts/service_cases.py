"""Additional bounded Service gates; every assertion uses real API/agent/Engine."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import urlopen
import psycopg
from service_agent import runtime
from verify_api import DOCKER


class ServiceCases:
    def signal_service(self, assignment, signal):
        row = self.db_runtime(assignment['service_id'])
        if not row or not row['held'] or str(row['id']) != assignment['runtime_id']:
            raise RuntimeError('Service fixture no longer owns this runtime')
        pinned = dict(assignment, container_id=row['container_id'])
        identity = runtime.pinned_id(pinned)
        if (assignment.get('container_id') not in (None, identity)
                or runtime.inspect(pinned, self.agent_config)['state'] != 'RUNNING'):
            raise RuntimeError('Service fixture identity or state changed')
        self.command(DOCKER + ['kill', '--signal', signal, identity])

    def boot(self,sid,gate=None):
        self.stop_agent()
        values=self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments']
        a=next(v for v in values if v['service_id']==sid)
        prefix=self.gate(a['runtime_id'],gate) if gate else None
        self.agent_config['initial_assignments']=[a];self.private_json('service-agent.json',self.agent_config);self.launch_agent()
        if prefix:self.wait(lambda:Path(str(prefix)+'.reached').exists(),gate)
        return a,prefix

    def fresh(self,name,gate=None):
        from verify_service import BODY
        self.stop_agent()
        value=self.api('POST','/services',BODY,key=name,expected=202)
        a,p=self.boot(value['service_id'],gate)
        return value,a,p

    def ready(self,sid):
        self.wait(lambda:self.view(sid)['serving']['enabled'],'Service readiness')

    def finish_stop(self,sid,key='owned-stop'):
        self.api('POST',f'/services/{sid}/stop',{},key=key,expected=202)
        self.wait(lambda:self.view(sid)['effective_state']=='STOPPED','Service confirmed stop')
        self.stop_agent()

    def auth_idempotency(self):
        from verify_service import BODY
        self.stop_agent()
        with ThreadPoolExecutor(max_workers=2) as pool:
            values=list(pool.map(lambda _:self.api('POST','/services',BODY,key='concurrent-create',expected=202),range(2)))
        assert values[0]['service_id']==values[1]['service_id'] and values[0]['operation_id']==values[1]['operation_id']
        sid=values[0]['service_id'];a,_=self.boot(sid);self.ready(sid)
        self.api('POST','/services',dict(BODY,configuration=dict(message='service-b')),key='concurrent-create',expected=409)
        self.api('POST',f'/services/{sid}/start',{},key='healthy-start-noop',expected=200)
        before=self.mark('eligible same-object identity controls before denial',sid)
        for path in (f'/services/{sid}',f'/services/{sid}/logs',f'/services/{sid}/operations',f'/services/{sid}/http'):
            self.api('GET',path,role='B',expected=404)
            for role in (None,'worker','reader','reconciler','agent'):self.api('GET',path,role=role,expected=401)
        for action in ('stop','delete','start'):
            self.api('POST',f'/services/{sid}/{action}',{},role='B',key='foreign-'+action,expected=404)
        actual=self.view(sid);assert actual['desired']==before['desired'] and actual['reservation']==before['reservation']
        assert sid in {s['id'] for s in self.api('GET','/services')['services']}
        assert not self.api('GET','/services',role='B')['services']
        for invalid in (dict(BODY,version='v2'),dict(BODY,target='cloud'),dict(BODY,image='injected'),dict(BODY,cpu=2)):
            self.api('POST','/services',invalid,key='invalid-request',expected=422)
        self.api('GET',f'/services/{sid}?unsafe=1',expected=422)
        stopgate=self.gate(a['runtime_id'],'before_cleanup')
        with ThreadPoolExecutor(max_workers=2) as pool:
            stops=list(pool.map(lambda _:self.api('POST',f'/services/{sid}/stop',{},key='concurrent-stop',expected=202),range(2)))
        assert stops[0]['operation_id']==stops[1]['operation_id']
        self.wait(lambda:Path(str(stopgate)+'.reached').exists(),'held concurrent STOP')
        self.api('POST',f'/services/{sid}/stop',{},key='different-stop-conflict',expected=409)
        self.api('POST',f'/services/{sid}/start',{},key='start-conflict',expected=409)
        self.release_gate(stopgate)
        self.wait(lambda:self.view(sid)['effective_state']=='STOPPED','one concurrent release');self.stop_agent()
        self.api('POST',f'/services/{sid}/stop',{},key='concurrent-stop',expected=202)
        self.api('POST',f'/services/{sid}/stop',{},key='new-stop-noop',expected=200)
        with psycopg.connect(self.admin_dsn) as c:
            assert c.execute("SELECT count(*) FROM researchdock.service_events WHERE service_id=%s AND event='RELEASED'",(sid,)).fetchone()[0]==1
        # Existing ordinary identity becomes an explicit non-member, not a generic role.
        self.stop_api();self.control['services']['members']['example']=['user-a'];self.private_json('control.json',self.control);self.start_api()
        self.api('GET','/services',role='B',expected=403)
        self.stop_api();self.control['services']['members']['example']=['user-a','user-b'];self.private_json('control.json',self.control);self.start_api()
        self.data['service_cases'].append(dict(name='two owners capabilities idempotency and conflicts',status='PASSED',service_id=sid));self.save()

    def start_delete_durable(self):
        sid=self.data['primary_service']['service_id'];old=self.data['primary_service']['runtime_id']
        self.stop_agent();new=self.api('POST',f'/services/{sid}/start',{},key='explicit-start',expected=202)
        a,_=self.boot(sid);assert a['runtime_id']!=old;self.ready(sid)
        self.api('POST',f'/services/{sid}/delete',{},key='delete-running',expected=202)
        self.wait(lambda:self.view(sid)['effective_state']=='DELETED','delete complete');self.stop_agent()
        self.api('POST',f'/services/{sid}/delete',{},key='delete-noop',expected=200)
        self.api('POST',f'/services/{sid}/stop',{},key='stop-deleted',expected=409)
        self.api('GET',f'/services/{sid}/logs')
        # A separate STOPPED object still requires a new DELETE operation/tombstone.
        with psycopg.connect(self.admin_dsn) as c:
            stopped=str(c.execute("SELECT id FROM researchdock.services WHERE desired='STOPPED' ORDER BY created_at DESC LIMIT 1").fetchone()[0])
        result=self.api('POST',f'/services/{stopped}/delete',{},key='delete-stopped',expected=202)
        assert result['desired']['state']=='DELETED' and self.view(stopped)['effective_state']=='DELETED'
        # Confirm durable proof survives both observation and lease windows.
        before=self.mark('durable cleanup before observer remains absent',sid)
        time.sleep(31)
        after=self.mark('durable cleanup after freshness and lease expiry',sid)
        assert after['effective_state']=='DELETED' and after['health']['state']=='NOT_CHECKED' and not after['stale']
        assert after['cleanup']==before['cleanup'] and not after['reservation']['held']
        self.data['service_cases'].append(dict(name='new runtime explicit start delete tombstone durable proof',status='PASSED',service_id=sid));self.save()

    def superseded_start(self):
        accepted,a,gate=self.fresh('superseded-deploy','before_start');sid=accepted['service_id']
        original=dict(a);r=self.db_runtime(sid)
        assert runtime.inspect(a,self.agent_config)['state']=='CREATED'
        stopgate=self.gate(a['runtime_id'],'before_cleanup')
        stop=self.api('POST',f'/services/{sid}/stop',{},key='supersede-start',expected=202)
        assert self.view(sid)['reservation']['held']
        # Let the old create/start sequence resume, then require new generation drain.
        self.release_gate(gate);self.wait(lambda:Path(str(stopgate)+'.reached').exists(),'stop after old launch drained')
        row=self.db_runtime(sid)
        forged=dict(runtime_id=a['runtime_id'],lease_token=a['lease_token'],operation_id=a['operation_id'],generation=a['generation'],sequence=row['sequence']+100,kind='observation',payload={})
        self.api('POST','/service-control/report',forged,role='agent',expected=409)
        self.release_gate(stopgate)
        self.wait(lambda:self.view(sid)['effective_state']=='STOPPED','cleanup late created container')
        self.stop_agent()
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            events=c.execute('SELECT id,event,at,generation,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(sid,)).fetchall()
        names=[e['event'] for e in events];assert names.count('RELEASED')==1 and 'STALE_REPORT_REJECTED' in names
        self.data['supersession_events']=json.loads(json.dumps(events,default=str))
        self.data['service_cases'].append(dict(name='superseded startup old publication fenced and command drained',status='PASSED',service_id=sid));self.save()

    def log_and_engine_uncertainty(self):
        accepted,a,_=self.fresh('log-engine-case');sid=accepted['service_id'];self.ready(sid)
        log=self.api('GET',f'/services/{sid}/logs');flag=self.fixture_dir/(a['runtime_id']+'.fail_logs');flag.write_text('private capture fault')
        log=self.api('GET',f'/services/{sid}/logs')
        self.wait(lambda:self.api('GET',f'/services/{sid}/logs')['error']=='LOG_CAPTURE_UNAVAILABLE','independent log fault')
        old=self.api('GET',f'/services/{sid}/logs');assert old['captured_at']==log['captured_at'] and old['received_at']==log['received_at'] and old['text']==log['text']
        assert self.view(sid)['health']['state']=='HEALTHY'
        flag.unlink()
        engine=self.fixture_dir/(a['runtime_id']+'.fail_inspect');engine.write_text('private unavailable observation injection')
        self.wait(lambda:self.view(sid)['effective_state']=='UNKNOWN','Engine unobservable')
        unknown=self.mark('controlled Engine uncertainty keeps capacity',sid)
        assert unknown['reservation']['held'];self.api('GET',f'/services/{sid}/http',expected=503)
        engine.unlink();self.ready(sid)
        # Mismatched identity is rejected before destructive adapter action.
        wrong=dict(a,service_id='00000000-0000-0000-0000-000000000000')
        try:runtime.inspect(wrong,self.agent_config)
        except ValueError:pass
        else:raise AssertionError('wrong runtime identity accepted')
        self.finish_stop(sid,'log-engine-stop')
        self.data['service_cases'].append(dict(name='log snapshot failure Engine uncertainty and identity guard',status='PASSED',service_id=sid));self.save()

    def late_health(self):
        accepted,a,g=self.fresh('late-health','before_probe_1');sid=accepted['service_id']
        url=runtime.proxy_url(a,self.agent_config)
        self.wait(lambda:self.raw_health(url),'fixed HTTP process ready before health fault')
        self.signal_service(a, 'SIGUSR1')
        def failed_health():
            try:
                with urlopen(url+'/healthz',timeout=1):return False
            except HTTPError as error:return error.code==503
        self.wait(failed_health,'real HTTP503 established before releasing probe gate')
        self.data.setdefault('service_fault_proofs',[]).append(dict(service_id=sid,runtime_id=a['runtime_id'],
            action='health-failure fixture',root_http_ready=True,verified_health_status=503,verified_at=self.now()))
        self.save();self.release_gate(g)
        self.wait(lambda:self.api('GET',f'/services/{sid}/operations')['operations'][0]['state']=='FAILED','startup deadline failure',timeout=40)
        self.signal_service(a, 'SIGUSR2')
        self.wait(lambda:self.view(sid)['health']['state']=='HEALTHY','late healthy observation')
        after=self.mark('late health cannot resurrect failed deployment',sid)
        assert after['effective_state']=='NOT_READY' and after['last_stable_revision_id'] is None
        self.api('GET',f'/services/{sid}/http',expected=503);self.api('POST',f'/services/{sid}/start',{},key='late-start-forbidden',expected=409)
        self.finish_stop(sid,'stop-failed-deploy')
        self.api('POST',f'/services/{sid}/start',{},key='restart-after-cleanup',expected=202)
        a2,_=self.boot(sid);self.ready(sid);assert a2['runtime_id']!=a['runtime_id']
        self.finish_stop(sid,'stop-new-deploy')
        self.data['service_cases'].append(dict(name='startup failure late healthy remains not-ready explicit new deployment',status='PASSED',service_id=sid));self.save()

    def unexpected_exit_and_sentinel(self):
        accepted,a,_=self.fresh('unexpected-exit');sid=accepted['service_id'];self.ready(sid)
        self.signal_service(a, 'SIGTERM')
        self.wait(lambda:self.view(sid)['effective_state']=='EXITED','unexpected exit zero')
        v=self.mark('unexpected exit0 while intent RUNNING is not success',sid);assert v['observed']['exit_code']==0 and v['reservation']['held'] and v['health']['state']=='UNKNOWN'
        self.api('GET',f'/services/{sid}/http',expected=503)
        assert self.api('GET',f'/services/{sid}/operations')['operations'][0]['state']=='SUCCEEDED'
        # Existing Job fixture is independently owned, long-lived and shares the budget.
        self.fault_image('timeout')
        job=self.submit('service-sentinel',user=1,cpu=1,memory_mb=128,time_limit_s=300)
        claim=self.http('POST','/control/claim',{},worker=True)
        assert claim['job_id']==job
        from worker import runtime as job_runtime
        job_runtime.create(claim,self.workers[0])
        job_runtime.command(['start', job_runtime.inspect(claim, self.workers[0])['Id']])
        before=job_runtime.inspect(claim,self.workers[0]);assert before['State']['Running']
        self.api('POST',f'/services/{sid}/stop',{},key='stop-exited-with-sentinel',expected=202)
        self.wait(lambda:self.view(sid)['effective_state']=='STOPPED','stop preserves sentinel')
        assert job_runtime.inspect(claim,self.workers[0])['Id']==before['Id'] and job_runtime.inspect(claim,self.workers[0])['State']['Running']
        self.stop_agent();job_runtime.terminate(claim,self.workers[0]);self.report(claim,'FAILED');self.select_image(self.normal_image)
        self.data['cleanup_sentinel']=dict(job_id=job,container_id=before['Id'],survived_service_cleanup=True)
        self.data['service_cases'].append(dict(name='unexpected exit0 retains capacity and cleanup preserves unrelated Job',status='PASSED',service_id=sid));self.save()

    def job_blocks_service(self):
        self.stop_agent();self.fault_image('timeout')
        job=self.submit('job-blocks-service',cpu=2,memory_mb=1024,time_limit_s=300)
        claim=self.http('POST','/control/claim',{},worker=True)
        from worker import runtime as job_runtime
        job_runtime.create(claim,self.workers[0])
        job_runtime.command(['start', job_runtime.inspect(claim, self.workers[0])['Id']])
        from verify_service import BODY
        accepted=self.api('POST','/services',BODY,key='service-behind-job',expected=202);sid=accepted['service_id']
        values=self.api('POST','/service-control/sync',dict(leases=[]),role='agent');assert not values['assignments'] and self.db_runtime(sid) is None
        ops=self.api('GET',f'/services/{sid}/operations');assert ops['operations'][0]['reason']=='NODE_CAPACITY'
        job_runtime.terminate(claim,self.workers[0]);self.report(claim,'FAILED');self.select_image(self.normal_image)
        a,_=self.boot(sid);self.ready(sid);self.finish_stop(sid,'stop-after-job-release')
        self.data['service_cases'].append(dict(name='Job holds budget Service waits no reservation then claims after release',status='PASSED',service_id=sid));self.save()

    def observer_loss(self):
        accepted,a,_=self.fresh('observer-loss');sid=accepted['service_id'];self.ready(sid)
        self.mark('healthy before owned observer SIGKILL',sid);self.stop_agent(kill=True)
        original=self.mark('last persisted sample after observer exit',sid)
        self.wait(lambda:self.view(sid)['stale'],'DB-age unknown without observer',timeout=20)
        v=self.mark('observer lost raw health retained effective UNKNOWN',sid)
        assert v['effective_state']=='UNKNOWN' and v['health']['reported_state']=='HEALTHY' and v['health']['state']=='UNKNOWN' and v['reservation']['held']
        assert v['observed']['received_at']==original['observed']['received_at']
        assert runtime.inspect(a,self.agent_config)['state']=='RUNNING'
        self.api('GET',f'/services/{sid}/http',expected=503)
        # Wait natural lease expiry; no DB lease edit, no automatic takeover.
        self.wait(lambda:self.lease_expired(sid),'natural Service observer lease expiry',timeout=20)
        row=self.db_runtime(sid)
        body=dict(runtime_id=a['runtime_id'],lease_token=a['lease_token'],operation_id=a['operation_id'],generation=a['generation'],sequence=row['sequence']+1,kind='observation',payload={})
        self.api('POST','/service-control/report',body,role='agent',expected=409)
        assert not self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments']
        self.data['intentional_unknown']=dict(service_id=sid,runtime_id=a['runtime_id'],held_cpu=1,held_memory_mb=256,raw_deploy_operation='SUCCEEDED',observer_exit=-9,teardown_is_not_reconciliation=True)
        self.data['service_cases'].append(dict(name='observer death natural freshness and lease expiry retained quarantine',status='PASSED',service_id=sid));self.save()

    def lease_expired(self,sid):
        self.diagnostic('lease_connect_start',instance=self.name,service_id=sid,
                        database='researchdock',connect_timeout_s=2)
        phase='connect'
        try:
            with psycopg.connect(self.admin_dsn) as c:
                self.diagnostic('lease_connected',instance=self.name,service_id=sid,
                                backend_pid=c.info.backend_pid)
                phase='query';self.diagnostic('lease_query_start',instance=self.name,service_id=sid)
                row=c.execute('SELECT lease_until<=clock_timestamp(),clock_timestamp(),lease_until '
                              'FROM researchdock.service_runtimes WHERE service_id=%s AND held',(sid,)).fetchone()
                self.diagnostic('lease_query_end',instance=self.name,service_id=sid,
                                expired=row[0],database_time=row[1].isoformat(),lease_until=row[2].isoformat())
                return row[0]
        except Exception as exc:
            self.diagnostic('lease_database_error',instance=self.name,service_id=sid,
                            phase=phase,exception_type=type(exc).__name__,exception_message=str(exc))
            # Read-only instance diagnostics;no connection retry or lease mutation.
            for args in (
                ['inspect',self.name,'--format','{{json .State}}'],
                ['logs','--timestamps','--tail','60',self.name],
                ['exec',self.name,'pg_isready','-U','postgres','-d','researchdock','-t','2'],
            ):
                try:self.command(DOCKER+args,expected=None,timeout=10)
                except Exception as diagnostic_error:
                    self.diagnostic('lease_instance_diagnostic_error',exception_type=type(diagnostic_error).__name__)
            raise
