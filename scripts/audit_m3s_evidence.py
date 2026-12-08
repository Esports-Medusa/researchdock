"""Read archived execution evidence; no API, database or Docker operations."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid

ROOT=Path(__file__).resolve().parents[1]
RUNS=[('20261203','023315-6f627087'),('20261203','023649-058fdfd7'),('20261203','014711-cdebdf41'),('20261203','015254-fcab98b9'),('20261203','010358-471c33a3'),('20261203','010522-4362e6af'),('20261202','220535-c2dd8b00'),('20261202','221313-2bbda1c5'),('20261202','221641-50885499'),('20261203','120628-15107d60'),('20261203','120710-f8b2991f'),('20261203','120756-68562400'),('20261203','121059-a8dc6b58')]

def digest(raw):return hashlib.sha256(raw).hexdigest()

def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    folder=ROOT/'runs'/('m3s-evidence-audit-'+stamp+'-'+uuid.uuid4().hex[:8]);folder.mkdir()
    result=dict(kind='Executed static-only historical evidence audit',command='.local/api-venv/bin/python scripts/audit_m3s_evidence.py',runs=[],failure=None,source_sha256={})
    for base in ('api','service_agent','worker','tasks','scripts','tests','web/src','web/tests'):
        for p in sorted((ROOT/base).rglob('*')):
            if p.is_file() and p.suffix in ('.py','.sql','.js','.mjs','.vue','.json','.sh'):
                result['source_sha256'][str(p.relative_to(ROOT))]=digest(p.read_bytes())
    code=(ROOT/'api/services.py').read_text()
    start=code.index('        def stable(identifier):')
    end=code.index('        return view',start)
    before_dto=code[:start]+code[end:]
    try:
        for date,suffix in RUNS:
            name='researchdock-api-'+date+'T'+suffix;path=ROOT/'runs'/name
            r=json.loads((path/'results.json').read_text());assert r['status']=='PASSED',name
            counts={state:sum(c['status']==state for c in r['checks']) for state in ('PASSED','FAILED_OR_BLOCKED','NOT_RUN')}
            assert counts['FAILED_OR_BLOCKED']==counts['NOT_RUN']==0
            missing=[c[k] for c in r['commands'] for k in ('stdout','stderr') if not (path/c[k]).is_file()];assert not missing,(name,missing)
            changed=[]
            for rel,old in r['source_sha256'].items():
                current=ROOT/rel;assert current.is_file(),rel
                if digest(current.read_bytes())!=old:
                    if rel=='api/services.py':
                        assert digest(before_dto.encode())==old,(name,'DTO delta is not exact')
                        basis='Removing exactly the service-scoped stable_revisions DTO block reproduces archived SHA256; current owner DTO covered by permission run.'
                    elif rel=='scripts/verify_service_rollback.py':
                        assert suffix in ('220535-c2dd8b00','221313-2bbda1c5','221641-50885499'),name
                        basis='Archived broad script inventory; these failed-update/restart entries do not invoke RollbackRun. Extracted positive helper re-executed in 010522-4362e6af.'
                    else:raise AssertionError((name,rel,'unreviewed drift'))
                    changed.append(dict(path=rel,archived_sha256=old,current_sha256=digest(current.read_bytes()),basis=basis))
            result['runs'].append(dict(run=name,counts=counts,in_run_drift=r.get('source_changed_during_run'),changed=changed,command_count=len(r['commands']),nonzero_subcommands=[dict(argv=c['argv'],exit_code=c['exit_code']) for c in r['commands'] if c['exit_code']!=0],results_sha256=digest((path/'results.json').read_bytes()),top_level_exit_source='Historical independent report; not inferred from results PASSED'))
    except Exception as exc:result['failure']=str(exc)
    result['exit_code']=1 if result['failure'] else 0
    (folder/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    (folder/'stdout.txt').write_text('Static-only audit of '+str(len(result['runs']))+' historical records; no product suite rerun.\n')
    (folder/'stderr.txt').write_text((result['failure'] or '')+'\n')
    print(str(folder.relative_to(ROOT))+'/audit.json');return result['exit_code']

if __name__=='__main__':raise SystemExit(main())
