# Independent bounded Service-agent restart acceptance — 2026-12-02

**Restart entry executed:17 PASSED,0 FAILED,0 NOT_RUN;top-level shell exit0
observed directly.** This is independent execution of the final frozen snapshot,
not reuse of main's earlier smoke passes. Whole M3S remains IN_PROGRESS and
P1-09 understanding awaits the user. No update/rollback/UI/general recovery claim.
**Overall increment acceptance remains pending:current affected Service20
regression remains blocked;latest controlled run lost an owner GET response,
after a separately preserved PostgreSQL timeout.**

## Scope, command and source attribution

Read AGENTS,Service contract and restart rules,ADR-014/015,Phase03S,restart
read-only review,first-slice acceptance and previous independent report. Inspected
recovery selection/ledger/fencing,agent startup/volatile initialization,008 guard,
Service inspect identity and actual verifier assertions before acceptance.
No frozen implementation or verifier files were edited;no further delegation.

Actual command:`sh scripts/verify_service_restart.sh`,session23735,exit0.
It serially executed two fresh isolated DB/config/evidence environments:

| Suite | Actual record under runs/ | Passed / failed / not run |
| --- | --- | --- |
| Running/exited recovery,replay,race and invalidated candidate | researchdock-api-20261202T113455-7205decc/results.json |10/0/0 |
| Identity/Engine/unresolved-command refusal | researchdock-api-20261202T113841-7a8a4e13/results.json |7/0/0 |

The99-file freeze matched before execution and again after restart execution;
full manifest copied into both actual run directories as
stage-tester-source-freeze.json. Positive stage-tester-restart-audit.json records
counts,identities,ordering,zero drift and shell exit. All63 recorded subprocess
commands exited0 with both stdout/stderr files present;runtime expected409s are
asserted responses,not failed gates. All nine persisted lease-token response
fields were redacted. Private authentication/configuration values are not copied
into this report. Existing runs and first failures remain preserved.

## Independently observed restart paths

| Requirement / trigger | Actual observation | Evidence |
| --- | --- | --- |
| Old observer dies while original Service runs | Old PID58220 SIGKILL/-9;API/DB remain available;container stays RUNNING;natural15s stale and30s lease expiration,allocation held | Positive agent_processes,restart_timeline,API calls,lease checks and original CID inspect |
| Fresh process inventories rather than receiving old ownership | New PID58426 starts with prior initial_assignments removed;startup inventory/recover yields adopted event,current epoch1,new ownership;same Service/runtime/container | Agent startup code frozen;actual adopted event,service_http recover/DB audit,persistent runtime count1 |
| Handoff is not fresh health | Original observation.received_at unchanged by adoption,stale=true,route closed;first fresh current-epoch probe success1/PROBING and no access;second success2 restores HEALTHY/access | Three explicit gated restart_timeline snapshots and actual probe reports |
| No deployment replay | Same DEPLOY operation remains SUCCEEDED;one runtime/one recovery;new PID Docker trace has no create/start/network-create | Positive running restart_case,command ledger and timestamp-filtered service-docker.jsonl |
| Old reports cannot overwrite | Old captured token+epoch report409;old sync gets no assignment;current ownership unchanged | stale_report assertions,service_http and stale-report audit |
| Original container exits while observer absent | Old PID58534 SIGKILL/-9,original container exits0;API remains unaware/UNKNOWN until new PID58748 inventories and emits actual EXITED | Positive exited restart_case,raw Engine exit evidence and timestamped API snapshots |
| Exit observation is not deployment failure or release | desired RUNNING,historical sole DEPLOY SUCCEEDED,cleanup null,allocation still held | New EXITED snapshot,operation history/DB rows |
| Owner STOP releases exact capacity only after proof | STOP returns202/proxy503/held;current drain,API-independent exit and actual container/network absence precede one RELEASED;2CPU Job then claims and succeeds | restart_events.running/exited,service-docker.jsonl,release_event_at and Job started_at |
| Same-session replay/concurrency | Two identical session requests share recovery ID,only one applied;replay does not mint epoch2 or reset again | Positive duplicate-recovery API replies/DB count |
| Distinct-session actual race | Two concurrent process-session IDs produce one applied winner and one409;one audited handoff | Positive different-session-race,ThreadPool HTTP and recovery count1 |
| Candidate changes during external inspect | Deterministic inspect barrier;owner STOP changes intent;recover409 after final lock/recheck,no epoch handoff | Positive candidate-race,API event sequence,held runtime epoch0 |
| Same-label/image replacement is insufficient | Original renamed temporarily;new same-name/image/labels container has a different actual ID;recover409;original restored | Refusal refusal_identity,CIDs,raw Docker commands;adapter checks pinned CID before allowed-state decision |
| Engine cannot be inspected | API subprocess Docker uses deliberately absent Unix socket;recovery409,epoch0/allocation unchanged | Refusal API generations,typed RECOVERY_EVIDENCE_UNAVAILABLE and owned original restored afterward |
| Unpaired startup command | Isolated privileged fixture appends unmatched START intent;direct recover409 UNRESOLVED_COMMANDS;new agent inventory refuses without replay | Refusal synthetic intent record,new-process recovery_rejected,zero recoveries/held capacity |
| Capability boundary | A/B,Job Worker,scheduling reader,reconcile-only and no credential cannot inventory/recover | Refusal real API401 assertions;Service capability remains separate |

