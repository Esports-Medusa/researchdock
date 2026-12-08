"""Existing M3 gates with isolated cached bootstrap for the Service capacity extension."""
import hashlib
import json
import secrets
import shlex
import shutil
import sys
from verify_api import ROOT,DOCKER
from verify_permissions import PermissionsRun,LOAD
from verify_worker_loss import WorkerLossRun
from verify_m3_cancel import CurrentCancelRun
from verify_service import ServiceRun

class CachedBootstrap:
    def command(self,args,**kwargs):
        if getattr(self,'db_subnet',None) and args[:len(DOCKER)+2]==DOCKER+['network','create']:
            args=args[:-1]+['--subnet',self.db_subnet,args[-1]]
        return super().command(args,**kwargs)
    postgres=ServiceRun.postgres

class PermissionRegression(CachedBootstrap,PermissionsRun):
    def environment(self):
        self.command([sys.executable,'-m','pip','check'])
        self.command([sys.executable,'-m','unittest','discover','-s','tests','-p','test_scheduling.py'])
        old=json.loads((ROOT/LOAD).read_text())
        changed=[n for n,h in old['source_sha256'].items() if n.startswith(('api/','worker/','tasks/')) and hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h]
        assert set(changed)<= {'api/main.py','api/control.py','api/scheduling.py'},changed
        self.data['production_changes_from_load_baseline']=changed
        self.data['scope']='original fifteen permission gates; Service-aware shared reservation query; no Service credentials enabled'
        self.save()

class LossRegression(CachedBootstrap,WorkerLossRun):
    def __init__(self):
        super().__init__();self.passwords.append(secrets.token_urlsafe(32))
    def image(self):
        PermissionsRun.image(self)
        self.data['test_only_fault_images']={'timeout':self.timeout_image}
        self.select_image(self.timeout_image)
        self.data['held_image']=self.timeout_image
        wrapper=self.private/'unreachable-bin';wrapper.mkdir()
        docker=shutil.which('docker');assert docker
        (wrapper/'docker').write_text('#!/bin/sh\nshift 2\nexec '+shlex.quote(docker)+' --host '+shlex.quote('unix://'+str(self.private/'absent.sock'))+' "$@"\n')
        (wrapper/'docker').chmod(0o700);self.save()

class CancellationRegression(CachedBootstrap,CurrentCancelRun):
    pass

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('suite',choices=['permissions','loss','cancel']);args=p.parse_args()
    raise SystemExit(dict(permissions=PermissionRegression,loss=LossRegression,cancel=CancellationRegression)[args.suite]().run())
