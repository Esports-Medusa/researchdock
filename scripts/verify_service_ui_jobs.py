"""Original M3 browser workflow on the attributed Service-UI snapshot."""
import hashlib
import json
from verify_ui import UIRun
from verify_service import ServiceRun
from verify_api import ROOT, DOCKER


class JobUIRegression(UIRun):
    postgres=ServiceRun.postgres
    def command(self,args,**kwargs):
        if getattr(self,'db_subnet',None) and args[:len(DOCKER)+2]==DOCKER+['network','create']:
            args=args[:-1]+['--subnet',self.db_subnet,args[-1]]
        return super().command(args,**kwargs)

    def environment(self):
        ServiceRun.environment(self)
        for args in (['node','--version'],['npm','--version'],['npm','--prefix','web','ls','--depth=0','--json'],
                     ['npm','--prefix','web','test'],['npm','--prefix','web','run','build']):
            self.command(args,timeout=120)
        baseline='runs/researchdock-api-20261203T010522-4362e6af/results.json'
        old=json.loads((ROOT/baseline).read_text())
        changed=[n for n,h in old['source_sha256'].items() if n.startswith(('api/','worker/','tasks/','service_agent/'))
                 and hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h]
        assert set(changed)<= {'api/services.py'},changed
        self.data.update(baseline=baseline,production_changes_from_baseline=changed,
            scope='original M3 real Chrome Job and scheduling-reader workflow; Service stable-version read projection only backend change')
        self.data['build_sha256']={str(p.relative_to(ROOT/'web/dist')):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT/'web/dist').rglob('*') if p.is_file()};self.save()


if __name__=='__main__':raise SystemExit(JobUIRegression().run())