The live/exited end-to-end recovery paths use genuinely new processes without
old assignments. Replay/race tests separately bootstrap the winner's recovered
assignment to complete cleanup;they do not establish another bootstrap-free
startup path. Unpaired command is a synthetic durable-ledger fixture,not a claim
that a real ambiguous Engine timeout was recovered.

### Identity and capacity ordering

Live path:Service aeccdfdf-6d0b-463f-a470-7704b779f038;
DEPLOY f2fcf674-83d0-43d4-81a8-7c2715657591;
runtime e0fa102e-98d5-469f-8ea6-6559de5d0303;
original CID9020f05439036ac80ca1d5656397c61b996491672a518760e9230e49169cbd89.
Original reservation survives observer death/handoff/two probes. One owner STOP
releases it at DB event03:35:40.249388Z;Job382c8f79-446b-4e33-b810-be6f5ec38b0f
has DB claim time03:35:40.392642Z,then succeeds.

Exited path:Service a39cc39a-a08b-434e-a347-05bda451e73e;
runtime2811ee86-10df-4677-859c-594b5ebb645b;
CID446a02290eb83090ad706e734d7106e9b7ded6237f4db821fb318c139bafe9a4.
Owner STOP release event03:36:19.303340Z precedes Job69b36785-cb62-4ed7-b34c-f7e9ed46a8b1
claim03:36:19.484462Z. Release event time is DB audit insertion,not a measured
commit timestamp;shared node locking serializes subsequent Job claim after the
release transaction. Probe/host/Engine clocks are not subtracted across domains.

## Quarantine and evidence limits

Positive final candidate-race DB retains one Service allocation1CPU/256MiB after
owner STOP invalidates the narrowly eligible recovery path. Refusal DB separately
retains one1CPU/256MiB allocation for unresolved command evidence. Verifier-owned
container/network teardown does not edit those reservations or impersonate a
successful product reconciliation. Normal recovered STOP paths release once.
Both stopped isolated DBs/volumes/private configs/evidence remain retained.

Missing/legacy-unpinned/current-image/deployment mismatch and ledger rejection
are specified guards;only the directly executed variants above are runtime
claims. Arbitrary in-flight Docker-command recovery,offline pending/failed STOP,
missing-resource cleanup,automatic takeover loops,relaunch,target migration,
v2 update/rollback,Service UI and whole-stage load/demo remain outside this
bounded increment. Completed successful DEPLOY adoption is not generic node
recovery or an exactly-once execution guarantee.

## Regression selection

The prior M3 permission15/loss11/cancel13 snapshots were reopened. Their mapped
production differences are limited to api/services.py and api/service_state.py;
Job control,shared scheduling/diagnostic code,Worker/runtime and Job migrations
match. New008 is additive Service-only. Old Job evidence retains its original
scope;no claim that old results ran new Service code. Therefore rerun the current
original Service entry20 gates,covering changed agent/control behavior;do not
repeat unaffected full M1/M2/M3 Job suites. Restart live/exited paths themselves
add two real queued Job→release→claim assertions on the current snapshot.

