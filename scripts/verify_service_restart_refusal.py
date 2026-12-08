"""Actual identity/Engine refusal and conservative unknown-command quarantine."""
import json
import os
from pathlib import Path
import shlex
import shutil
from uuid import uuid4
import psycopg
from verify_api import DOCKER
from verify_service_restart import RestartRun
from service_agent import runtime

GATES=['source and unit checks','new isolated PostgreSQL','recovery schema and roles','trusted fixed v1 API',
       'wrong identity and unavailable Engine never recover','unresolved command is not replayed by new process','owned teardown retains unknown DB allocation']

class RefusalRun(RestartRun):
    def start_api(self):
        previous=os.environ.get('PATH','')
        if getattr(self,'unreachable',False):os.environ['PATH']=str(self.private/'unreachable-bin')+os.pathsep+previous
        try:super().start_api()
        finally:os.environ['PATH']=previous

    def refusal(self):
        sid,accepted,a,pid=self.fresh_healthy('refuse-recovery');self.expire(sid,a)
        body=dict(runtime_id=a['runtime_id'],lease_epoch=0,session_id=str(uuid4()))
        for role in ('A','B','worker','reader','reconciler',None):
            self.api('POST','/service-control/inventory',{},role=role,expected=401)
            self.api('POST','/service-control/recover',body,role=role,expected=401)
        # Same labels/name/image are insufficient: the replacement actual ID differs.
        original=runtime.name(a);renamed=original+'-fixture-original'
        self.command(DOCKER+['rename',original,renamed])
        opts=[v for k,value in runtime.labels(a).items() for v in ('--label',k+'='+value)]
        _,clone,_=self.command(DOCKER+['create','--name',original,'--network',runtime.network(a),
            '--publish','127.0.0.1::8080','--cpus','1','--memory','256m','--memory-swap','256m','--pids-limit','64',
            '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--restart','no']+opts+[a['image']])
        clone=clone.strip();assert clone!=a['container_id']
        response=self.api('POST','/service-control/recover',body,role='agent',expected=409)
        assert response['detail']['code']=='RECOVERY_EVIDENCE_UNAVAILABLE'
        self.command(DOCKER+['rm',original]);self.command(DOCKER+['rename',renamed,original])
        assert runtime.inspect(a,self.agent_config)['container_id']==a['container_id']
        wrapper=self.private/'unreachable-bin';wrapper.mkdir();docker=shutil.which('docker');assert docker
        (wrapper/'docker').write_text('#!/bin/sh\nshift 2\nexec '+shlex.quote(docker)+' --host '+shlex.quote('unix://'+str(self.private/'absent.sock'))+' "$@"\n');(wrapper/'docker').chmod(0o700)
        self.stop_api();self.unreachable=True;self.start_api()
        try:self.api('POST','/service-control/recover',body,role='agent',expected=409)
        finally:self.stop_api();self.unreachable=False;self.start_api()
        r=self.db_runtime(sid);assert r['held'] and r['lease_epoch']==0
        self.data['refusal_identity']=dict(service_id=sid,runtime_id=a['runtime_id'],original_container_id=a['container_id'],same_labels_replacement_container_id=clone,allocation_retained=True)
        self.refusal_service=sid;self.refusal_assignment=a;self.save()

    def uncertain(self):
        sid=self.refusal_service;a=self.refusal_assignment
        # Isolated privileged evidence fixture: emulate a durable command intent
        # whose external completion was lost. This is not an actual Engine timeout.
        with psycopg.connect(self.admin_dsn) as c:
            c.execute("INSERT INTO researchdock.service_events(service_id,runtime_id,operation_id,generation,actor,event,evidence) VALUES (%s,%s,%s,%s,'verifier-fixture','COMMAND_INTENT','{\"action\":\"START\",\"outcome\":\"OK\"}')",(sid,a['runtime_id'],a['operation_id'],a['generation']))
        body=dict(runtime_id=a['runtime_id'],lease_epoch=0,session_id=str(uuid4()))
        rejected=self.api('POST','/service-control/recover',body,role='agent',expected=409)
        assert rejected['detail']['code']=='UNRESOLVED_COMMANDS'
        self.launch_new()
        self.wait(lambda:self.has_rejection(),'new process startup refuses unknown command')
        self.stop_agent();r=self.db_runtime(sid);assert r['held'] and r['lease_epoch']==0
        with psycopg.connect(self.admin_dsn) as c:assert c.execute('SELECT count(*) FROM researchdock.service_recoveries WHERE runtime_id=%s',(a['runtime_id'],)).fetchone()[0]==0
        self.data['intentional_unknown']=dict(service_id=sid,runtime_id=a['runtime_id'],held_cpu=1,held_memory_mb=256,reason='unresolved command remains quarantined',synthetic_durable_intent_fixture=True)
        self.save()

    def has_rejection(self):
        logfile=self.folder/'agent-events.jsonl'
        return logfile.exists() and any(e.get('event')=='recovery_rejected' for e in map(json.loads,logfile.read_text().splitlines()))

    def run(self):
        self.data['kind']='M3S bounded restart conservative refusal'
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.refusal,self.uncertain],GATES)

if __name__=='__main__':raise SystemExit(RefusalRun().run())
