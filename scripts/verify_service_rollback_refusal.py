"""Real failed-v2 held allocation has no previous-stable rollback target."""
from verify_service_update_failure import FailedUpdateRun


class RefusalRun(FailedUpdateRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S rollback refusal after failed first v2 update',
            scope='previous=null rejects rollback;original late-health and owner STOP retained')
        self.save()

    def fail_startup(self):
        super().fail_startup()
        before=self.counts(self.sid);chain=self.stable_chain()
        for role,status in [('B',404),('agent',401),('worker',401),('reader',401),('reconciler',401),(None,401)]:
            self.api('POST',f'/services/{self.sid}/rollback',{},role=role,key='foreign-rollback',expected=status)
        rejected=self.api('POST',f'/services/{self.sid}/rollback',{},key='rollback-failed-v2',expected=409)
        assert rejected['detail']['code']=='NO_PREVIOUS_STABLE'
        assert self.counts(self.sid)==before and self.stable_chain()==chain
        assert self.check_chain_and_history()==self.failed_operation
        self.point('rollback refused:stable v1 is not previous',self.sid,503,None)
        self.data['rollback_refusal']=dict(reason='NO_PREVIOUS_STABLE',counts_before=before,
            counts_after=self.counts(self.sid),stable_chain=chain,no_rollback_operation=True,
            v2_reservation_still_held=True)
        self.save()


if __name__=='__main__':raise SystemExit(RefusalRun().run())
