"""Current focused cancellation/deadline regression using accepted local images."""
import hashlib
import json
from verify_ui import UIRun
from verify_cancel import CancelRun
from verify_api import ROOT, DOCKER

BASELINE='runs/researchdock-api-20261130T164127-70425ba5/results.json'


class CurrentCancelRun(UIRun):
    def __init__(self):
        super().__init__()
        baseline=json.loads((ROOT/BASELINE).read_text())
        for name in ('tests/worker_fault.py','tasks/statistics/stats_cli.py','tasks/statistics/Dockerfile'):
            assert baseline['source_sha256'][name]==hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        self.data.update(kind='M3 exit current focused cancellation and deadline regression',
                         scope='original thirteen gates, current production code; cached immutable fixtures',
                         test_only_fault_images=baseline['test_only_fault_images'])
        self.save()

    def image(self):
        super().image()
        for image in self.data['test_only_fault_images'].values():
            self.command(DOCKER+['image','inspect',image,'--format','{{.Id}}'])
        self.stop_api()
        dataset=self.private/'cancel-synthetic.csv'
        dataset.write_text('group,value\nalpha,1\nalpha,3\nbeta,10\n');dataset.chmod(0o444)
        digest=hashlib.sha256(dataset.read_bytes()).hexdigest()
        for config in [self.control]+self.workers:
            config.update(dataset=str(dataset.resolve()),dataset_sha256=digest)
        self.private_json('control.json',self.control);self.start_api()
        self.data['dataset_sha256']=digest
        self.save()

    def run(self):
        return CancelRun.run(self)


if __name__=='__main__':raise SystemExit(CurrentCancelRun().run())