Current original Service regression execution is recorded below when complete.

### Preserved first affected regression failure

The current original Service regression was actually started after restart17
passed. It failed at startup-deadline/late-health gate in
runs/researchdock-api-20261202T113946-fd11e666/results.json:
10 passed (including cleanup),1 failed,3 remaining core gates not run;the serial
queue6 did not execute. Thus this first20-entry attempt accounts for10 passed,
1 failed,9 not run. Trace:failure-10.traceback.txt;API:api-4.log;agent events and
service-docker.jsonl remain intact. Main was notified immediately;stage_tester
did not modify frozen files or apply a repair. Overall increment closure waits
for the affected regression repair/retest despite the independent restart17 pass.

The failed assertion waited40s for DEPLOY FAILED but operation0e4a9ddd-ecb4-413d-998e-1618be8edd38
had already SUCCEEDED at03:41:15.052673Z. Servicec3385f5d-883c-4817-be2e-e31a891667bc
first agent probe at03:41:13.739617Z was HTTP200,and subsequent probes stayed200.
The verifier's SIGUSR1 Docker command returned0 at11:41:13.580907+08:00 but the
intended503 condition was never observed. This supports a fault-establishment
problem,not an assertion that timeout handling failed under demonstrated503.
Possible handler-startup timing was reported as an inference requiring repair/
verification,not an established production cause. Recommended fixture repair:
confirm root HTTP ready,send fault signal,observe actual503,then release first
probe gate. No production deadline-policy change was recommended.

### Second affected regression run — fault establishment repaired

Main changed only service_cases.py's late_health fixture:wait for fixed root HTTP
readiness,send SIGUSR1,verify actual /healthz503 before releasing first probe.
The other98 frozen files and all production/restart code stayed unchanged.
Independent second execution of `sh scripts/verify_service.sh` returned actual
shell exit1(session64051):researchdock-api-20261202T114800-487e3b64.
Core12 passed,1 failed,1 not run;the sequential queue6 did not execute. Original
113946 failure remains unchanged. The narrow fixture diff is preserved there;
this helper is not called by RestartRun,so the independent restart17 evidence
retains its production applicability without another unrelated rerun.

Repaired fault evidence:actual503 verified11:49:29.485833+08:00,first agent probe
03:49:29.620525Z reports HTTP_STATUS_FAILED503. The startup-deadline/late-health
gate passed;the first fixture-establishment issue is closed by new evidence.

A later gate failed independently:Job blocks Service under shared node budget,
failure-12.traceback.txt,POST/control/attempts/6ca3713c-7e43-4bcf-8773-6f289e6db22c/report
returned409 'expired,foreign or terminal attempt'. api-7.log records claim end
04:10:33.947582Z and report start04:10:49.220580Z. Host request timestamps differ
by about15.3s,so this report does not assume a demonstrated30s natural expiry.
Precise ownership/current state/DB lease evidence is needed to identify which
guard rejected publication. Main was notified immediately;independent tester
made no frozen repair and paused closure. This is separate from the earlier
503 fixture issue,not a BuildKit/permission failure. Whole-increment acceptance
remains pending the affected regression repair/retest.

### Read-only diagnostic correction for second regression failure

Main preserved and read-only inspected the original failed DB (then stopped it),
adding job-fencing-diagnostic.json without changing original results. The actual
attempt belongs to worker-a,is_current=true,and both Job/attempt are UNKNOWN.
DB started_at03:50:29.105744Z,lease_until03:50:59.105740Z;the recorded 'lease expired'
event is04:10:49.235698Z. DB claim-to-expiry event spans1220.129954s while host API
request records span about15.3s. This establishes environment time-domain
noncontinuity affecting the verifier,not foreign ownership or an authorization
regression. The exact VM/host synchronization mechanism is not established.
Production correctly retained UNKNOWN and rejected an expired report. No lease,
clock,guard or production fix was made;the earlier unresolved-cause statement
above describes the initial inspection and is superseded by this DB evidence.

