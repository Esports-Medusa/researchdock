"""Real queued-Job precedence and never-claimed Service cleanup supplement."""
import hashlib
from pathlib import Path
from verify_service import ServiceRun,BODY


class QueueRun(ServiceRun):
    def queue_precedence(self):
        job=self.submit('queued-job-priority',cpu=1,memory_mb=256)
        sid=self.api('POST','/services',BODY,key='queued-service',expected=202)['service_id']
        reply=self.api('POST','/service-control/sync',dict(leases=[]),role='agent')
        assert not reply['assignments'] and self.db_runtime(sid) is None
        op=self.api('GET',f'/services/{sid}/operations')['operations'][0]
        assert op['state']=='PENDING' and op['reason']=='WAITING_JOB_QUEUE'
        self.api('POST',f'/services/{sid}/stop',{},key='stop-never-claimed',expected=202)
        stopped=self.mark('never-claimed STOP bypasses queued Job',sid)
        assert stopped['effective_state']=='STOPPED' and not stopped['reservation']['held']
        self.api('POST',f'/services/{sid}/delete',{},key='delete-never-claimed',expected=202)
        assert self.view(sid)['effective_state']=='DELETED'
        self.http('POST',f'/jobs/{job}/cancel',{},expected=200)
        self.data['queue_precedence']=dict(service_id=sid,job_id=job,operation_id=op['id'],
            queue_reason=op['reason'],held=False,never_claimed_stop='STOPPED',delete='DELETED')
        self.save()

    def run(self):
        self.data['kind']='M3S queued-Job precedence and never-claimed cleanup'
        self.data['queue_script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.queue_precedence],
            ['environment','new PostgreSQL','migrations','images API','queued Job precedence and never-claimed stop delete','owned cleanup'])


if __name__=='__main__':raise SystemExit(QueueRun().run())