Before one further fresh-DB full Service20 verification,the tester sampled host
UTC and Engine SystemTime twice. Diagnostic offsets were0.666319s and0.141264s
in the short sample window,without a large jump. Samples are in the new actual
run researchdock-api-20261202T121621-2e7737fe/stage-tester-clock-before.json.
These offsets are environmental diagnostics only,not execution/lease arithmetic
or proof that clocks can never jump later. No clocks were adjusted. Another
unstable run would be reported as an environment blocker,not retried indefinitely.


### Last bounded environment recheck — do not repeat indefinitely

With the short-window host/Engine diagnostic stable and unchanged99-file source,
ran the full Service entry once more on a new DB:
researchdock-api-20261202T121621-2e7737fe. Actual shell exit1(session9009).
Core13 PASSED,1 FAILED_OR_BLOCKED,0 NOT_RUN;sequential queue6 NOT_RUN.
Both previously failed gates(startup fault establishment and mixed Job/Service
release) passed. The remaining observer-loss gate reached stale UNKNOWN and
proxy503,then failed while psycopg.connect(admin_dsn) checked natural lease
expiry:ConnectionTimeout,not a false health or release assertion.

Evidence:failure-13.traceback.txt at service_cases.py lease_expired;api-8.log
shows successful Service GETs immediately before proxy503. This does not prove
permanent PostgreSQL failure;it establishes connection unavailability to this
verifier at that point,whose underlying cause remains unknown. Cleanup passed
and final DB retains one held UNKNOWN allocation. No retry/timeout adjustment,
production fix,clock adjustment or reservation clearing was applied.99freeze
still matches. No further automatic rerun is performed after this environment
blocker;main was notified immediately.

Current conclusion:independent restart17 passed and remains applicable to the
production-identical code;the required current original-Service20 regression
has not fully passed. Therefore bounded increment acceptance is NOT CLOSED.
Next concrete prerequisite is diagnosing/restoring reliable local PostgreSQL
connectivity,then authorizing one evidence-preserving current20 rerun. M3S stays
IN_PROGRESS and P1-09 remains pending.

### Task-scoped idle-sleep-inhibited final control

Main additionally inspected the prior DB availability incident:postgres-availability-
diagnostic.json in121621 records no OOM/restart,normal verifier stop,an authentication
timeout in PostgreSQL,and later successful cleanup DB read. A transient connection
failure is demonstrated;wrong credentials or a permanent DB outage are not.
Its underlying cause remains unknown.

Under explicit authorization,executed one final controlled command:
`/usr/bin/caffeinate -i sh scripts/verify_service.sh`. Inhibition is confined to
that command lifetime and releases on exit;no persistent OS setting,source,
clock or lease change. **Actual top-level exit1(session38103)**:
researchdock-api-20261202T122540-e6ee8481. Core5 passed,1 failed,8 not run;
queue6 not run(total5 passed,1 failed,14 not run). No further automatic retry.

The failure is RemoteDisconnected while polling owner GET
/services/71ff2c1d-70a6-46a4-9626-0b0c8a1ef15b for STOP completion.
failure-05.traceback.txt and api-2.log retain raw evidence. Trace service-0068
starts04:25:58.248441Z and records server http200 end04:25:58.461965Z;client
received no response. Last successful0067 showed STOPPING and held allocation.
API PID70651 later exits-15 under verifier cleanup;there is no evidence here of
an earlier API process crash. A server response-end record is not proof the
client received its body. Do not assume the same cause as the historical
November report disconnect merely because the exception class matches.

A host/Engine diagnostic was sampled at04:26:15Z,which timestamp correlation
shows was after the controlled child finished cleanup. Its initial 'early during'
label was corrected in stage-tester-controlled-clock.json;it is not a fabricated
pre-command measurement. The prior real preflight remains attached to121621.
No claim is made that idle sleep caused any failure or that caffeinate cures the
environment.99freeze remains unchanged;stage-tester-controlled-entry-audit.json
records the actual failure/counts/control condition.

Final current disposition remains **affected regression blocked;increment not
closed**. Restart17 is a passed bounded feature execution,not a substitute for
current Service20 regression. Further work should diagnose the new correlated
HTTP disconnect/DB availability before another separately authorized rerun.
M3S IN_PROGRESS;P1-09 pending. All four failed regression directories and their
original results remain retained,with repairs/diagnostics appended separately.
