# Development log

## DL-20261202-001 — bounded Service-agent restart; regression remains open

- Read repository instructions,phase/status,ADR-014/Service contract and accepted
  v1 evidence. Read-only service_reuse_review confirmed persistent runtime and
  command ledger are reusable,but old process-local created/sequence state is
  insufficient. Phase03S does not require update before this bounded inventory.
- Added migration008 immutable deployment/image/container pins and audited
  epoch/session handoff;API inventory/recover independently inspect exact owned
  original and recheck intent/ledger under lock. Agent startup adopts completed
  v1 without CREATE/START replay,requires new observations/probes,and preserves
  history/capacity. EXITED alone never releases;normal STOP proof chain applies.
- Added deterministic ledger/state units and real restart/refusal entrypoints.
  Independent stage_tester froze99 files and executed root
  `sh scripts/verify_service_restart.sh`:113455-7205decc10/10 plus
  113841-7a8a4e13 7/7,top-level exit0;18 units passed. Exact processes,containers,
  new probe times,release/Job claim order and retained negative allocations are
  linked in [restart evidence](M3S_RESTART_ACCEPTANCE.md) and independent report.
- Affected original-Service regression first113946-fd11e666 failed because
  SIGUSR1 exit0 had not established HTTP503. Repaired only late_health fixture
  to prove actual readiness/503 before releasing probe gate;no timeout change.
  Preserved first source/diff/failure. Other98 freeze entries unchanged;restart
  cases do not invoke this helper,so their production evidence remains applicable.
- Subsequent independent114800-487e3b64 showed DB-time lease expiry across a
  measured clock-domain discontinuity,not an invalid fencing assertion;readonly
  diagnostic retained.121621-2e7737fe passed13 core gates but hit PostgreSQL
  ConnectionTimeout;diagnostic showed transient authentication timeout,no OOM
  or restart,and later successful cleanup read. Exact underlying causes unknown.
- One task-scoped caffeinate control122540-e6ee8481 exited1,5 passed/1 failed/
  14 not run across20 gates:owner GET RemoteDisconnected while polling STOP.
  Server trace service-0068 ended200 but client received no response;API was
  subsequently terminated by verifier cleanup. No preceding crash or sleep
  attribution established. This new GET loss is not assumed to share the cause
  of historical November report disconnect. No further unconditional reruns.
- All original failures/runs/isolated DB data preserved. Only owned test process/
  container cleanup,no caches/volumes/global resources removed. No Job claim or
  capacity algorithm changes;independent tester selected first-Service regression.
  Updated ADR/status/phase/restart records:feature17 passed but affected20
  regression not closed;increment NOT CLOSED,M3S IN_PROGRESS,P1-09 pending.
  Next:diagnose HTTP response loss/DB availability,then complete the affected
  entry. No update/rollback/UI/demo,dependency install,commit or push.

## DL-20261202-002 — preserved-failure diagnosis and current Service regression closure

- User authorized two parallel read-only incident reviews. Main waited for both
  summaries before choosing instrumentation;reviewers changed no files/processes.
  HTTP122540 STOP0062 has direct two-sided trace evidence;failed poll↔0068 is
  only strong ordering/path/time inference because old client exceptions were
  not recorded. Last0067 STOPPING/held and final DB held1 are known;old STOP
  terminal state remains unknown. Agent pre-send records are not acknowledgements.
- DB121621 failure is main verifier connect in lease_expired,not API;cleanup
  began afterward. Later PG authentication timeout lacks connection correlation.
  Exact TCP/authentication/time-domain cause remains unknown. See
  [read-only findings and limits](M3S_FAILURE_DIAGNOSIS.md).
- Added transparent client trace start/error/read,ASGI send/receive/error events,
  connect/query PID/monotonic/backendPID/DBtime,and exception-time instance-only
  read diagnostics. Original errors still raise;STOP failure follow-up reads
  remain distinct. No request replay,timeout/lease/clock/production changes.
  Nineteen related unit tests passed,including deterministic error preservation
  and credential redaction. All prior failed results/data remain untouched.
- Froze100 files,then paused modifications for independent stage_tester.
  Actual `sh scripts/verify_service.sh` exited0:125310-61012d63 core14/0/0,
  125623-a37158bb queue6/0/0,total20/0/0.62 child commands exited0;source
  manifests unchanged before/after. [Independent report](M3S_DIAGNOSTIC_STAGE_TESTER.md).
- 751 paired client requests/read events,zero client errors;2012 ASGI sends
  returned without exception/disconnect.88 direct lease connections7.36–13.92ms,
  queries1.69–3.21ms,natural expiry observed. No automatic retry. Both incidents
  were not reproduced under this execution;do not describe successful retest
  as root-cause repair or permanent availability proof.
- New normal STOP releases at DB event04:53:32.431642Z;blocked Job claims
  04:53:32.653137Z then succeeds. Node lock supplies ordering,not a measured commit
  timestamp. Core intentional observer-loss UNKNOWN retains1 allocation;
  queue ends0. No negative reservation cleared to pass,no existing resources
  pruned. Old first-failure directories and stopped isolated DBs remain preserved.
- Independent audit confirms restart17 API/agent/Worker/container/migration/
  contract and key assertions unchanged;no redundant restart rerun. Combined
  current20 and applicable17 close only the bounded restart increment. Updated
  acceptance/STATUS/Phase03S/ADR-015 after testing completed. M3S IN_PROGRESS,
  update/rollback and other phase gates open,P1-09 awaits user. No commit/push.

## DL-20261202-003 — healthy fixed local Service v1→v2 update

- **Time:** First retained execution2026-12-02T14:15:06+08:00;closure record
  2026-12-02T21:02:41+08:00(UTC clock converted to Asia/Shanghai).
- **Objective:** Deliver only healthy fixed local v1→v2. Read AGENTS,STATUS/PLAN/Phase03S,ADR-014,Service contract and final bounded
  restart closure. Delegated one read-only current-code review;main waited for
  key findings before switching implementation. Existing stop-first/no-surge
  policy applies:acceptance closes entry;exact old cleanup before new resource
  claim;new claim respects queued Jobs/budget;two fresh v2 probes before access.
- **Changes:** Added009 immutable revisions/guarded desired pointer and UPDATE phases.
  Preserved001–008,original request/runtime/history and v1 fixed image source.
  Added separate trusted v2 context,operator digest catalog,owner update route,
  runtime-revision assignments,independent stage deadlines and stable(v2,v1).
  Reused existing drain/exit/absence release and Job admission predicate;no
  inherited reservation slot or overlap. Added update projection units and real
  API entry plus committed allocation ledger. Existing Service units now21 pass.
- **Checks executed:** Import-order preflight failed before run initialization and was corrected;
  no invented run record.141506-36188222 retains sandbox Docker denial;approved
  outside-sandbox execution followed.164031-69710625 retains7/1/1:the new test
  trigger accessed NEW.state on a Service row,rolling back release. Original PG
  log confirms collector defect,not production cleanup cause. Nested table
  branches repair only ledger;original failed DB/results preserved. Main fresh
  170658-731ad6ce passed9/9 before independent freeze.
- Froze114 files and paused all mutations for stage_tester. Independent
  `sh scripts/verify_service_update.sh`:202708-3a91a67d9/0/0,root exit0.
  Same Service owner observations v1/503/503/v2,with extra old-cleaned/Job-wait
  point. Same-key concurrent replay(after initial acceptance)and post-success
  replay preserve one UPDATE,two total runtimes,one held Service;old reports409.
  Actual image/runtime/CID pairs and normal final STOP belong to
  [acceptance](M3S_UPDATE_ACCEPTANCE.md),not chat-derived identities.
- **Observed results:** Ordered committed curve1→0→Job2CPU→0→newService1→0,Service peak1,totalCPU2,
  memory256MiB. Engine intervals independently show old exit→Job→v2 start.
  New v2 checked_at12:27:29.615389Z then12:27:30.964025Z;second pass promotes
  UPDATE/history,not the first. No cross-clock duration assertion or sampled-only
  no-overlap claim. Old DEPLOY remains SUCCEEDED,stable(v2,v1),normal STOP held0.
- Affected originalService20 rerun202820-37fb0ead14/0/0 plus203134-1296687b6/0/0,
  root exit0. Assignment/projection/009 affect restart,so original17 was actually
  rerun204750-dc14038810/0/0 plus205115-662632ac7/0/0,root exit0. Total46/0/0,
  all114 freeze hashes unchanged during tests,155 zero-exit child commands and
  310 outputs retained. Deliberate original/restart UNKNOWN counterexamples keep
  allocations;normal update and queue end0. Shared Job implementation unchanged;
  no unrelated M1/M2/full Job suite replay. [Independent report](M3S_UPDATE_STAGE_TESTER.md).
- Updated progress documents only after tester released freeze. Accept only
  healthy fixed local update;failed update/rollback,UPDATE-interrupted recovery,
  UI/phase workload/demo remain separate open increments. Historical transport/
  DB incidents remain not reproduced/root unknown. M3S IN_PROGRESS,P1-09 awaits
  user,no new subagent implementation,cloud,dependency installation,commit/push.
- **Not executed:** Failed-update/rollback acceptance,version-operation takeover,
  populated legacy-DB upgrade,Service UI,phase load/demo and unrelated M1/M2 suites.
- **Open issues:** Remaining Phase03S gates and historical root-cause-unknown
  transport/DB incidents;no claim that successful update repairs those causes.

## DL-20261202-004 — fixed v2 startup503 failure,late health and explicit STOP

- **Time:** First retained execution2026-12-02T21:16:09+08:00;closure record
  2026-12-02T21:24:12+08:00(UTC clock converted to Asia/Shanghai).
- **Objective:** Accept only healthy-v1→fixed-v2 failing startup health. Read
  AGENTS,STATUS/PLAN,ADR-014,contract,Phase03S,healthy acceptance/independent
  report. Read-only reviewer confirmed existing deadline,stable/history,late
  health and owner-STOP guards;main waited for key findings before changes.
- **Changes:** No product/API/agent/image/migration/scheduler changes needed.
  Extracted existing positive verifier preparation into prepare_v2,then added
  verify_service_update_failure.py/.sh and contract clarification. Preserve
  complete stable chain/version/image/config,original DEPLOY,exact old absence,
  distinct probe/owner503 evidence,original-key replay counts,late real reports,
  and exact proof-ordered release. No automatic rollback/cleanup/retry policy.
- **Checks executed:**21 Service units pass. First211609-e053753c retains
  sandbox Docker permission denial;approved outside-sandbox main smoke
  211640-b5fe7cfc passed10/0/0. Froze117 files and paused changes for independent
  stage_tester:failure211906-ef6659a9=10/0/0;healthy positive
  212042-b1e10df1=9/0/0,both root exit0.64 child commands/128 outputs complete,
  both source-drift arrays empty,freeze unchanged during tests.
- **Observed results:**Two503s mark UNHEALTHY but UPDATE remains RUNNING until
  natural deadline13:19:52.968337Z;FAILED completion13:19:53.938829Z. No
  deadline/lease edit or cross-clock elapsed criterion. Sixteen actual503 probes
  bind exact v2 runtime/CID/op/gen2/epoch0;late200 observations44/45 are actually
  accepted but cannot rewrite FAILED/promote/open route. Stable chain remains
  full(v1,null),config service-a;v1 original DEPLOY fields unchanged and CID/
  network removed. Same-key counts remain2 operations/2 runtimes/1 held.
  Failed v2 remains running/held. Owner STOP5515d170-21e3-41f5-8d9c-a9b671ddd645
  drains48,verifies exit52,drains54,uniquely releases55;normal final occupancy0.
  [Acceptance](M3S_FAILED_UPDATE_ACCEPTANCE.md),[independent report](M3S_FAILED_UPDATE_STAGE_TESTER.md).
- **Not executed:**Original20/restart17 were not rerun:all relevant production
  hashes and their invoked verifier paths match the accepted records;only
  UpdateRun/FailedUpdateRun call the extracted helper,covered by new healthy9.
  Do not claim the old whole-script footprint is identical or these are fresh
  20/17 runs. No rollback,UPDATE interruption,other release-failure matrix,
  UI,phase workload/demo,dependency install,commit or push.
- **Open issues:**M3S IN_PROGRESS;only this startup-health503 failure accepted.
  Explicit rollback/remaining phase gates and P1-09 await their own work/user.
  Historical transport/DB causes remain unknown;successful tests do not cure
  them. All first failures,isolated DBs and existing resources retained.

## DL-20261202-005 — owner previous-stable rollback and failed-update refusal

- **Time:** First retained execution2026-12-02T21:58:48+08:00;closure record
  2026-12-02T22:21:27+08:00(UTC clock converted to Asia/Shanghai).
- **Objective:** Deliver owner rollback within existing previous-stable rules.
  Read AGENTS,STATUS/PLAN,ADR-014,Phase03S and healthy/failed evidence. Main
  waited for read-only target review:failed first v2(v1,null)must409,not treat
  last as previous;successful healthy v2(v2,v1)selects saved v1. The user
  explicitly authorized this allowed-path/refused-path branch.
- **Changes:** Additive010 extends operation kind and previous-pointer guard,
  preserving001–009. Owner rollback freezes target/source and saved image/config,
  closes route and reuses clean/wait/start phases. New runtime/token/CID,normal
  Job admission,two-probe promotion(v1,v2),distinct rollback result events;ADR-015
  scope unchanged. Added refusal/positive entries,projection unit and docs.
- **Checks executed:**22 Service units pass.215848-78401e41 retains sandbox
  Docker denial;approved main smoke215948-870fc18f/220047-5d3ddb08 passes20.
  Froze122 files for independent tester:rollback220535-c2dd8b00/220634-4074595f
  20/0/0;healthy220851-7004384d9/0/0;Service220938-e631e113/221254-93f836d3
  20/0/0;restart221313-2bbda1c5/221641-5088549917/0/0. Four actual root exits0,
  total66/0/0,source drift empty,122 freeze unchanged,221 child commands/442
  outputs retained. Refusal executes full original failed-update10 methods;
  no separate duplicate failure-entry execution is claimed.
- **Observed results:**Failed-held409 leaves counts2/2/1 and(v1,null)unchanged,
  then original late-health/STOP releases. True restore starts successful healthy
  v2,uses saved v1 row/image/full config with2 revisions/3 runtimes,preserves old
  DEPLOY/UPDATE projections. Release40→Job→reserve41→first good46 still503→
  success48/second good49→owner200 v1/service-a. Stable(v1,v2);completed-key
  replay stays v1 despite new previous v2. Three real old-v2-authority reports409;
  final normal STOP release60 ends0. Ten committed allocation points and five
  same-Engine intervals show Service peak1,node2CPU/256MiB,no overlap.
  [Acceptance](M3S_ROLLBACK_ACCEPTANCE.md),[independent report](M3S_ROLLBACK_STAGE_TESTER.md).
- **Not executed:**Induced rollback failure,interrupted version recovery,other
  starts,multiple restore cycles,legacy DB upgrade,UI,phase load/demo and full
  unrelated M1/M2 suites. Original/restart negative cases retain their deliberate
  quarantines;normal rollback/healthy/queue end0. No historical failed-STOP
  evidence edited,dependency install,prune,commit,push,release or next feature.
- **Open issues:**M3S IN_PROGRESS,P1-09 awaits user. Only healthy-success-v2
  previous-v1 restore plus null-previous refusal accepted;no failed-v2→last-stable
  policy introduced. Prior HTTP/DB causes unknown. Progress docs updated only
  after independent freeze release,with all executed code unchanged.

## DL-20261203-001 — actual accepted ROLLBACK startup-health failure

- **Time:** First retained execution2026-12-03T01:00:05+08:00;closure record
  2026-12-03T01:08:30+08:00(UTC clock converted to Asia/Shanghai).
- **Objective:** Find or produce independent evidence of one accepted ROLLBACK
  entering FAILED. Read instructions/status/plan/ADR/contract/phase/current66.
  Pre-run recursive search81 API results and run JSON/JSONL/logs found none;
  previous409 created no operation. No stale refusal was counted as failure.
- **Changes:**No production/API/agent/Worker/image/task/migration/scheduling
  change. Extracted original positive rollback preparation to before_probe_1;
  new failure entry reuses healthy v2→accepted previous-v1 ROLLBACK,then faults
  only the new restored-v1 health endpoint. Existing deadlines/leases unchanged.
- **Checks executed:**22 Service units pass. First010005-33c589d9 preserves
  sandbox Docker denial;approved main010140-2e1623da11/0/0,root exit0. Froze125
  files for stage_tester:independent010358-471c33a3 failure11/0/0 and direct
  positive010522-4362e6af10/0/0,both top-level exit0.125 freeze unchanged,
  both source drifts empty,66 zero-exit subprocesses/132 outputs retained.
- **Observed results:**Accepted ROLLBACK8a357a8e-9d8d-441d-a269-58ca37e181b3
  reaches FAILED/ROLLBACK_FAILED(gen3/epoch0)after16 actual503 agent/report/DB
  observations to natural deadline. DB deadline17:04:47.799898Z,completion
  17:04:48.843871Z;launch timestamp is recorded just after the unchanged+30s
  deadline SQL. Complete stable/config chain remains(v2,v1),old successful
  histories unchanged. Failed restored CID keeps1CPU/256MiB and owner503.
  Late accepted HTTP_OK63/64 make current health HEALTHY but leave FAILED/
  stable/access unchanged. Both original-key replays keep counts3/3/1. Explicit
  STOP53e9fa7e-ab31-4a1e-895a-d26ef724e965 verifies exit72,drain74,uniquely
  releases75;normal final occupancy0. [Evidence](M3S_ROLLBACK_FAILURE_ACCEPTANCE.md),
  [independent report](M3S_ROLLBACK_FAILURE_STAGE_TESTER.md).
- **Not executed:**Baseline66 was not rerun:production hashes and unaffected
  invoked paths remain applicable;changed positive helper actually re-executed10.
  Do not claim the archived whole-script footprints match or old runs executed
  new logging/tests. No cleanup-failure injection,uncertain-command recovery,
  interrupted operations,other starts,UI/load/demo,unrelated M1/M2,dependency
  install,prune,commit,push,release or new feature.
- **Open issues:**M3S IN_PROGRESS,P1-09 awaits user. Only accepted ROLLBACK
  startup503 failure closes. All prior failures/DBs/evidence preserved;earlier
  HTTP/DB causes remain unknown,not cured by passing tests. Progress documents
  updated after independent freeze release;executed code/contract unchanged.

Append actual work using `DL-YYYYMMDD-NNN`, real timestamps with UTC offset, and the fields Objective, Changes, Checks executed, Observed results, Not executed and Open issues. Preserve failures; append later corrections. Use repository-relative paths and no secrets.

## DL-20261030-001

- **Time:** 2026-10-30T22:43:00+08:00 to 2026-10-30T22:49:33+08:00; machine-reported local time, Asia/Shanghai (UTC+08:00).
- **Objective:** Initialize the dedicated project with the overall plan, Phase 01, AI evaluation specifications and continuous evidence records within the documentation-only boundary.
- **Changes:** Created the 15 required documents/configuration files and seven `.gitkeep` directory markers. PLAN retains M0–M7 and budgets 140–180 base hours plus 6–10 evaluation hours. Phase 01 defines P1-01–P1-08. Added ADR-001–ADR-005, three complete benchmark specifications/prompts, empty result tables and local run/freeze rules. Initialized local Git after a sandbox-denied first attempt and an approved retry; no staging, commit, remote or push.
- **Checks executed:** Directory/ancestor-instruction and repository checks; targeted OS/architecture/disk/Git/Python/Docker/Compose commands listed in ENVIRONMENT. Ran `git diff --check`, `git diff --cached --check`, `git ls-files`, `git status --short --untracked-files=all`, and representative `git check-ignore -v --no-index` checks. A separate Python static validator checked all 22 new text files for whitespace/newlines, all 15 required paths, seven empty-directory markers, 63 relative links/anchors, ordered M0–M7/P1/ADR IDs, required ADR fields/status vocabulary, three standalone prompts and Not run result templates. Nine representative public/example paths were checked as nonignored. No reliance on Git diff for untracked-file text hygiene.
- **Observed results:** Static validation passed. Repository has no tracked files or commits; all intended deliverables are untracked. Ignore checks matched local configuration, keys, dependencies, Terraform state/variables, database volumes and raw evaluation evidence while preserving public definitions/examples. Environment observations are authoritative in ENVIRONMENT; Docker runtime acceptance cannot proceed in the inspected environment. Current project facts remain in STATUS.
- **Not executed:** No benchmark seeds, fixtures, references or evaluators were implemented or frozen; no B1–B3 candidate sessions or scores. No statistics CLI/image, business API, Worker, frontend, PostgreSQL runtime test, cloud resource, dependency installation, model API call, release, commit or push. Static validation is not container/platform reliability validation.
- **Open issues:** Confirm candidate availability and suitable Docker/PostgreSQL prerequisites before evaluation. Optional memory inspection was permission-blocked and remains Unknown. An initial instruction-file discovery mistakenly included sibling directory filenames; no unrelated project contents were read. Subsequent checks were scoped to this project and explicit ancestor instruction paths; no unrelated names or paths are retained here.

## DL-20261030-002

- **Time:** 2026-10-30T22:56:55+08:00 (UTC+08:00).
- **Objective:** Connect the local project to the user's personal GitHub account and prepare its authorized first safe synchronization.
- **Changes:** Created the empty private `Esports-Medusa/researchdock` repository without server-generated files; configured HTTPS origin. Configured only this repository's Git identity using the user's explicitly supplied name/email, without changing global settings. Updated STATUS for the new remote, with synchronization still pending.
- **Checks executed:** Read AGENTS, STATUS, PLAN and ADRs; checked cwd/root, main branch, remotes, tracked/untracked/ignored files and reachable history. Confirmed the connected GitHub account and authenticated CLI both identify Esports-Medusa; API reports a personal User account. The initial sandboxed CLI check could not access usable credentials; the approved outside-sandbox retry authenticated successfully. Checked target repository nonexistence before creation, private metadata afterward, and empty remote branch list. Inspected all 22 candidate text files and scanned for private keys, GitHub/API/cloud token patterns, credential URLs, secret assignments and personal absolute paths, reporting locations only.
- **Observed results:** Existing repository had zero commits, no tracked files and no remotes. Candidate content is documentation/scaffolding with no flagged credential patterns. The new repository is private and empty. Existing Git configuration lacked explicit name/email; the user supplied both before configuration. No leaked material was identified by this review; pattern scanning is not a proof against all possible secrets.
- **Not executed:** At this entry, no commit or push has occurred and no synchronization success is claimed. No Pages, cloud deployment, paid resources, CI secrets or global Git changes.
- **Open issues:** Complete explicit staging, staged-content and static validation, first commit/push and remote-head verification. Preserve all existing files; no history rewriting or force push is authorized.

## DL-20261030-003

- **Time:** 2026-10-30T22:59:34+08:00 (UTC+08:00).
- **Objective:** Record the observed first successful synchronization after remote verification.
- **Changes:** Explicitly staged the 22 reviewed paths; created `chore: initialize ResearchDock project` as commit `35688ac6a36ceb73cb909db5da2bfbaae5c6789d` under the user-specified identity, then pushed main with upstream origin/main. Updated current status only after successful verification. This evidence entry and STATUS will be committed separately so the initialization commit remains unchanged.
- **Checks executed:** Reviewed staged diff/stat and exact index blobs; checked index matches working files, all local Markdown links/anchors, milestone/task IDs, whitespace, secret patterns and representative ignored/retained paths. `git diff --cached --check` passed. After push, queried GitHub repository metadata and main ref, compared against local HEAD, checked origin URL, upstream, author/message and clean working tree before these documentation updates.
- **Observed results:** All 22 staged files passed static review, including 63 local links/anchors. GitHub reports `https://github.com/Esports-Medusa/researchdock`, private visibility and default branch main. Remote main and local HEAD both equaled `35688ac6a36ceb73cb909db5da2bfbaae5c6789d` at verification. Upstream is origin/main. No assistant author/co-author was added. Initial synchronization was successful and verified; these later evidence edits are not yet claimed as pushed by this entry.
- **Not executed:** No force push, history rewriting, remote deletion, hook bypass, global Git identity change, Pages enablement, cloud deployment, paid resource or CI secret configuration. No business implementation or model evaluation.
- **Open issues:** Commit and push only these two evidence documents, then verify the final remote/local SHA and clean worktree. No unresolved secret findings were identified; future files and history still require review.

## DL-20261030-004

- **Time:** 2026-10-30T23:02:43+08:00 (UTC+08:00).
- **Objective:** Safely publish the existing ResearchDock repository under explicit user authorization while preserving files, history and settings.
- **Changes:** Changed the existing repository from Private to Public after review and privacy clearance. Added ADR-006 and updated current visibility in STATUS. Earlier private-creation and sync entries remain as historical evidence. No remote, branch or identity replacement.
- **Checks executed:** Re-read collaboration/status/decision records; checked cwd/root, branch, clean worktree, remotes, all branches/tags and both commits. Queried all GitHub refs; only main existed and matched local HEAD. Reviewed current content and scanned all 33 local Git objects, including all 20 blobs and commit metadata, plus 22 working-tree files. Checked historical paths for sensitive configuration/runtime artifacts and content for private keys, GitHub/API/cloud tokens, credential URLs, secret assignments, personal paths and emails. Reported only finding locations, never the email value. Queried repository metadata before and after the visibility-only API update.
- **Observed results:** No secret, credential, raw AI session, private dataset, sensitive artifact path or non-text artifact was identified. Both existing commits contained personal author/committer email metadata. Publication was paused; the user explicitly accepted that exposure and requested proceeding with history preserved. GitHub then reported public visibility for the same repository ID. Checked default branch, Pages/issues/projects/wiki/discussions, archive/disabled flags and available merge/fork settings did not change; Pages remains disabled. Review covers observed content and patterns, not a universal secret-detection guarantee.
- **Not executed:** No history rewrite, forced update, deletion, new repository, global Git change, Pages, cloud deployment, paid resource or CI secret setup. At this entry the documentation updates have not yet been committed/pushed; initial synchronization was already completed in DL-20261030-003.
- **Open issues:** Validate these three documentation diffs, explicitly stage/commit/push them, then verify final remote/local SHA and actual public visibility. No unresolved disclosure finding remains after the user's explicit email acceptance.

## DL-20261031-001

- **Time:** 2026-10-31T00:55:15+08:00; Asia/Shanghai (UTC+08:00).
- **Objective:** Re-scope ResearchDock planning to the user's accepted small-team internal PaaS direction with reproducible Jobs and bounded stateless Services, without implementing features.
- **Changes:** Updated README, PLAN, PHASE_01, STATUS and stable reliability rules in AGENTS; appended Accepted ADR-007 and dated partial-supersession notes to ADR-002/003/005 without erasing their original decisions. Kept M0–M7, inserted M3S before M4, and appended P1-09 with an explicit earlier execution order. PLAN now owns shared concepts, distinct lifecycles, Service desired/observed/operation state and health/update/rollback failure/cleanup guards. Deferred charts/UI polish/real-time logs while preserving permission, state, resource and recovery gates. Recorded the independent large-operations project boundary only. Added an applicability note after the unchanged evaluation protocol, without changing task prompts/results/freeze standards.
- **Checks executed:** Read current instructions, README, plan/phase/status/ADRs/log and AI evaluation records/specifications; inventoried Markdown and searched for architecture/learning and large-scale operations commitments. Checked repository root/main, status and commit history; worktree initially clean. Ran `git diff --check` and custom static checks of 13 Markdown files, 82 local links/anchors, M0–M7 plus M3S, P1-01–09, ADR-001–007 and ADR-007 fields/status; recomputed milestone totals, deferred/additional hours, separate evaluation allowance and Phase 01 arithmetic. Compared task prompts, result template, benchmark freeze guidance, environment record and seven implementation markers byte-for-byte to HEAD. Verified the original log remains an unchanged prefix, index empty and HEAD unchanged. Two initial validator assertions were too broad/literal (counting both milestone and estimate tables; expecting a different capacity phrase); corrected the checker, not the requirements, and reran successfully.
- **Observed results:** Static checks passed. Existing repository contains documentation/scaffolding only, three prior commits and no runtime/model-evaluation evidence. No existing multi-cluster/network-simulation/massive-Agent goal was found to remove, so no fictitious savings were credited. Revised base is 178–234 hours (old 140–180 minus 8–11 deferred plus 46–65 added), separate AI evaluation 6–10, combined 184–244; Phase 01 is 32–43. Service is Planned / Not implemented; the conceptual design does not complete P1-09 learning or M1. Existing Git history and evaluation evidence remain intact.
- **Not executed:** No business implementation, dependency installation, environment recheck, cloud purchase/deployment, independent-project creation, model preparation/run/rerun, staging, commit, push or remote-settings change. Historical GitHub visibility and environment observations were retained with their original evidence dates, not revalidated as current measurements.
- **Open issues:** Next minimal task is the P1-09 lifecycle/permission/failure walkthrough, then P1-02 actual candidate confirmation and P1-03 self-checked/frozen benchmark preparation. Runtime prerequisites remain unverified beyond the dated environment inspection. M3S must later define concrete health/freshness thresholds and execute its own release/rollback/cleanup gates; B1–B3 cannot substitute for those gates.

## DL-20261031-002

- **Time:** 2026-10-31T01:00:51+08:00; Asia/Shanghai (UTC+08:00).
- **Objective:** Start the P1-09 guided Job/Service conceptual review without implementing Services or claiming learner acceptance.
- **Changes:** Added a minimal rule/state/permission/failure comparison and three unanswered scenario prompts to the existing PLAN. Marked design-material preparation separately from pending user understanding in Phase 01 and STATUS. Prioritized container-environment confirmation after discussion and before actual runtime benchmarks/M1. Preserved all eight preexisting modified files; no new plan or raw session record.
- **Checks executed:** Read AGENTS, STATUS, PHASE_01 and relevant PLAN/ADR/log evidence; checked cwd/repository root and working-tree state. Inspected distinct lifecycle rules and dependencies. Static document checks are performed before handing the questions to the user.
- **Observed results:** Documentation baseline is available, but M0 prerequisites remain partial. Conceptual material is prepared. User answers, corrections and understanding acceptance for P1-09-Q1–Q3 are not yet observed; P1-09 remains unchecked. Runtime readiness relies only on dated prior observations until rechecked.
- **Not executed:** No learner pass/grade, scenario answer on the user's behalf, runtime test, dependency installation, business implementation, cloud deployment, benchmark run, staging, commit or push.
- **Open issues:** Await the user's three judgments, then explain/correct and record only agreed conclusions. Next dependency is confirming a usable container environment (CLI versus daemon versus Compose), followed by candidate configuration and self-checked/frozen runtime benchmarks/M1 under existing authorization boundaries.

## DL-20261031-003

- **Time:** 2026-10-31, Asia/Shanghai (UTC+08:00); environment/preparation timestamp observed at 01:57:33+0800. This is preparation work, not a candidate trial.
- **Objective:** Execute the user's explicit environment recheck and advance independent evaluation preparation while P1-09 understanding remains pending.
- **Initial evidence:** Read AGENTS, STATUS, ENVIRONMENT, PLAN, Phase 01, decisions, protocol/tasks/results, benchmark/run rules and prior log. Inspected cwd and repository `.git`, benchmark and run directories. Found no existing seed package, local preparation directory, freeze manifest or candidate results. Attempted Git root/status/tracked-file checks before editing; system launchers and direct Git access failed, including approved outside-sandbox retries. This limitation is retained rather than claiming a clean or fully reviewed Git state. Existing files/history were not reset, staged or committed.
- **Environment checks executed:** Identified Darwin/macOS arm64 and current disk capacity. Memory/core queries denied. Python/Git launchers reported developer-tools failure; direct known Python paths and Git system config remained permission-blocked after retries. Docker absent from PATH/common checked locations; engine and Compose not verifiable. PostgreSQL binary reports 16.14; default readiness returns no response, exit 2. An auxiliary Perl check failed on sandbox-denied runtime-library loading. No scans of unrelated projects/personal directories or environment dumps. See [ENVIRONMENT](ENVIRONMENT.md) for observations, distinctions and manual recovery.
- **Changes:** Added public B1 statistics seed/CSV fixtures/example, B2 neutral wiring/trusted identity dependency/synthetic request and B3 intentionally flawed claim/SQL fixture/hooks. Extracted unchanged per-task contracts/prompts from TASKS. Added a fresh-copy tool that requires a future frozen manifest and refuses existing destinations. Private B2/B3 reference drafts and B1/B2/B3 fixed-check drafts are outside candidate trees under `.local/ai-eval-preparation/`, covered by the existing ignore rule; actual tracked membership could not be verified. Added [preparation inventory](../benchmarks/PREPARATION.md), updated current-status descriptions and recorded the user's narrow preparation authorization in Phase 01. Registered A as user-reported GPT-6.1 Sol / Medium, without claiming the current session's model; B awaits the user's list.
- **Static checks executed / passed:** Shell inventory confirms three public contracts, private references, no candidate directory and no freeze manifest. Checked that private reference SQL remedies do not occur in public seeds, relevant ignore patterns exist, P1-09 understanding remains unchecked, and draft/candidate labels remain explicit. Whitespace scan passed. These are bounded content/layout checks, not syntax/import, database, runtime-isolation or correctness validation.
- **Not run / Blocked:** Python syntax/import tests, project venv/dependency installation and compatibility resolution, B1 reference/container/permissions/resource probes, B2 reference and concurrent submission checks, B3 negative-control race and corrected-reference/error/drain checks. No accessible interpreter or Docker runtime was established; no PostgreSQL test instance was started. B2 injected database-error coverage and full equal-weight assertion mapping still need completion. No benchmark freeze, hashes presented as frozen, candidate model/API call, sub-agent, scores, costs or comparison. No formal API/Worker/Service, cloud resources, system installation, sudo, global configuration, commit or push.
- **Stop point:** Preparation remains Static-only and incomplete; environment issues are not candidate failures. Restore session tool access, verify Git tracking/ignore behavior, then execute and repair reference acceptance with first-failure evidence, complete missing gates and freeze only after success. Confirm candidate configurations and actual tool/database isolation before comparison. P1-09 learner responses and understanding acceptance remain pending; no pass was assigned.

## DL-20261102-001

- **Time:** 2026-11-02T09:12:31+0800, Asia/Shanghai; timestamp sampled during diagnostic-script validation.
- **Objective:** Recheck current executable access and advance the next bounded local task without waiting for candidate B or P1-09 understanding. Preserve existing drafts/results and changes.
- **Read/inspection:** Read AGENTS, STATUS, ENVIRONMENT, Phase 01, PLAN, decisions, recent log and benchmark preparation inventory. Inspected existing statistics seed, synthetic fixtures, project configuration and implementation directories. No project task, container configuration, frozen benchmark or completed local-loop evidence was found. Git status was attempted before edits but launcher failed; tracked membership/diff remain inaccessible. No alternate denied paths were retried and no Git configuration workaround was used.
- **Executed observations:** Git/Python version commands each exit 1 with developer-tools launcher error. Docker PATH lookup exits 1 and four common installation locations are absent. Docker daemon/Compose are Blocked, not described as installed-but-stopped. PostgreSQL binary version succeeds (16.14, exit 0); no connection target is defined by the project, so no readiness query, instance start or initialization was attempted. OS/architecture and disk checks exit 0; see [ENVIRONMENT](ENVIRONMENT.md) for sanitized evidence.
- **Implementation:** Added the read-only [Terminal diagnostic script](../scripts/diagnose_local.sh). It reports necessary versions, sanitized paths, classifications and exit codes, distinguishes unresolved/nonlocal Docker targets from local endpoint failures, does not expose endpoint/configuration secrets, and performs no installs, context changes, database probes or file writes. Full probe execution is delegated to the normal Terminal to distinguish host availability from session access.
- **Validated:** Shell syntax check exit 0, help exit 0, invalid-argument handling exit 2. Reviewed the script's read-only operations and bounded path search. Full diagnostic/daemon branches remain unverified; successful shell parsing is not runtime acceptance. Existing B1 source was reviewed statically for contract and promotion risks, recorded under P1-06; no evaluation code was copied into formal project code or modified.
- **Blocked / Not run:** Local venv/statistics execution, container build/run, invalid-input runtime checks, persistent-output/cleanup/resource/timeout acceptance, reference self-checks and B3 race reproduction. No accessible Python or Docker runtime was established. The local task loop is incomplete, P1-06/P1-07 remain unchecked, and no benchmark freeze or candidate score exists.
- **Boundaries:** No sub-agents, paid model API, candidate comparison, system installation, sudo, global configuration, database modification, temporary container/resource cleanup, cloud creation, formal API/Worker/Service implementation, commit or push. Existing preparation files and historical evidence preserved. P1-09 understanding remains pending.
- **Next:** Obtain the Terminal script output and restore session tool access as indicated; then validate Git tracking/ignore rules, create a project-only venv and continue P1-06/P1-07 under the explicitly authorized provisional workflow. Do not reinstall tools based solely on current session failures. Container execution requires real image/version, ownership, limits and confirmed timeout/termination evidence before P1-08 completion.

## DL-20261106-001

- **Time:** 2026-11-06T14:23:19+0800, Asia/Shanghai; timestamp sampled during shell validation.
- **Objective:** Implement P1-06/P1-07 and provide a single executable acceptance entrypoint when agent execution remains blocked, under the user's explicit instruction. Do not equate hello-world with task acceptance.
- **Evidence/read:** Read AGENTS, STATUS, ENVIRONMENT, Phase 01, relevant PLAN/decisions/log, public B1 source and run/ignore rules; inventoried project files before editing. Git status and Python launch still fail; Docker invocation ends 127 with operation-not-permitted output. No restricted-path retry or workaround. Recorded the supplied Git/Conda/Docker/Desktop/Compose versions, architecture, PATH repair and hello-world digest as **user local Terminal validation**, not agent execution. Git diff/tracked membership remain unverified; no clean-state claim.
- **Implementation:** Created `tasks/statistics/` as a standalone task, adapting the existing public algorithm without changing benchmark/reference files. Retained deterministic CSV/JSON contract and exclusive publication; added `_SUCCESS.json` with summary hashes as the last publication, best-effort rollback and nonzero cleanup-failure handling. Two summaries alone cannot establish success. Added failure-injection/partial-output checks, nonroot Dockerfile, small build context, project-only Python 3.13 venv bootstrap, unified acceptance runner and bounded container probes. No formal Worker/API/Service code was added.
- **Verification design:** Host checks cover normal/invalid data, determinism, existing-output preservation, missing input/output and injected publication/cleanup failures. Container checks use immutable resolved ARM64 base digest, explicit nonroot UID/GID and limits, read-only synthetic input, persistent output checks after labeled-container removal, CPU throttling and bounded OOM probes, and timeout followed by inspect/wait confirmation. Only this run's labeled containers are cleaned; failed evidence/output directories and image cache remain. Each real future run gets unique local command/output/exit-code/timing/hash records and fails overall on any failed/blocked/skipped required gate. No records were manufactured in advance.
- **Executed checks:** Shell syntax exit 0; invalid-argument guard exit 2; whitespace scan no matches. Static review confirmed benchmark source is not changed by the implementation, no private references imported, no world-writable/root workaround, no global context switch or prune. These checks do not validate Python syntax/import or runtime behavior. Official Python image documentation was consulted for the Python 3.13 slim-bookworm resolution tag and ARM64 support; actual pull/digest/runtime compatibility remains unverified.
- **Not run / Blocked:** Project venv, Python tests/CLI execution, Docker pull/build/task runs, persistence/limits/timeout checks, reference self-checks or model comparison. Current agent permissions prevent execution. P1-06/P1-07 are implemented but not accepted; P1-08 remains pending evidence review. P1-09 understanding is still unchecked. No system/Conda-base dependency installation, database operation, cloud creation, commit, push or sub-agent.
- **Handoff:** From the working local Terminal run `sh scripts/verify_local.sh`. Return the printed `runs/<run_id>/results.json` and referenced failure logs, or the bootstrap error if no run record exists. Review actual results, preserve any first failure, repair only demonstrated defects, then decide P1-06/P1-07 acceptance and proceed to P1-08. Do not start formal platform work or claim complete benchmark freeze.

## DL-20261106-002

- **Objective:** Diagnose and narrowly repair the first unexpected failure in user-executed run `local-20261106T142929-25859708`, retaining all original evidence and required gates.
- **Evidence read:** Run results and all 21 referenced stdout/stderr pairs; runner/wrapper/Dockerfile; current instructions/status/environment/phase and relevant PLAN/decisions. Git status still fails via the developer-tools launcher; project Python execution is denied. No repeated direct-path probes or workaround.
- **Version attribution:** Before editing, `openssl dgst -sha256` matched all 11 recorded source/fixture hashes. Host task tests therefore apply to the inspected code. After repair only `scripts/verify_local.py` and `tests/test_statistics.py` among that set differ. Task CLI, wrapper, Dockerfile, probe and fixtures remain unchanged. No Git revision is claimed.
- **Observed result:** Host contract/publication-failure checks passed, including three unit tests and expected exits in commands 2–16. Commands 17–20 establish CLI/context/Engine/Compose connectivity. Command 21, `docker --context desktop-linux pull --platform linux/arm64 python:3.13-slim-bookworm`, exited 1 with empty stdout and token-fetch EOF from `https://auth.docker.io/token`. Image build and metadata assertions were not reached. Root location is the image-pull registry-token path; proxy/network/remote-service cause cannot be distinguished from this log. No credential failure or Dockerfile defect inferred. Cleanup passed with an empty owned set, not as a container acceptance test.
- **Repair:** Added at most three pull attempts only for the observed token-EOF signature (2/4-second waits), recording each failure and attempt metadata. No retry of unrelated failures, no silent fallback or skipped gate. Added regression cases for recovery with preserved failure, exhausted retries and immediate failure on other errors. Original failure directory is untouched; unified entrypoint still generates unique new directories. Updated environment/status/phase/runbook with observed versus pending results.
- **Validation/limits:** Shell/static checks and source-hash inspection only in this session. Added Python tests and network recovery are Not run due session access restrictions; this repair improves bounded recovery but does not claim to repair the external connection. Host evidence remains valid for unchanged task code, not proof that the changed runner passed. P1-06/P1-07 overall completion remains unchecked, container gates Not run, P1-09 pending. No model comparison, platform expansion, global settings, commit or push.
- **Next:** Run `sh scripts/verify_local.sh` in the working Terminal and inspect the new result. If token EOF persists, retain all attempts and investigate the Docker Desktop network/proxy path without presuming authentication failure. Require real build/identity, nonroot/mount/persistence, resource and timeout evidence before acceptance.

## DL-20261106-003

- **Objective:** Review the successful user Terminal run, close P1-06/P1-07/P1-08 engineering acceptance and advance one dependency-satisfied local M2 increment without repeating the accepted suite.
- **Evidence reviewed:** Read AGENTS, STATUS, Phase 01/P1-08 definition, relevant PLAN/decision records, runbook and `runs/local-20261106T155334-e8fada40/results.json`; inspected unit, image identity, CPU/OOM and timeout/wait logs. Verified all 11 recorded source/fixture hashes with OpenSSL; all 532 referenced logs exist. Six check groups passed across 266 command records; 17 containers have confirmed termination, none unresolved. Recomputed all completion-manifest hashes in the two host/two container success directories and compared their JSON/CSV byte-for-byte. Observed CPU throttle delta 30, OOM exit 137 with OOMKilled true, and distinct timeout exit 137 with OOMKilled false plus matching wait/inspect. All evidence comes from user Terminal execution; no new Docker run was performed.
- **Audit correction:** The first read-only shell audit used a zsh-special variable name for a file loop, disrupting executable lookup in that subprocess (exit 127). Replaced that local audit variable and reran successfully. This was an audit-command defect, not a product or accepted-run failure; no global environment/configuration was changed.
- **Closure:** Marked P1-06/P1-07 engineering acceptance and P1-08 review complete; added [M1 acceptance summary](M1_ACCEPTANCE.md), updated current status/environment/runbook and retained both the earlier EOF failure and new successful directory unchanged. Recorded exact base/task image identities in ENVIRONMENT. First pull succeeded in the accepted run; do not claim retry fixed the remote cause. No full-suite rerun, release tag or learner/model acceptance.
- **Next dependency and increment:** PLAN M2 depends on M1, now satisfied for engineering under the user's authorization. Model-selection/freeze prerequisites remain pending and are explicitly deferred. Added [Phase 02 P2-01](phases/PHASE_02.md) for M2's artifact-validation boundary: a read-only generic statistics validator and seven focused tests. It requires trusted exit 0, exact regular-file set, complete marker/hashes, JSON schema/finite values/sorted unique groups and CSV agreement. It accepts arbitrary synthetic groups rather than the existing fixed fixture. It does not mutate outputs, authorize downloads or change Job state; termination/ownership/immutable-directory guards remain the caller's responsibility. No API/Worker/database infrastructure or candidate evaluation was added.
- **Validation status:** Existing M1 acceptance files remain byte-identical to the recorded hashes. New P2-01 implementation received static review only; Python execution remains unavailable in this agent session, so its focused tests are Not run. Git status still fails through the system launcher; no clean-tree or tracked-membership claim. No repeated denied-path probing. New files are outside the accepted runner's source/test set and do not retroactively gain runtime evidence.
- **Next:** Execute only the focused P2-01 unittest command documented in Phase 02; do not rerun the complete M1 Docker suite. Then review its result and define the next bounded database-backed M2 increment with explicit isolation prerequisites. P1-09 remains pending; Phase 01 as a whole is not closed while learning/model-evaluation tasks remain. No cloud resources, paid model calls, commit or push.

## DL-20261106-004

- **Objective:** Accept new P2-01 evidence and implement the explicitly requested PostgreSQL → QUEUED submission → owner lookup → API-restart persistence slice, stopping before Worker integration.
- **P2-01 evidence:** User reports two local Terminal executions of the existing focused unittest command, each `Ran 7 tests`, `OK`. Reviewed the seven tests against the existing acceptance cases: valid arbitrary group/no mutation, failed/unknown exit, partial/residual output, tampering, schema, cross-format consistency and symlink rejection. Marked P2-01 accepted within that scope. No current-session execution, raw-log/hash attribution or synthetic run record invented; did not request another identical test run or re-audit M1.
- **Scope/numbering:** Read AGENTS, STATUS, Phase 02, PLAN, decisions, relevant task contracts and code. Phase 02 defines P2-01 only. Added an unnumbered authorized M2 submission slice rather than fabricating a next task ID. Git inspection still fails through the known launcher; preserve existing changes without clean/index claims. Known Python/Docker restrictions were not repeatedly probed.
- **Implementation:** Added the local FastAPI create-app entrypoint, server-held random development-token identity adapter, strict existing request validation, transactional PostgreSQL conflict handling, owner-filtered GET and sanitized database failure responses. Added checksum-checked transactional SQL migration with uniqueness, principal FK, request/key/resource checks and QUEUED-only state. No request starts execution. Added development launch helper and runbook; private reference/evaluation files are untouched.
- **Isolated verification:** New entrypoint creates only project-owned Docker network/container/volume, loopback DB port and private credentials, installs into a separate project venv and records dependency/image identities. Applies migrations twice, checks drift rejection/DB constraints/runtime privileges, runs actual HTTP contract/concurrency tests, terminates/restarts the API and checks the original record/replay/foreign denial. It records command exit/output logs, SQLSTATE and HTTP outcomes, startup/exit observations and explicit Not run gates on early failure. Only owned processes are stopped; data/resources are retained, never globally pruned or used from Postgres.app.
- **Decisions:** ADR-008 records development identity, separate runtime role, local resource retention and the Worker stop boundary. Version ranges are constraints, not an executed lockfile; official FastAPI/psycopg/PostgreSQL documentation was checked and compatibility still requires execution, including the Conda-derived venv.
- **Validation:** Shell entrypoint syntax/argument checks and static source review only. No dependency installation, PostgreSQL start/migration, API startup, HTTP test or restart test executed in this session. New runtime gates remain Not run; existing P2-01/M1 acceptance is not applied to the new code. No claim that SQL parses or packages/images work until the actual run.
- **Next/stop:** User runs `sh scripts/verify_api.sh` once in the working Terminal and returns its new result plus referenced failure logs (or bootstrap error). Review/fix only this submission/query slice, then stop. Worker integration next round; no Service/cloud/model comparison/sub-agent/commit/push. P1-09 understanding remains pending.

## DL-20261107-001

- **Objective:** Close the supplied submission/query acceptance and implement the explicitly authorized first independent Worker statistics loop. Read instructions, status/plan/phase/decisions and relevant code; preserve existing work. Git status still fails through the developer-tools launcher, so no clean-tree/index claim. Did not repeat denied Python/Docker diagnostics.
- **Accepted user evidence:** Reviewed `runs/researchdock-api-20261106T230914-62da0b7d/results.json`: nine PASSED gates; all nine source SHA-256 values matched before edits. Verified all 30 referenced command-output files exist, all 15 command exits are zero, inspected relevant dependency/image/stop outputs and both API process logs, reviewed 11 DB rejection checks and 63 HTTP checks. Added [sanitized acceptance](M2_SUBMISSION_ACCEPTANCE.md). API restart persistence is not DB restart recovery; old evidence remains unchanged.
- **Implementation:** Added migration 002 without modifying 001; node budgets, unique attempts, ownership tokens, leases, terminal-state guards and event records. Separate authenticated control endpoints implement FIFO/capacity/user admission, heartbeat, stale-report rejection and UNKNOWN quarantine; no container work holds a transaction. The submission role stays read/insert only. Owner lookup now exposes terminal evidence. Added an independent one-claim Worker with fixed allowlisted image/data/command, isolated nonroot resource-limited containers, lease heartbeats, confirmed timeout termination and existing artifact validation. The API independently observes stopped container/image/mounts and validates success output before final guarded publication. No automatic retries or unresolved-state reuse.
- **Verification implementation:** New `sh scripts/verify_worker.sh` reuses project venv and isolated PostgreSQL setup, builds from the accepted M1 base digest and records current image identity. Tests use real independent Worker/API processes and Docker, plus isolated fixed fault images for nonzero/corrupt/deadline outcomes. Includes live-lease false-success rejection, synchronized two-process competition, strict FIFO/user/capacity blocking, foreign/expired/duplicate reports, immutable terminal DB state, cloud non-dispatch and retained output validation after owned cleanup. Logs commands/exit codes, sanitized output, HTTP checks, source hashes and drift; failures leave later checks Not run. No frozen/evaluation files changed.
- **Static checks and corrections:** Shell syntax exited 0; unsupported-argument handling exited 2 before environment execution. Manual review corrected PL/pgSQL block termination, isolated per-process log/config names, guarded lease freshness at the actual write, included rejected report audit, and expanded malformed artifact handling. Added explicit periodic-heartbeat evidence to the bounded six-second deadline test, dataset-hash agreement, container command/resource checks and sanitized control error-stage logging. These are static findings, not observed runtime test results. New SQL/Python/Docker gates remain Not run due agent-session restrictions; no fake execution directory or score created.
- **Scope and next:** Updated STATUS, Phase 02, ENVIRONMENT and ADR-009; M2 remains incomplete. User runs only the new unified Worker entrypoint and returns its results path. The old suite is not requested again. Cancellation, retry/manual UNKNOWN reconciliation, recovery and remaining M2 work follow after this loop's evidence review. P1-09 learning remains pending; no Service/UI/cloud/model comparison, sub-agent, commit or push.

## DL-20261110-001

- **Scope/evidence:** Read AGENTS, STATUS, Phase 02, relevant PLAN/ADRs and user run `researchdock-api-20261108T101805-434e7c3e`. Compared all 28 recorded SHA-256 values before edits: all matched, and the run reports no source drift. Preserved the original directory and existing changes. Known Git/Python/Docker session-access restrictions were not repeatedly probed; no new clean-worktree or runtime-access claim.
- **First failure:** Image-preparation command 12 exited 1. Its stderr says `invalid tag "researchdock-api-20261108T101805-434e7c3e-statistics": repository name must be lowercase`. The verifier used the ISO timestamp's uppercase T in a repository name (there is no colon separating a Docker tag). Rejection happened before base-image/build execution. This is a verifier naming bug, not inferred registry/network/daemon/API failure. Existing evidence contains the command failure/AssertionError reason, but no stored Python traceback and no API/Worker process logs because startup was never reached.
- **Partial results:** Dependencies, isolated real PostgreSQL and attempt migration/separated roles PASSED; cleanup commands 13–17 all exited 0 and the database stopped state is false. The five Worker runtime gates are NOT_RUN. Cleanup success does not certify execution. M2 is not complete and P1-09 remains pending.
- **Minimal repair:** One lowercase image-name helper used by statistics and all three fault-image build paths. Run IDs, immutable image inspection, base digest, assertions, SQL/permissions, leases and container exit confirmation are unchanged. Added verifier-local failure summaries, preserved first cause, command/exit/stderr references, sanitized tracebacks without locals and process-log pointers; NOT_RUN entries now explain prerequisite failure. No API/Worker production implementation changed, so submission/query/permission/idempotency regression suites are not rerun.
- **Focused verification:** Added three standard-library tests covering the actual normal/fault build arguments, command-vs-cleanup cause retention/redaction, and Python/API-startup diagnostics without blaming an earlier command. Included them in the unified Worker entrypoint. Shell syntax check exited 0; new Python tests and repaired Docker execution remain Not run due known session restrictions. Static review is not a passing runtime result; no new run record was invented.
- **Next:** User runs the repaired `sh scripts/verify_worker.sh` once; new independent directory, original failure preserved. Review the new evidence before declaring the repair or Worker loop accepted. No new features, permissions expansion, commit or push.

## DL-20261110-002

- **Evidence closure:** Read AGENTS, STATUS, Phase 02, PLAN M2/M3 gates, ADRs and code. Reviewed user Terminal run `researchdock-api-20261110T202610-601fb998`: eleven PASSED gates, 29 matching pre-edit source hashes, no in-run drift, 65 zero-exit commands and all 130 output files present. Reviewed regression/API/Worker logs and structured timeout, fencing, immutability and persistence evidence. Added [local acceptance](M2_WORKER_ACCEPTANCE.md); retained the earlier failed run unchanged. No cross-node, DB restart or whole-M2 claim. Known session execution/Git limitations were not repeatedly diagnosed; no clean-tree claim.
- **Increment:** Added owner-only log/result routes using the existing principal and SELECT-only database dependency. Paths derive from configured root plus DB current attempt; filenames are fixed, query overrides rejected, all directory components opened no-follow, hardlinks/nonregular/oversized reads rejected. Artifact downloads validate a bounded byte snapshot with the existing algorithm and compare committed hashes; response sends that same snapshot. Exposed the validator's existing byte-level logic without changing schema/checksum rules.
- **Task logs:** Worker captures actual container stdout/stderr separately from output manifests, atomically publishes bounded/redacted records, and exposes complete/truncated/incomplete states. Internal protocol logs/credentials are not served. Missing logs remain explicit; capture availability does not alter leases, reservations or terminal transitions. No migration or privilege changes.
- **Verification prepared:** New unified `verify_readback.sh` reuses setup/image/cleanup and first-failure evidence helpers, without repeating full accepted suites. Runs affected artifact/storage/verifier regressions, a real successful statistics task and a real invalid-input failure, owner/no-auth/foreign reads, replay/conflict/spoofing regression, traversal/query rejection, missing/corrupt/self-consistent forged artifacts, links and bounded/partial logs. Compares response bytes/text with disk and checks persistence after owned container cleanup. Evidence is a new independent run; source hashes cover additions.
- **Actual validation:** Shell syntax passed. New Python/unit/HTTP/PostgreSQL/Docker execution remains Not run under known session restrictions. Manual static review corrected HTTP header casing and checked read bounds, snapshot reuse, owner predicates and restoration of fault-injected files. No synthetic run records, scores or acceptance flags were created.
- **Stop/remaining:** User runs only `sh scripts/verify_readback.sh`, returns its result path, then evidence is reviewed before M2 closure. Phase 02 separates pending M2 download/readback acceptance from later M3 cancellation, reconciliation/retry policy, node recovery/admin/load gates. No frontend, Service, cloud, model comparison, sub-agent, commit or push. P1-09 remains pending.

## DL-20261110-003

- **M2 closure:** Read AGENTS, status/PLAN/Phase 02/ADRs and prior submission/Worker acceptance. Reviewed readback run `researchdock-api-20261110T204625-b34ef7ce`: eleven PASSED gates; all 34 hashes matched before edits and in-run drift is empty. All 29 command exits zero, 58 referenced output files present, affected unit outputs and API process log reviewed. Structured evidence includes 35 reads, real successful/failed tasks and persisted output/log checks. Consolidated original PLAN M2 gates into [one acceptance record](M2_ACCEPTANCE.md), linking existing slice reviews/raw evidence rather than copying logs. M2 engineering accepted for the local snapshot; development tokens/shared storage and single-node limits retained. Earlier failures/runs remain unchanged.
- **Next dependency:** PLAN M3 follows M2. No existing Phase 03 or numbered task list existed; documented one unnumbered authorized cancellation increment instead of fabricating IDs or architecture. Existing ordinary-owner access/concurrency/resource checks supply its prerequisites. Admin/reconciliation/load/UI work is not added as an invented prerequisite or silently completed.
- **Implementation:** Added migration 003 without editing 001/002; owner-scoped cancellation using the same node lock as claim/publication. Queued jobs cancel without attempts; running jobs retain RUNNING reservations while CANCEL_REQUESTED. Heartbeats convey intent; Worker stops/observes the owned container; API independently checks exit and fences the final write. Transaction ordering resolves completion races. Repeats are stable, foreign/Worker-user impersonation rejected, terminal/UNKNOWN jobs not reopened. Expired pending cancellation transitions to UNKNOWN and retains capacity. No additional DB grants or lease relaxation.
- **Verification prepared:** `verify_cancel.sh` reuses project isolation and first-failure/source/log/cleanup helpers. Real queued-vs-claim race; independent running Worker with bounded pause of only its owned process; live-container false-ack rejection; both deterministic completion orders and concurrent race; duplicate/stale/foreign cancellation; pending request lease expiry while real container remains running with retained capacity. Affected success/download/identity/replay, failure and heartbeat/timeout regressions are included. Fixed fault images are reused by ID to avoid duplicate setup. Workload is bounded and records no invented scale/latency claims.
- **Actual validation:** Shell syntax exited 0; unsupported arguments exited 2 before runtime setup. One required Git-status inspection still failed through xcode-select; Python/Docker restrictions were not probed again. New Python/SQL/HTTP/Docker gates remain Not run. Static review checked migration constraint replacement, same-lock ordering, final lease checks, cancellation stripping success artifact metadata, UNKNOWN capacity retention and owned-process resume in test cleanup. The new verifier also checks DB terminal immutability after migration 003. No runtime evidence directory was fabricated; no clean Git-state claim.
- **Stop:** User runs `sh scripts/verify_cancel.sh` and returns its new results path. Stop after cancellation evidence review before manual UNKNOWN reconciliation/retry or other M3 capabilities. M2 acceptance is historical-snapshot engineering evidence, not certification of unrun M3 edits. P1-09 learning remains pending. No model comparison, sub-agent, Service/frontend/cloud, commit or push.

## DL-20261111-001 — cancellation evidence closure and review baseline

- Reviewed user Terminal cancellation run `researchdock-api-20261110T211250-77591f7d`:
  eleven gates passed, all 37 source hashes matched via OpenSSL, 54 command exits
  were zero, independent Worker cancellation and image identity logs agree.
- Updated cancellation acceptance and progress; retained all earlier evidence.
  Runtime execution belongs to user Terminal, not this agent session.
- User explicitly authorized one independent read-only reviewer. Freeze reviewed
  code at the recorded source map during review; inspect working files including
  additions, not just HEAD. No dependency installation or full suite rerun.
- M3 remains incomplete; P1-09 remains pending. No commit or push.

## DL-20261111-002 — independent review and bounded repairs

- Actual independent read-only reviewer `/root/reviewer` completed M2/current M3
  review against all 37 matching baseline hashes. Main froze implementation
  throughout review. Findings and exact baseline locations: [review](M2_M3_REVIEW.md).
- Confirmed P2 late-exit timeout bypass and P3 cleanup timestamp overwrite.
  After review completed, repaired only these issues, per user's final instruction.
  Preserved old evidence; historical Worker end times must not imply duration.
- Added timestamp/cleanup regressions and real Docker late-valid-output scenarios
  to the existing cancellation entrypoint (13 gates). No permissions, lease or
  exit-confirmation checks were removed. Late natural exit 0 is TIMED_OUT when
  Docker timestamps reach the limit; cancellation's committed precedence remains.
- Executed `sh -n scripts/verify_cancel.sh`: exit 0. New Python/PostgreSQL/Docker
  checks Not run due known agent session access restrictions; no repeated probe.
  User should run the unified entrypoint once for a fresh evidence directory.
- A deterministic publication-window concurrency test remains a review coverage
  suggestion, not a confirmed bug. No new capability, commit, push or cloud action.
  M3 and P1-09 understanding remain incomplete.

## DL-20261124-001 — deadline clock-domain regression repair

- Read collaboration rules, status, PLAN/Phase 03, decisions, review and retained
  failure evidence. Git main tracks origin/main; existing modifications/additions
  were preserved. No sub-agent, staging, commit or push.
- Traced original failure `researchdock-api-20261111T032153-30628866` through
  referenced Worker/API logs and Docker observations. Host diagnostic time was
  about 48 seconds ahead of Engine start time; Worker killed a 30-second job
  after about 0.172 seconds and API correctly rejected unsupported timeout.
- Added deterministic fixed-clock regression before production edits. Executed
  five deadline tests: one expected failure (`True is not false`) at the running
  clock-offset assertion. After the minimal runtime repair all five passed;
  expanded Engine-boundary/missing/backwards tests then passed all seven.
- Runtime inspection now samples Engine SystemTime before inspect. Running and
  stopped checks use Engine start time, never CLI-return time or host wall time.
  API report checks, cancellation precedence, leases, reservations and exit
  confirmation are unchanged. Engine wall-clock jumps remain a limitation.
- Ran only the existing focused 13-gate entrypoint. First attempt encountered
  socket permission denial; approved retry encountered unreachable daemon.
  Started Docker Desktop (exit 0). Latest real run
  `researchdock-api-20261124T035445-84631f4f` has eight passed, one BuildKit-blocked,
  four not run. Original failure and both environment attempts remain intact.
- Audited all 38 current source hashes, empty in-run drift, 58 command-output
  files, normal Worker/report/Engine times, unit logs and API shutdown. Normal
  completion/readback and queued race passed; later runtime scenarios remain
  unverified. Updated only evidence-supported documentation; no gate bypass,
  builder reset, cache pruning, unrelated M1/M2 suite or new M3 capability.
- [Repair record](M3_DEADLINE_REPAIR.md) owns time provenance, exact gate table,
  environment-versus-implementation distinction and the Mac Terminal command.
  M3 and P1-09 remain incomplete; next action is focused runtime closure after
  the Docker build-environment blocker is resolved.

## DL-20261126-001 — focused M3 repair acceptance closure

- Read instructions, Git status, current status/PLAN/Phase 03/decisions and the
  preserved November 24 failure. Reconstructed command 16, repository working
  directory, context, Dockerfile, fixed base and image tag from raw evidence and
  verifier code. All 38 prior source hashes still matched before execution.
- Recorded current context/actual builder and ran the exact fault-image build
  once in a separate real record: `m3-build-retry-20261126T031444-cbbbc789`.
  Build exited 0 and same-Engine image inspection passed. Lease error did not
  recur; no reset, temporary builder, global context change, pruning or other
  project-resource cleanup. Original cause remains unverified.
- Executed unchanged `sh scripts/verify_cancel.sh` with approved local Docker
  access: `researchdock-api-20261126T135349-a2615ff6`. All 13 gates passed;
  no failed/blocked or not-run gate. No application/verifier source changes.
- Post-run audit matched all 38 hashes, empty in-run drift, 66 zero-exit commands
  and 132 present output files. Reviewed Worker SUCCEEDED/CANCELLED/FAILED/
  TIMED_OUT logs, API/Engine observations, completion-order assertions, late
  natural exit/delayed response records, rejected stale/live-container reports,
  UNKNOWN retained capacity, heartbeat, owned cleanup and retained artifacts.
  Saved a separate sanitized evidence-audit JSON without rewriting results.
- Updated evidence-supported acceptance/status/environment/phase/review/runbook
  links. [Repair record](M3_DEADLINE_REPAIR.md) owns the detailed gate/log audit.
  Original November 11/24 failures and existing resources remain preserved.
- Closed only this timeout-repair focused acceptance. Whole M3, its remaining
  phase tasks, publication-window coverage suggestion and P1-09 remain pending.
  No sub-agent, unrelated complete M1/M2 suite, new capability, commit or push.

## DL-20261126-002 — bounded manual UNKNOWN reconciliation

- Read instructions, status/phase/PLAN/decisions and current auth, migration,
  lease, reservation, report and runtime code. All 38 timeout-baseline hashes
  matched before edits. No existing application admin role or UNKNOWN exit
  transition was found; recorded the minimal authorized addition in ADR-011.
- Added separate server-configured reconciliation-admin credentials using the
  existing bearer/registered-principal mechanism. Added attempt-bound independent
  exit observation and derived terminal classification, without a caller state,
  stop action or retry. Reused the node lock, existing control DB grants,
  attempt/lease snapshot and attempt_events; migration 004 adds unique structured
  audit plus guarded transitions/append-only history. Old migrations untouched.
- Executed five evidence unit tests, shell syntax and focused real verifier.
  First run `researchdock-api-20261126T151948-101d3e1b` preserved: seven passed,
  one failed, one not run. Verifier expected CheckViolation on DELETE but the
  existing role correctly returned InsufficientPrivilege. Changed only verifier
  checks: UPDATE hits append-only guard; DELETE remains privilege-denied.
- New `researchdock-api-20261126T152759-fa22fa54` passed all nine gates. Observed
  full-capacity UNKNOWN quarantine, denied ordinary/Worker requests, retained
  capacity for live/unreachable/mismatched evidence, final-publication rollback,
  concurrent/repeat one-effect resolution, stale report/heartbeat denial, then
  distinct queued-task claim and successful actual container execution.
- Post-run audit matched all 43 hashes, empty in-run drift, 30 zero-exit commands
  and 60 present outputs. Recorded operator/attempt/container/Engine evidence,
  UNKNOWN→FAILED and exact capacity snapshots in the run and separate audit file.
  Baseline delta: control install hook plus five added implementation/test files;
  Worker/deadline code and migrations 001–003 unchanged.
- Updated [acceptance](M3_RECONCILIATION_ACCEPTANCE.md), contract, phase, status,
  environment and Worker boundary note. Real end-to-end acceptance covers the
  one UNKNOWN→FAILED scenario, not every outcome or physical-node recovery.
  First failure and all previous runs/resources preserved. M3 remains ongoing;
  P1-09 pending. No sub-agent, unrelated full suite, retry/general recovery/UI,
  commit or push.

## DL-20261130-001 — one owner-requested statistics retry

- Read instructions, phase/ADR-011/acceptance, current state/claim/publication/
  reconciliation/reader and task code. Git state and prior work preserved. All
  43 reconciliation-baseline hashes matched before edits. PLAN required manual
  isolated retry but defined no count/failure allowlist; ADR-012 records two
  executions and the narrow statistics output-permission policy.
- Added dedicated task exit/marker, independently captured API failure proof,
  owner retry/history routes and migration 005. Requeue is audited at FIFO tail
  without reservation; ordinary claim creates independent attempt 2. Preserve
  terminal attempt/audit/output history and current-attempt/lease fencing.
  Migrations 001–004 and Worker runtime unchanged.
- First unit invocation exposed a multiline-with SyntaxError; corrected it and
  policy/statistics tests passed. No fabricated run record. First real retry
  run `researchdock-api-20261130T153029-93d732b5` passed nine gates and remains
  intact. Static cleanup consolidated duplicate history routes and added route
  uniqueness, timestamp binding and lease/resource/legacy history; a new source
  snapshot was verified rather than certified by that older pass.
- `sh scripts/verify_retry.sh` produced
  `researchdock-api-20261130T153611-6e43b936`: nine passed, zero failed/not run.
  Actual first exit 75/confirmed stop → fault removed → audited requeue → one
  second claim/success/download. Concurrent triggers/claims, exhausted second
  failure, state/reason exclusions and late reports passed.
- Re-ran shared logic with `sh scripts/verify_reconcile.sh`:
  `researchdock-api-20261130T154310-c00492af`, nine passed, zero failed/not run,
  including retry denial after actual UNKNOWN→FAILED and original capacity,
  rollback, replay, late-report and successor checks. No unrelated full suite.
- Both final runs match all 49 hashes with empty drift; retry has 42 zero-exit
  commands/84 outputs, regression 30/60. Audited original first-log hash,
  independent directories, full expected output and attempt/lease/capacity
  history. Separate audit files preserve original results and earlier runs.
- Updated [acceptance](M3_RETRY_ACCEPTANCE.md), phase/status/ADR/runbooks and
  environment from evidence. Whole M3/P1-09 remain incomplete. No sub-agent,
  automatic retry, general recovery, role expansion, UI, commit or push.

## DL-20261130-002 — M3 exit evidence review, no milestone closure

- Read collaboration rules, current dirty/untracked Git state, PLAN/phase/status,
  ADR-012 and retained retry/reconciliation evidence. Both requested runs have
  nine passing gates; all 49 hashes matched before this review. Production
  API/schema/Worker/task files remain unchanged. ADR-012 scope unchanged.
- Mapped actual M3 exit conditions rather than treating increment completion as
  milestone acceptance. No whole-M3 acceptance command was prescribed. Web still
  contains only .gitkeep; repeatable load, complete role/object and demo/test
  matrices remain missing. P1-09 is separate, not an engineering prerequisite.
- Extended only the existing cancellation verifier's normal-success evidence:
  independent Worker.run_once, one first attempt, zero retries, valid owner
  download and zero CPU/memory reservation. Reused the original focused entrypoint
  for control/migration changes since the historical cancellation snapshot.
- First run `researchdock-api-20261130T163058-96a2b215` preserved: nine passed,
  one failed/blocked, three not run. Completion-first report received
  RemoteDisconnected. Traceback/API logs do not establish an application crash
  or root cause. No BuildKit attribution or automatic terminal-request replay.
- Fresh `sh scripts/verify_cancel.sh` run
  `researchdock-api-20261130T164127-70425ba5`: thirteen passed, zero failed/not run.
  Current normal-first success is recorded separately from ADR-012 second-attempt
  success. Transport cause remains unverified; no speculative production fix.
- Added test-only `verify_worker_loss.py/.sh`, reusing real isolated setup and
  existing reconciliation/selected admission/fencing checks. Executed
  `sh scripts/verify_worker_loss.sh` as `researchdock-api-20261130T170819-8b57319b`:
  eleven passed, zero failed/not run. Killed one owned Worker (expected -9),
  observed natural unchanged-lease expiry with live container and quarantined
  capacity, then audited release/successor, FIFO/user/capacity and foreign/expired
  report checks. No lease UPDATE for the loss cases or global node/Engine stop.
- Both fresh passing records match all 51 source hashes at post-run audit and
  record no end drift. Cancellation: 66 zero-exit commands/132 outputs; loss:
  46/92. Older requested runs differ only in the normal-evidence verifier method,
  not their executed business logic. Added separate m3-exit-review-audit.json
  files without overwriting results, old audits, first failures or retained data.
- [Exit review](M3_EXIT_REVIEW.md) owns the gate table, first-vs-second success,
  bounded test limits and open transport observation. STATUS/phase retain
  IN_PROGRESS. Next evidence task is fixed repeatable small-load/transport
  diagnostics; UI/matrix/demo remain required. No sub-agent, production feature,
  ADR change, commit, push or M3S work.

## DL-20261130-003 — fixed repeatable small-load acceptance

- Reconnected and inspected cwd, applicable rules, preserved dirty/untracked Git
  state, exit review, PLAN/status/phase, decisions and current verifiers/runtime.
  Kept scope to M3 fixed small load; ADR-012, application/schema/Worker/task code
  and existing histories preserved. No sub-agent, commit or push.
- Added frozen JSON protocol, isolated real acceptance entrypoint, test-only
  transaction ledger, ordinary Worker drivers/initial-claim barrier, same-Engine
  interval analysis and credential-safe client/Worker/ASGI tracing. Fixed input
  is 2400000 synthetic rows; twenty normal serial API submissions, two Job
  executions, one CPU/256 MiB/60 s each, node two CPU/512 MiB/user quota2.
- Evidence math/redaction units passed three tests. `sh scripts/verify_load.sh`
  initially ran batch `researchdock-load-batch-20261130T211119-03261669`: three
  rounds with runtime gates passing and full twenty-job success/readback. Static
  command review then found duplicate sentinel creation and incomplete owned
  sentinel cleanup; these results do not accept the full protocol. A progress
  message first misread this as no sentinel and was corrected from raw commands.
  Original results retained, qualified by separate review-gap.json.
- Removed duplicate creation, added host RAM/database-image freeze attribution
  and transaction-end-state curves. An explicit, approved isolated repair script
  checked exact ownership for the three duplicate verifier sentinels, stopped,
  confirmed exit and removed only those containers. Raw commands/exit codes are
  retained in the original batch's sentinel-cleanup.json. No prune, cache/volume
  removal, global Engine/builder change or unrelated workload action.
- Executed `sh scripts/verify_load.sh` again on final snapshot:
  `researchdock-load-batch-20261130T214843-3127cba3`, rounds
  `researchdock-api-20261130T214843-b91a4dc5`,
  `researchdock-api-20261130T215308-0335d4ae`,
  `researchdock-api-20261130T215332-0078ee4b`.
  Each has seven passed, zero failed/blocked, zero not run; twenty submissions,
  twenty distinct jobs, one first attempt each, twenty successes and matching
  owner JSON/CSV downloads. Actual Engine concurrency2, exact reserved peak
  two CPU/512 MiB, two initially held/eighteen queued and extra claim denied;
  final queue/active/reservations zero; single sentinel survives cleanup.
- Separate read-only post-run audit matches sixty source hashes/freeze across
  all final rounds, no in-run/current drift, and no production-file changes
  relative to accepted ADR-012 baseline. Checked 107/106/106 zero-exit commands
  and all 214/212/212 referenced outputs, sixty committed resource transactions
  per round, downloaded/disk hashes, twenty complete Engine intervals and
  163 client/Worker requests per round matched to server traces. No HTTP errors.
  Full per-task queue/execution timings and request latency are retained.
- Historical report RemoteDisconnected did not recur; no cause, cure or actual
  lost-submission recovery execution claimed. Preserve first errors and same-key
  submission-only reconciliation branch for future failures, never execution or
  terminal-report retry. No unrelated M1/M2/full M3 suite was rerun.
- Updated protocol/acceptance, exit review, status and phase from evidence. Shell
  syntax/Git whitespace checks passed. Fixed small-load gate closes only; M3
  remains IN_PROGRESS with existing UI, complete permission and remaining phase
  failure/demo gaps. P1-09 stays separate/pending; no M3S or other feature work.

## DL-20261201-001 — permission matrix and real-API entrypoint, launch blocked

- Read cwd/rules, preserved dirty/untracked Git state, current status/PLAN/phase,
  exit review, API contracts and ADR-011/012. No sub-agent or Git mutation.
- Found no owner list method, admin node read or queue-reason read API. Existing
  admin credentials authorize explicit UNKNOWN reconciliation only; they are
  distinct from ordinary identities and do not grant content/cancel/retry rights.
  Kept missing/undefined capabilities as gaps rather than inventing role policy
  or treating hypothetical missing-route responses as permission denials.
- Added scripts/verify_permissions.py/.sh and the contract/gap matrix. Reuses
  isolated PostgreSQL/roles, accepted immutable images and current Worker,
  directory-permission fault, running cancellation and reconciliation helpers.
  Prepared two identifiable trusted-registry success fixtures, two real failure
  diagnostic markers, bidirectional same-object reads, exact denial content,
  state/attempt/capacity/audit snapshots before/after eligible mutation denials,
  then normal owner success, plus scoped-admin reconciliation/Worker-only gates.
  No production API/schema/Worker/task changes or ADR-012 expansion.
- Requested `sh scripts/verify_permissions.sh` outside the sandbox for actual
  Docker-backed execution. Tool returned CreateProcess rejection, "rejected by
  user", before command/process creation. No new DB/API/Worker or run directory
  was created by this entrypoint; no exit code, new results.json, permission
  runtime pass or application failure is invented. Rejection is not API403,
  a missing-Docker claim or an automatic-review finding. No retry/bypass.
- Executed static Python compilation/import without Run instantiation, shell
  syntax and Git whitespace checks successfully. AST source inspection confirms
  eleven declared business method/routes and missing list/admin-observability
  methods. Static file hashes match production files in the accepted load
  snapshot; this is not current runtime verification.
- Updated matrix, exit review, STATUS and phase to retain OPEN/IN_PROGRESS and
  identify the execution blocker and product gaps. Mac Terminal command is
  `sh scripts/verify_permissions.sh` from the repository root, with existing
  local environment/retained baseline images. A passing implemented subset still
  cannot close missing product cells. Fixed load remains closed; UI/demo remain
  later. No dependencies installed, services started, commit or push this turn.

## DL-20261201-002 — owner-only Job list and full existing-interface matrix

- Read cwd/rules, Git status, current exit/matrix/phase/status/PLAN/decisions,
  routes and verification helpers. Preserved all dirty/untracked work and runs.
  Opened user Terminal permissions run003256-360b9d18: eleven passed, zero
  failed/not run; sixty source hashes matched before edits, empty drift, fifty
  zero-exit commands and209 responses matching status/byte hashes. No old result
  rewritten. This supersedes the earlier rejected-launch statement for its scope.
- Added GET /jobs using unchanged ordinary-user authentication, server-derived
  user_id predicate and existing id/status/request representation. No previous
  list/pagination contract existed: API README records {jobs:[]} for empty,
  stable immutable created_at ASC/id ASC order, all own states/targets, no
  pagination/filter parameters and422 on any query after authentication.
  Reconciliation-only/Worker/no/invalid credentials retain401; no admin grant.
- Extended existing permissions entrypoint, tracking all API-created IDs by
  client identity independently of SQL ownership. Empty A/B, distinct per-owner
  real artifacts/diagnostics, exact populated/final UUID sets, duplicates/fields/
  status/order and rejected owner/filter/pagination probes are checked. Existing
  queue/run/eligible ADR-012 retry/admin-reconcile/Worker controls run unchanged.
  Production baseline attribution allows only the new api/main.py route; no
  schema, trusted image/task, lease/claim/retry/reconciliation implementation edits.
- Python syntax, shell syntax and whitespace checks passed. Executed
  `sh scripts/verify_permissions.sh` with local Docker permission:
  `researchdock-api-20261201T004014-7a93ab09`, twelve passed, zero failed/blocked,
  zero not run for implemented-interface gates. No failed run to repair this
  increment. The former blocked launch was not repeated as an environment claim.
- A/B list expected/actual: empty0/0 each; distinct-fixture2/2 each; final A6/6,
  B3/3 after all scenarios. Exact sets/order/representation match, no foreign IDs.
  Missing/invalid/admin/Worker list credentials401 and five query probes422.
  Existing owner access/download, foreign404, ordinary-to-admin403 and genuine
  owner mutation successes passed. Denied eligible mutations leave state,
  attempts, reservation and audit unchanged. Retry retains first FAILED and
  second SUCCEEDED; admin UNKNOWN resolution releases confirmed-stop capacity.
  Final unresolved jobs/active attempts/CPU/MiB all zero.
- Separate owner-list-evidence-audit.json matches sixty source/eight contract
  hashes, no drift; fifty zero-exit commands/all100 outputs;221 response hashes
  and server traces; six list checkpoints and denial snapshots. Compared with
  pre-list source map, only api/main.py and matrix verifier changed; API README
  records the new contract. Original load evidence is preserved for unchanged
  runtime behavior; no claim it measured this newly added route or new scale.
- Updated acceptance/matrix, exit review, STATUS and phase by actual evidence.
  Owner-list subitem closes; admin node inspection and queue-reason read APIs/
  contracts remain independent gaps. Overall matrix and M3 remain incomplete/
  IN_PROGRESS. No UI/demo, unrelated suite, sub-agent, commit or push.

## DL-20261201-003 — scheduling reads and M3 permission matrix closure

- Read rules/current workspace state, status/PLAN/phase/exit/matrix, existing
  authentication/reconciliation and exact local claim/lease/resource logic.
  Verified all60 source hashes match the accepted12-gate baseline before edits;
  original results/runs and dirty/untracked contents preserved. No sub-agent.
- Before implementation wrote api/SCHEDULING_READ.md and ADR-013: separate
  scheduling_read_tokens,403 outside this capability, existing reconcile-only
  permissions unchanged; two strict metadata projections, DB transaction time,
  heartbeat freshness caveat and current-condition (not historical-rejection)
  semantics. GETs do not expire leases, refresh nodes, reserve or write audit.
- Added GET /admin/nodes and /admin/jobs/{job_id}/queue-reason using constant-time
  independent credentials and PostgreSQL REPEATABLE READ / READ ONLY snapshots.
  Configuration overlaps/malformed maps fail closed; default no grants. No
  request/log/path/artifact/token/owner serialization. Empty-node/missing-job/
  malformed/query and current reason semantics are explicitly contracted.
- Extracted the unchanged RUNNING/UNKNOWN reservation SELECT and equivalent
  combined resource/user gate into api/scheduling.py, reused by claim and reads.
  Existing node lock, expiry, FIFO head, attempt/token/lease and publication code
  unchanged. Capacity explanation precedes quota without altering acceptance.
- Seven focused predicate/credential tests passed; Python syntax/whitespace
  checks passed. Extended original permissions entrypoint with reader scope on
  existing content/control/reconcile cases, strict new route auth/field checks,
  protected DB-state digests and independent resource-vs-quota/FIFO scenarios.
- Executed `sh scripts/verify_permissions.sh` as
  `researchdock-api-20261201T121222-53dd0974`:15 passed,0 failed/blocked,0 not run.
  Original12 gates preserved; three added gates. A whole-node holder and another
  owner's queued job produce NODE_CAPACITY before any failed claim; actual null
  claim agrees; confirmed stop/report releases capacity, diagnosis immediately
  ELIGIBLE before next claim, then NOT_QUEUED after real claim/success. Separate
  same-owner1 CPU/128 MiB hold leaves node headroom but reaches user_limit1;
  USER_LIMIT and younger other-owner FIFO_WAIT agree with actual denied claim,
  then release/ordered claims/success drain the scenario.
- All A/B/Worker/reconcile/no/invalid identities403 on both read routes, reader200;
  read credential403 on an eligible UNKNOWN reconciliation and401 on user/Worker
  content/control. Reconcile credential still succeeds only in its intended
  mutation. Twelve read checkpoints have equal pre/post node/job/attempt/lease/
  audit digests. Final own lists A9/B5 exact IDs with no leakage; matrix unresolved
  jobs/attempts/CPU/MiB zero. No transport-failure retry or speculative fix.
- Because the shared admission helper changed, executed corresponding
  `sh scripts/verify_worker_loss.sh` as
  `researchdock-api-20261201T121357-ae502fd0`:11 passed,0 failed/not run. Actual
  owned Worker SIGKILL(-9), natural unmodified-lease expiry/live-container UNKNOWN
  retention, guarded unique reconciliation/release/successor, current atomic
  FIFO/user/capacity and foreign/expired fencing passed. Its intentional final
  nonexecuting UNKNOWN reservation is retained, not reported as cleared.
- Separate audits preserve original results. Permissions:63 current source/9
  contract hashes, no drift;71 zero-exit commands/all142 outputs;297 expected
  HTTP responses/hashes matched to server traces and twelve immutable reads.
  Regression:63 current source hashes, no drift;46 zero-exit commands/all92
  outputs. No schema/task/Worker/retry changes, unrelated full suite or new load
  benchmark; old load keeps its measured-snapshot scope.
- Updated matrix/exit/status/phase from evidence. Permission item closes only;
  M3 remains IN_PROGRESS with minimal polling UI, stage demo and existing other
  phase limits open. ADR-012 owner/manual/specific failure/max2 unchanged. No
  generic role system, broader control, commit, push or next increment.

## DL-20261201-004 — minimal Vue polling UI and real browser acceptance

- Read cwd/rules, preserved Git state/history, phase/PLAN/status/exit, user API and
  scheduling-read contracts. Confirmed web contained only .gitkeep. No sub-agent.
  Checked first frontend compatibility against primary Vue/Vite/Playwright docs/
  npm metadata and actual Node/npm; installed only project-local dependencies,
  generated real package-lock. No global upgrade or browser install/profile use.
- Added Vue3/Vite ordinary and scoped-read views. Existing backend APIs unchanged:
  normal submit and unmodified server-order GET /jobs, selected detail/log/history,
  owner JSON/CSV; actual cancel202/current-state polling and explicit narrow retry.
  Reader nodes/known-job reason keep independent server observed_at and contract
  wording, no control grant. Loopback proxy avoids API CORS/backend changes.
- Credentials are runtime password input/private closure only, draft cleared;
  no persistent storage/cookies/URL/build credentials. Serial request chain,
  completion-based one-second timer and ten-second timeout; abort+epoch clear/
  discard across logout/identity/selection. Errors retain explicit HTTP/network
  state, request/last-success browser times and labelled old snapshots.
- Added reproducible scripts/verify_ui.sh/.py with isolated inherited setup,
  trusted fixed fixtures and real installed Chrome via Playwright. No trace/HAR/
  video. Explicit fixture steps separate preparation/Worker execution from page
  submit/read/download/auth/cancel/retry/diagnosis. Initial async tests3 passed,
  build/installed dependency versions recorded.
- First run132045-883082e7 retained:2 passed,1 environment-blocked,5 not run.
  PostgreSQL Docker Hub anonymous-token EOF, command exit1 before browser/API/
  Worker startup. Extended only verifier bootstrap with optional immutable local
  DB image selection; UI explicitly inspects accepted cached digest/architecture/
  version. Defaults unchanged, no prune/global Docker change. Four verifier
  evidence-reporting tests passed.
- New135431-fb2789be completed first real browser pass8 gates/10 assertions.
  Original evidence retained. Static review then found non-JSON proxy error
  obscured HTTP status. Deterministic fourth unit failed as expected (3 pass/1
  fail: SyntaxError vs HTTP502), minimal parser repair yielded4/4. Changed browser
  fault to HTML503. Preserve sanitized red/green logs and before/after hashes;
  do not certify final changed source using the earlier browser pass.
- Executed final `sh scripts/verify_ui.sh`:
  researchdock-api-20261201T141351-c8a43f8f,8 passed/0 failed/0 not run;
  ten real Chrome assertions and four frontend tests passed. Actual built Vue
  artifact, installed Chrome158.0.8127.88 headless isolated context, real DB/API/
  independent Docker Workers. No manual refresh: A page submits, observes terminal
  and complete log metadata/empty stdout, downloads both exact expected artifacts.
  Same browser switches A→B with a held real A response returned late: only B's
  list/detail/log remains. HTML503 injection shows error/time and recovers.
- Page running cancel shows server CANCEL_REQUESTED while controlled Worker is
  paused, then confirmed CANCELLED after resume. Real permission-failed fixture
  is corrected before explicit page retry; second execution succeeds/history2.
  Reader sees full2 CPU/1024 MiB +NODE_CAPACITY, then actual NOT_QUEUED/SUCCEEDED/
  zero reservations after confirmed holder release and normal next Worker.
  Browser response log additionally captures transient ELIGIBLE; no separate
  intermediate-screen assertion invented. Node/reason times separately validated.
- Independent audit:76 source/9 contract hashes and3 built hashes match current,
  no drift;48 zero-exit commands/all96 outputs; both downloaded bytes/hash match
  persistent owner output. Seven screenshots preserved, ordinary and reader
  final renders visually inspected. Credential scan across156 evidence/build
  files has zero matches; no secret values logged. Confirmed owned API/preview/
  Worker cleanup; DB/volume/network/private configs retained for local reuse.
- Updated UI acceptance, exit/STATUS/phase/environment from actual evidence.
  UI closes only; M3 remains IN_PROGRESS, stage demo and existing other phase
  limits open. Backend production hashes unchanged from accepted permissions;
  ADR-012/fixed-load/scope preserved. Original report disconnect remains unknown;
  HTML error repair is not its cause/cure. No unrelated full suite, deployment,
  generic roles, commit, push or next increment.

### DL-20261201-005 — same-Job stage demo and local M3 engineering exit

- Read AGENTS/STATUS/PLAN/Phase03/decisions/exit/UI/runbooks and current one-shot
  Worker implementation. Preserve dirty/untracked tree and all existing runs.
  No separate whole-M3 command, mandatory manual-signoff or M3 video gate found;
  PLAN assigns Chinese recording material to M7. P1-09 remains user-reviewed later.
- Added demo_m3.py/sh and installed-Chrome demo-m3.mjs by reusing existing fresh
  config/role/migration/image/build/API/UI/Worker/evidence/owned cleanup helpers.
  Added English operator narration, root prep/start/run/restart/cleanup commands.
  Fresh independent input m3-demo(2,6,10),new private creds/DB/artifact namespace.
- Audited historical retry/reconcile/load/permissions/loss/UI hashes. Production
  differences from old retry/load are main route additions and equivalent control
  admission helper extraction. Policy/migrations/Worker/runtime/task unchanged;
  current15+11 cover affected sharing. Do not claim old tests executed new code.
- Ran sh scripts/verify_m3_cancel.sh using accepted cached immutable images:
  researchdock-api-20261201T154030-b2f0e8cd,13 passed/0 failed/0 not run. Ordinary
  first success/readback/zero capacity, running/queued/race/priority/lease/timeout/
  late natural exit/delayed start/UNKNOWN confirmation gates pass on current backend.
- First demo researchdock-api-20261201T154125-1e67f619 retained:2 passed,1 blocked,
  5 not run. docker network create exit1: all predefined address pools fully
  subnetted. No browser/application assertion ran. Inspected existing networks;
  changed only new demo IPAM to select unused explicit /28. No pruning/cache/
  volume/network removal/global configuration or old DB reuse.
- Ran sh scripts/demo_m3.sh anew:researchdock-api-20261201T154304-84a78c26,
  8 passed/0 failed/0 not run,7 real visible Chrome assertions,4 frontend tests.
  Same page-created A job a41fbd82-03c2-4559-bd6b-f17762ba0c0c sees QUEUED while
  fixture B reserves2 CPU/1024MiB. Real one-shot Worker returns IDLE/no attempt.
  Reader page sees same job NODE_CAPACITY with separate node/reason observed_at.
  Fixture confirms holder exit137/API release; reader observes ELIGIBLE/QUEUED.
  New explicit Worker invocation first attempt0003c42f-3b19-4932-b632-70a456c6a363
  succeeds; DOM actually records RUNNING and SUCCEEDED without refresh. Owner
  reads complete log identity/valid empty stdout and downloads matching JSON/CSV:
  group m3-demo,count3,mean6,min2,max10. Reader final NOT_QUEUED/SUCCEEDED/zero.
  QUEUED logs409 ('not generated') is the existing API contract, not a failed task.
- New exit-source-audit opens11 passed records, verifies all referenced command
  outputs and no within-run drift. Final demo81 source/9 contract hashes match,
  30 zero commands/60 outputs; build3 files identical to accepted UI; downloads
  match persistent attempt bytes. New13 has62 zero commands; only subsequent
  mapped change is unrelated demo network setup. No application source edits.
  Five screenshots visually inspected. No trace/HAR/video/credential URL/storage.
- Old UI evidence153 files/tree hash identical before/after, DB not restarted;
  inspect confirms old/new DB stopped and no new owned running container. New
  private configs/volumes/networks/evidence retained. First failures intact.
- Added explicit M3_TEST_MATRIX, updated EXIT_REVIEW/STATUS/Phase03:local M3
  engineering ACCEPTED, all required bounded gates accounted for. Earlier open
  phase language retained as dated history. Exact publication-window interleaving
  remains a review coverage suggestion; HTTP disconnect still not reproduced/
  root unknown. No exactly-once, physical-node recovery or production claim.
  M3S planned only; no new implementation, sub-agent, release/tag, commit or push.

### DL-20261201-006 — M3S lifecycle contract and executable-slice definition

- Read actual AGENTS,dirty working tree,STATUS/PLAN/Phase03,Service/ADR-007 design,
  API/Worker/scheduling/log implementations. Existing M3 accepted baseline remains;
  no Service implementation or preexisting independent Service phase order found.
- User explicitly authorized parallel read-only review. service_reuse_review
  inspected current Job/attempt/Worker/runtime/log/permissions/time/capacity
  mechanisms and returned twelve reuse/gap rows. Critical finding:worker.main
  exits after run_once;API lazy lease refresh and node snapshots are not a
  persistent container/HTTP observer. No edits/tests/processes from that reviewer.
- Drafted api/SERVICES.md,Phase03S,first-slice task and persistent review report.
  Specified desired/container/HTTP/operation separation,raw/effective timestamps,
  new persistent Service agent with separate capability/runtime observer lease,
  bounded health/freshness policy,owner HTTP/log/API projections,idempotency,
  conflicting operations,exact owned cleanup and shared Job reservation gates.
  Added ADR-014 for material architecture/capacity/access choices;no role system,
  automatic restart/rollback,cloud/public deployment or general recovery.
- Independent stage_tester reviewed draft and supplied fifteen scenario test
  designs with preconditions,triggers,observations/evidence. Found four blockers:
  STOP could wait behind a Job needing its capacity;confirmed cleanup could age
  into UNKNOWN;stale report fencing did not prove no late Docker launch;late
  health could implicitly resurrect failed deploy. Main corrected each plus
  stable/previous-stable chain,STOPPING/DELETING/NOT_READY projections,raw/effective
  DTOs,post-success observer lease,enumerated probe outcomes and log failure rules.
- Recheck confirmed all material issues resolved,then sharpened four stop/delete
  no-op mappings. Applied and independently re-read final wording:STOP on STOPPED
  no-op;DELETE on DELETED no-op;DELETE on STOPPED new operation/tombstone;STOP on
  DELETED409. Final actual stage_tester conclusion:contract reviewed,no remaining
  unaddressed contract testability blocker. This is Static-only,not runtime pass.
- First planned executable entry sh scripts/verify_service.sh is explicitly not
  implemented/verified. Slice covers fresh real API/Engine/HTTP/continuous agent,
  owner reads/access/logs,controlled stop/delete,negative auth/fencing/UNKNOWN and
  mixed Job capacity. Normal cases zero reservations;isolated UNKNOWN cases retain
  DB quarantine even after verifier-owned teardown,no invented reconciliation.
  Update/rollback/UI/full agent-restart inventory stay later M3S gates.
- Static validation:Markdown local targets and whitespace checks passed;current
  implementation hashes match accepted M3 demo and current13 production snapshots.
  No runtime tests,container/service/dependency startup,new runs,commit or push.
  Updated STATUS/phase to M3S IN_PROGRESS(contract reviewed only);M3 engineering
  accepted and ADR-012 unchanged. P1-09 awaits user's own answers;not signed off.

### DL-20261201-007 — first executable local Service slice

- Read AGENTS,current dirty tree,Service contract/ADR-014/phase/first-task/review.
  User explicitly authorized main control integration plus one implementation
  agent and independent stage_tester execution. Preserve all existing work/runs;
  no commit/push/tag or unrelated phase implementation.
- Agreed private wire/ownership before parallel implementation:main API/schema/
  shared allocation;service_agent_impl owns persistent agent,HTTP template and
  Docker adapter. Distinct capability/runtime lease,operation/generation/sequence,
  command intent/completion/drained,typed probes and pre-removal API exit proof.
  Additive006/007 migrations;existing001–005 unchanged. Service held allocations
  join Job/node diagnostic sums under original node lock;STOP/DELETE bypass new-
  resource queue/admission. Job quota/FIFO/UNKNOWN/fencing and ADR-012 preserved.
- API implements owner/project v1 allowlist,202 operation identifiers,idempotency,
  separate desired/physical/HTTP/historical operation projections,live bounded
  logs,authenticated fixed root proxy,stop/start/delete/tombstone and unique
  release. Agent persists past deploy success,real2s HTTP probes/5s log snapshots,
  fixed nonroot/readonly/resource-limited loopback HTTP image,strict identity and
  owned network/container cleanup. No automatic restart/takeover or image update.
- Preserved first runs:165425-fe0ac1d7 blocked at Python digest metadata120s;
  use inspected accepted cached Python-containing image for attributed builds.
  165648-4fc025c6 failed agent event-name collision;minimal fix.165849-1a6f0eaf
  exposed Docker internal bridge without usable published port;use owned bridge
  plus strictly loopback published access per contract,no global Docker change.
  170039-7828932c passed first6-gate real same-Service smoke.170541-2bba62c4
  passed expanded14,retained before final log/PENDING/hygiene refinements.
- Main refined live log cadence,post-cleanup pending start projection,strict
  cleanup IDs/deadline,private deterministic log/inspect faults and state/evidence
  units. Fixed verifier capture of ownership lease_token fields;private600 original
  results retained,only public token fields redacted with note. New actual results
  redacted from outset;no bearer/ownership credentials exposed in final evidence.
- Froze84 files for independent stage_tester;main made no frozen edits during its
  actual execution. Initial approval/tool wait was interrupted without a run;
  do not label as app failure. Independently executed172653-2d693bbb14/14 and
  supplemental173057-cfea971e6/6. Report/source audit confirms one correlated
  Service/runtime/container/probe window,ongoing HTTP503 and immutable deployment
  history,queued Job denial→STOP claim→API verified exit→drained/absence→release→
  normal queued Job success. Honest note:initial core top-level tool handle lost;
  completed PASSED/all subprocess outputs verified,not invented entry return code.
- Promoted independent queued-Job/never-claimed supplement into repository
  verify_service_queue.py;root verify_service.sh now runs14+6 serially in fresh
  DBs. Production/case semantics unchanged. Refroze88 files and stage_tester
  reran final repository entry:core173651-922212bb14/14,queue173954-d851a5a3
  6/6,top-level exit0 directly observed. All88 frozen files unchanged during
  execution;both run source-drift arrays empty,62 zero-exit commands/124 outputs.
  Thirteen adapter/state/credential-evidence unit tests pass. New source/image/
  policy attribution and final-entry audit retained;no new library install.
- Shared M3 regressions on current production:permission171123-7e8693c0=15/15,
  cancellation/deadline171319-6c20a231=13/13,loss/admission173058-b249f7dc=11/11.
  Loss first171205-dfb6fc3f selected normal short fixture in new wrapper;corrected
  to original sleeping/unreachable semantics.172654-b302201a retained isolated
  network IPAM concurrency collision;serial retry passed,no prune/resources lost.
  Independent tester checked production hashes and all regression records.
- Final Service identity details belong to acceptance/raw results rather
  than copied here:canonical core links [acceptance](M3S_FIRST_ACCEPTANCE.md).
  DB event order includes first HTTP success while operation pending readiness,
  second success→deploy completed;later same-container503→unhealthy without
  changing history;confirmed exit/cleanups/release before queued Job claim. DB
  event time is not directly measured commit time;node lock supplies ordering.
- Normal confirmed-cleanup paths release exactly;core intentional agent-loss case
  retains1CPU/256MiB UNKNOWN reservation in its stopped isolated DB. Owned verifier
  teardown removes its container/network without impersonating reconciliation.
  Queue supplement ends0held. Existing UI DB/runs,volumes/caches remain preserved.
- Updated STATUS/Phase03S/contract status/first-task pointer and scheduling-read
  sum documentation from executed evidence;independent report and first failures
  retained. Only first executable slice accepted;M3S IN_PROGRESS. Update/rollback,
  full takeover inventory,Service UI/remaining faults/phase load+demo stay open.
  Uncertain arbitrary late Engine commands and induced stop-deadline failure are
  not certified by passing successful cleanup. Historical Job HTTP disconnect
  still not reproduced/root unknown. P1-09 awaits user's answers. Stop here.


## 2026-12-03 — M3S exit audit and minimum Service UI

- Read current contracts/state and waited for an explicitly requested independent
  read-only exit audit. Phase item4 requires UI,permissions consolidation,workload
  and demo;no concrete version-interruption window was found as a UI dependency.
  Recorded the distinction in M3S_EXIT_REVIEW rather than expanding recovery.
- Added Vue Service mode on the existing private runtime authentication,serial
  polling,abort/epoch fencing and explicit error timestamps. Page controls cover
  fixed deploy/start/stop/delete/update/previous rollback;status separates target,
  observed/stable version,health,operation outcome and controlled-entry readiness.
  Uncertain mutations retain their original private key/body for explicit replay.
- API snapshot adds only owner-scoped stable revision_id/version metadata;no
  schema,agent,lease,admission or cleanup behavior changed. Updated SERVICES and
  web runbook. Added session tests,real Chrome Service verifier and current-source
  wrapper for the original Job/reader browser regression;no new dependencies.
- Preserved main Docker sandbox failure013641-556b7b40 and successful smoke
  013759-efd1e327. Statically corrected the unused Job wrapper's invalid borrowed
  super() method during independent014053-066c15fb:behavior8 passed but source
  guard/top-level exit1 correctly retained. Final source was refrozen and rerun;
  no failed evidence was overwritten or misattributed as a product failure.
- Independent exact commands:sh scripts/verify_service_ui.sh (014711-cdebdf41,
  8 gates/13 browser assertions);sh scripts/verify_service.sh (014933-55fe8e73
  core14 and015237-a7674a97 queue6);sh scripts/verify_service_ui_jobs.sh
  (015254-fcab98b9,8 gates/10 browser assertions). All three exits0;final36/0/0,
  145-file freeze unchanged. See M3S_UI_STAGE_TESTER for DTO472-response audit,
  secret scans,actual identities,UTC evidence times and bounded applicability.
- Actual page ROLLBACK failed at natural startup deadline;the same container's
  later real health200 did not change failure/stable chain or reopen entry.
  Page STOP retained capacity until exit/drain/owned absence proof,then released
  once. A/B positive content,foreign404 and late real response isolation passed.
- Closed only minimum Service UI. Historical66 and later21 remain separate prior
  evidence;not rerun totals. M3S remains IN_PROGRESS,permissions consolidation,
  Service workload and phase matrix/demo open;P1-09 awaits the user's answers.
  No commit,push,unrelated suite,resource pruning or subsequent feature.

## DL-20261203-003 — Service permission matrix accepted

- Read current instructions/status/plan/phase/decisions/contract/exit review and
  current runs; preserved the pre-existing dirty worktree and historical failures.
  User explicitly authorized read-only evidence delegation and independent tester.
  No repository custom agent configuration was found; a dedicated stage_tester
  sub-agent performed independent execution/review, without implementation edits.
- Read-only evidence inventory found incomplete all-identity route groups,
  two-existing-object reads and per-denial eligible-write invariants. Added
  `scripts/verify_service_permissions.py`; product/API/agent/schema/UI unchanged.
- Main sandbox run022116 exited1 (Docker permission blocker); approved outside
  sandbox smoke022352 passed11/11 exit0. Strengthened content/create assertions.
  Independent sandbox022712 exited1; unreturned escalation was interrupted with
  no session/exit and no attributed run. Independent023038 exited1 (10 PASS/1 FAIL):
  asynchronous log snapshot was valid but empty. Repaired the verifier's invalid
  immediate `/healthz` text assumption; preserved first failure and its held1 DB.
- Final independent execution: permissions023649-058fdfd7 passed11, core023315-
  6f627087 passed14, queue023633-818ab2ee passed6. Two exact entries exited0;
  final31/0/0,131 frozen code files unchanged. Matrix448 real requests/154
  snapshots/35 equal persisted write proofs; matrix+queue held0, core held1 is
  its required conservative UNKNOWN negative case. No deadline/lease relaxation.
- [Authoritative matrix,commands,runs and applicability](M3S_PERMISSIONS_ACCEPTANCE.md),
  [independent report](M3S_PERMISSIONS_STAGE_TESTER.md). Historical restart17
  positive recovery hashes were checked; historical36/66/21 are not new totals.
  EXIT_REVIEW permission item closed; STATUS advances to fixed Service workload.
  M3S remains IN_PROGRESS; phase matrix/demo/runbook and P1-09 remain open.
  No load execution,commit,push,release or cloud action.

## DL-20261203-004 — fixed Service small workload accepted

- Read instructions,status/plan/phase/decisions/Service contract/exit review and
  latest runs; preserved existing dirty worktree and all prior evidence. User
  explicitly authorized a read-only reuse sub-agent and independent stage_tester.
- Reuse review identified existing ServiceRun/Worker fixtures,node-lock ledger,
  real STOP proof chain and synthetic artifact oracle. Froze the [protocol](M3S_LOAD_PROTOCOL.md)
  before execution:3 isolated rounds,Service A1CPU/256MiB,two B Jobs1/2CPU,
  node2CPU/1024MiB,user_limit1,100 ready200 +7 expected503,final0. New counts/rate/
  repetitions are experiment choices,not stage requirements. Added only verifier,
  protocol and evidence documents; no product/schema/API/agent/UI changes.
- Sandbox115636-a347e769 exited1 due Docker socket permission,including teardown;
  environment blocker retained. Static schema-field correction preceded any DB
  query execution. Approved main smoke115655-703b1582 passed9/9,exit0. Strengthened
  inventory,CSV/API artifact hash,release-order and sentinel-absence assertions
  after review. No invented implementation failure. Independent tool call waited
  319 seconds then was interrupted without session/exit/attributed run; recorded
  as uncertain tool outcome. Subsequent exact invocation executed normally.
- Actual independent executor/reviewer was sub-agent `/root/load_stage_tester`,
  acting as stage_tester; no custom-agent configuration claimed. Final load runs
  120628-15107d60,120710-f8b2991f,120756-68562400 each9/9 and direct exit0;
  queue121059-a8dc6b58 passed6/6,exit0,total33/0/0. Separate main scheduling
  unittest7 passed,exit0. All117 frozen source/protocol/fixture files unchanged.
- Each round reconciles1 Service/2 operations/1 runtime/2 Jobs/2 attempts/4
  artifacts. Normal Service holding1CPU/256MiB,peak2CPU/512MiB,final0 before
  teardown;100 HTTP200,7 expected503,unexpected0. Same independent sentinel CID
  survives STOP then confirmed removed. Ordered ledger plus exit/drain/absence/
  release events precede waiting Job claim. Engine execution times,DB queue/
  attempt times and client monotonic readiness/STOP metrics are distinct.
- Actual Service image IDs differ per isolated build; read-only Engine checks
  show identical RootFS/runtime Config. Exact metadata cause remains unverified;
  no digest-identity claim. Task/PG digests and synthetic dataset SHA agree.
  [Authoritative results](M3S_LOAD_ACCEPTANCE.md),[independent report](M3S_LOAD_STAGE_TESTER.md).
- Closed workload item in EXIT_REVIEW and advanced STATUS. M3S IN_PROGRESS;
  phase matrix/demo/runbook left for next increment,P1-09 pending. No commit,
  push,release,cloud action,deadline/lease change or broader reliability claim.

## DL-20261204-001 — stage matrix and core Demo/runbook delivery

- Read pasted task,AGENTS,current authoritative phase/status/exit/contracts/ADRs,
  increment acceptances and raw runs;preserved all dirty worktree changes/history.
  User explicitly authorized independent agents. Matrix author `/root/matrix_audit`
  created30 engineering behavior rows with bidirectional run/entry/requirement
  indices,scoped source applicability and detailed non-covered recovery windows.
- Added `scripts/audit_m3s_evidence.py`;main static-only audit
  m3s-evidence-audit-20261203T042304-3d349456 exit0,independent re-execution
  042331-adb9f52a exit0.13 selected raw result/command/source records checked;
  extra C queue/G original Job records separately reviewed. Exact DTO hash
  reconstruction and uninvoked helper analysis justify historical reuse.
  G executor/unknown top-level exit provenance corrected in matrix,not invented.
  [Independent matrix review](M3S_MATRIX_STAGE_TESTER.md) accepted D01 without
  unnecessary Docker reruns. Historical36/31/66/21/33 are separate overlapping
  groups,not a stage total. P1-09 remains USER_PENDING.
- Demo author `/root/demo_builder` added isolated core harness/browser/documentation;
  Python compilation and Node syntax check exit0. Independent reviewer
  `/root/matrix_stage_tester` did not implement it. Two reviewer escalations
  waited168/154 seconds then were interrupted without session/exit/new run;
  retained as uncertain tool outcomes. Root transported the actual exact command.
- First actual `.local/api-venv/bin/python scripts/demo_m3s.py`,session55120,
  run003025-f8a239bb exited1:5 PASS/1 FAIL/2 NOT_RUN,cleanup passed. Duplicate
  test ledger installation in fixtures conflicted with inherited migration.
  Removed only duplicate installation;independent reviewer verified/refroze repair.
  No product,lease,timeout,contract or schema change. First evidence preserved.
- Fresh full repaired execution003130-60f32d46,session22225,exact same entry,
  direct exit0:8/0/0,real Chrome158 five assertions/five screenshots. Service
  UI DEPLOY/status/log/HTTP/STOP/DELETE is real;two Job submissions/Worker claims/
  four downloads are real API fixtures,explicitly not Job-page clicks. Peak
  reservation2CPU/512MiB,final0. Exit19/drain21/release22 precede waiting Job claim;
  no Service container/network remains before teardown,no active owned containers
  afterward. Retained stopped DB/artifacts remain diagnostic evidence.
- Independent raw/visual/CLI verification accepted D02 within the documented
  scope;actual screenshots01/03/05 viewed.133-file pre-document-status union
  matched;107 evidence files scanned against private credentials,zero matches.
  Three CLI --help checks exit0 in m3s-demo-doc-check-20261203T043340. Manual
  retained-environment restart and optional extensions were not rerun. Actual
  executor=root transport,reviewer=/root/matrix_stage_tester;no independent
  process-launch claim. [Detailed reproduction report](M3S_DEMO_STAGE_TESTER.md).
- Updated matrix,Demo/runbook,EXIT_REVIEW,STATUS and Phase03S. Final documentation
  status edits are subsequent delivery metadata,not executable drift. Final
  reviewed file hashes are attached to successful run as final-delivery-manifest.json.
  Closed only matrix/core Demo delivery;M3S IN_PROGRESS,overall exit review and
  user/external review next,P1-09 USER_PENDING. Stop here;no M4,commit,push,release,
  new feature,cloud action,evidence deletion or generic recovery claim.

## DL-20261204-002 — M3S overall engineering exit review

- Compared all 30 behavior rows with the reverse evidence register. Recorded
  four forward-only and eleven reverse-only links, corrected them against
  actual assertions, and verified 53 symmetric primary/supplemental/cross
  relationships across 11 evidence groups. Restored explicit recovery phase
  boundaries in [the matrix](M3S_TEST_MATRIX.md).
- Main and independent reviewer `/root/matrix_stage_tester` executed
  `.local/api-venv/bin/python scripts/audit_m3s_evidence.py`, both exit 0.
  Static-only runs: m3s-evidence-audit-20261203T170805-5d7f35ca and
  m3s-evidence-audit-20261203T170736-aa353915 (UTC run names). The reviewer
  separately inspected C queue, all three G records and both original Demo
  results. No product runtime regression was required or executed.
- Reused earlier execution evidence with exact DTO hash reconstruction and
  invoked-dependency analysis. Preserved original failures and uncertain tool
  outcomes. The Demo's original main-session process launch and independent
  raw/visual/CLI review retain their stated scopes.
- Froze Git HEAD and dirty worktree inventory, 47 production/configuration
  files, 84 verifier/fixture files, and 196 evidence files across 68 historical
  run directories, with zero drift. Final delivery documents are hashed in a
  separate manifest in the main audit directory.
- [Overall engineering review](M3S_EXIT_REVIEW.md) and [independent signoff](M3S_EXIT_STAGE_TESTER.md)
  passed. M3S remains IN_PROGRESS pending user/external final acceptance.
  P1-09 remains USER_PENDING. M4 retains its M3S and explicit provider/budget
  dependencies.

## DL-20261208-001 — Formal M3S engineering signoff

- The user accepted the frozen engineering result and authorized formal
  closure. The user reported external ChatGPT review of the uploaded
  evidence package. The earlier local independent review retains its
  separate raw-record and static-audit scope.
- Rehashed the frozen local sources, verification files, evidence and prior
  document snapshot. Cross-checked the historical audit and performed a
  read-only Git checkpoint preflight. The original freeze remains intact.
  New evidence is in runs/m3s-formal-signoff-20261208T023343-5729aaf4.
- Updated the engineering disposition in STATUS, PLAN, Phase 03S and the
  exit review. The exit review now includes the grounded code study index.
  No runtime suite was repeated for these changes.
- P1-09 remains USER_PENDING. The M4 provider and budget decision remains
  open. The checkpoint is a proposal and the Git index is unchanged.

## DL-20261222-001

Phase 0 local handoff and workflow audit, 2026-12-22 (Asia/Shanghai).

- The earlier checkpoint proposal was subsequently realized in local HEAD `5086bc9`. At entry, main was one commit ahead of the locally cached `origin/main` at `ea31e17`, with one worktree, no staged paths, 11 modified documents and 21 untracked benchmark files. No live upstream query or synchronization. Reviewed tracked paths and ignore behavior. Raw runs and local configurations remain excluded.
- Three native read-only agents independently reviewed architecture, test evidence and process. The lead inspected the code, scripts, historical failures and results, reviewed findings, and made the integration decision. [ADR-016](DECISIONS.md#adr-016) records the workflow change. [STATUS](STATUS.md) separates the accepted baseline, open risks, proposed work and archived chronology. Updated the README, PLAN references, collaboration rules and [environment record](ENVIRONMENT.md).
- Executed `.local/api-venv/bin/python -B -m unittest discover -s tests -p 'test_*.py'` in the prepared workspace (68 passed) and `node --test web/tests/session.test.js` (7 passed). In a temporary `git archive HEAD` export with empty `.local/` and the same interpreter, 1 of 68 failed (exit 1 instead of 75 in the output-permission case). Both publication fault tests passed on missing input before the intended faults. In a separate export adding only synthetic `benchmarks/seeds/B1/fixtures/valid.csv`, 68 passed and both injected errors appeared. See `runs/phase0-20261221T182147Z/` for comparison records and first failure. No change to tracked tests or fixtures.
- Static-only evidence audit executed via `.local/api-venv/bin/python -B scripts/audit_m3s_evidence.py`, exit 0, 13 archived records in `runs/m3s-evidence-audit-20261221T182116-f9853058/audit.json`. Independently matched the [original freeze](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08) and all 47 production, 84 verification and 196 evidence files. The 131 source and verification files also matched HEAD. All 68 indexed run directories existed. Inspected M1–M3 results, restart and intentional UNKNOWN cases, the initial DuplicateTable failure and repaired Demo, and recounted the three mixed HTTP samples against [load evidence](M3S_LOAD_ACCEPTANCE.md). The static script alone does not prove run completeness.
- No product runtime rerun, production changes, test changes, model comparison, Git write, release or infrastructure work. The user confirmation boundary remains in [STATUS](STATUS.md).
- Document verification covered local links and heading targets in the seven edited files, diff whitespace and the pre-edit file inventory. A local patch against the entry worktree is retained under `.local/phase0-20261222/` for selective review and reversal.

## DL-20261223-001

Local reliability and reproducible delivery, 2026-12-23 (Asia/Shanghai).
The user confirmed the local batch and [lead workflow](../AGENTS.md).
Three native agents split verifier repairs, lifecycle implementation and
independent fault testing. The lead integrated the [local entry](../scripts/local_delivery.sh),
reviewed the changes, ran the isolated checks and cross-checked raw evidence.
[Coverage and limits](M3S_TEST_MATRIX.md#post-signoff-local-regression)
describe the behavior. No schema change, new platform target or broader
restart authority was introduced.

- **Executed.** Exported the working contents of 218 tracked paths plus 11
  explicitly identified product/test inputs. Each copy started without Git
  metadata, benchmark drafts, historical runs or private credentials. The
  ignored workspace `.local/delivery-20261223/` retains `source.json` and
  `final-source.json`, install logs and separate `src/runs/` and `final/runs/`
  trees. These are candidate snapshots, not commits. See [environment](ENVIRONMENT.md#local-delivery--2026-12-23)
  for the initial network block, recovery and cache limits.
- **First pass.** The initial export passed 86 Python and 7 Node tests. Demo
  `041335-c7922dcc`, lifecycle `041409-32c5b6ee`, permissions `041720-a45cde44`
  and queue `041808-dc236615` passed their then-current checks. Independent
  review found assumed empty-state metadata, a default-zero permission check,
  excess inventory output and cleanup that could run after failed preflight.
  These runs do not establish those corrected assertions. The second export
  includes direct DB/inventory checks, owner and exit checks, scoped network
  logs and cleanup fallbacks. Historical failures remain intact.
- **Fast checks.** The second clean install, pip check, 89 Python tests and
  7 Node tests passed. The isolated P1-06 host-only run
  `local-20261223T042121-eecfb1ff` exercised 10 inputs and 16 commands.
  The separate P1-07 Docker protocol was not rerun. All shell syntax checks
  passed. Seventeen optimized wrapper invocations refused execution.
- **Executed static-only audit.** `runs/m3s-evidence-audit-20261222T201953-009ec31d/audit.json`
  verified the 13 frozen historical results. Exit 1 and `NOT_APPLICABLE` were
  expected because the reviewed sources have changed. No historical result
  certifies this new batch.

Final export integration evidence lives under
`.local/delivery-20261223/final/runs/researchdock-api-20261223T<suffix>/results.json`.
The entries are separate executions with overlapping setup and assertions.

| Entry | Suffix | Reviewed result |
| --- | --- | --- |
| Demo | `041950-ce3f6bc5` | 8/8. Three empty tables, no initial owned workload, no preassigned lease, five browser assertions, no page errors, four matching downloads, STOP pending held capacity and returned 503, final ledger zero. |
| Mixed | `042018-fd184515` | 9/9. One fixed round, 107 distinct matching traces, 100 HTTP 200 and 7 expected 503. Two Jobs, four artifacts, peak 2 CPU / 512 MiB, final zero. The sentinel survived the workload and was removed by ID. |
| Update | `042054-10046a64` | 9/9. The old container and network were absent, release preceded the new reservation, and a normal STOP freed v2. |
| Service permissions | `042114-ca71ce24` | 11/11. Verified 35 denied writes against unchanged before/after state. Zero held runtimes in a direct pre-cleanup count. No standalone Job matrix rerun. |
| Queue | `042209-567cb965` | 6/6. Waiting Job took precedence. STOP and DELETE succeeded before a Service claim. |
| Lifecycle | `042215-cee5b7bd` | 11/11. A live-lease 18.8304 s observation gap gave 503, then 503 and 200 on fresh samples. Explicit post-expiry adoption preserved the original container. Successful restarts rotated v2/v1, preserved v2/v1, then rotated v1/v2. The next rollback served v2. Failed operation history remained. STOP timed out before removal. The explicit retry held capacity through deferred proof, then exit 166, drain 168 and release 169 occurred in order. |
| Service | `042522-566c4730` | 14/14. Covered concurrent operations, stale reports, durable STOP/DELETE, Engine uncertainty, late health, an unrelated surviving Job and observer loss. Exactly one intentional UNKNOWN reservation remained in the stopped test DB. Fixture teardown granted no reconciliation. |

The lead checked all seven final result files, source manifests, command outputs,
process exit records, scoped database stops, artifact hashes and reservations.
The browser STOP screenshot showed desired STOPPED, observed RUNNING, retained
capacity and 503. The local receipt is `.local/delivery-20261223/verified-results.json`.
A final name-filtered Docker check reported 106 exited database matches and
no running matches. No historical resources were removed. The proof-loss
case defers the first delivery after removal. It does not simulate every network
or crash window. The earlier intermittent incidents remain unexplained.

The local Git inventory in `.local/delivery-20261223/git-review.json` separates
40 product and verification paths, 18 documentation paths including earlier edits,
and 21 existing untracked benchmark drafts. The previous local checkpoint
`5086bc9` remains ahead of cached `origin/main` by one commit. A whitespace
check of that commit alone flagged a trailing blank line in `api/retry.py`.
The current unstaged diff passed its whitespace check. No staging, commit, push,
live upstream query, public release, hosted CI or cloud action took place.

## DL-20261223-002

The user authorized the reviewed publication sequence, local follow-up and M4
assessment. GitHub reported public main at `ea31e17`. The lead and independent
reviewers checked the unpublished `5086bc9` history, tracked and untracked
paths, identity metadata, ignore rules, candidate links and seven integration
receipts. All 40 product and verification changes matched the final local
export. Eight Markdown files had changed before publication review. The
earlier fast suite is recorded above. No new runtime execution is inferred.

The publication scope includes the 59 reviewed changes plus two historical
documents whose raw-result links now identify the local run and evidence
policy. The preparation inventory describes local drafts only. Exclude the
20 seed and tool files, raw results, private inputs and delivery archives.
Preserve the existing EOF blank line in `api/retry.py` as recorded in the
original checkpoint. Follow up on proof verification outages during healthy
lease renewal and name-based container starts and test signals. This entry
records preparation and does not certify a push, release or deployment.

## DL-20261223-003

On 2026-12-23 GitHub main advanced from `ea31e17` to `c4967d9` with the
preserved checkpoint and five grouped commits. The lead verified the full
remote SHA. Initial Git transport attempts timed out or disconnected. A
command-scoped authenticated push succeeded without changing Git settings.
A clean archive of the committed source reused the accepted local Python
environment and passed pip check, 89 Python and 7 Node tests. The user
authorized separate publication of reviewed P1 fixes and the M4 assessment.

The lead integrated [Service identity and deadline guards](../api/SERVICES.md#creation-identity-and-cleanup-proof-timeout).
An independent tester wrote [two isolated checks](../scripts/verify_service_identity.py)
and reviewed raw events. Independent review identified an earlier replacement
window before the database pin and an ambiguous fixture creation outcome.
The second iteration checks the CREATE result against a fresh API inspection,
keeps rejected creation uncertain, requires an explicit startup diagnostic
and reconciles ambiguous sentinel creation by exact name, owner and full ID.

All run suffixes below refer to local `runs/researchdock-api-20261223T<suffix>/results.json`.
The first identity pair `154006-fb6518e6` and `154022-af5b8899` passed its
then-current assertions. Lifecycle `154053-e68dad73` failed during readiness
polling after rollback and restart. Docker creation returned zero. The agent
observed RemoteDisconnected and client trace service-0172 saw connection
refused without a matching API trace. Owned teardown passed, one reservation
remained and the next two checks did not run. The earlier API log contains a
report response but cannot establish delivery or the cause of the interruption.
The chained Service check did not start. Preserve the failure independently
of subsequent results.

- The revised fast suite passed pip check, 93 Python and 7 Node tests.
  Additional in-memory checks covered five fixture lookup outcomes and six
  signal authorization and identity cases. These are separate from the suite.
- Startup `154523-293cb83d` passed 8/8 with two unstarted IDs, an explicit
  identity refusal, no START intent and no agent start, logs, stop or removal.
  Cleanup `154535-f8790ad2` passed 8/8 with seven rejected proofs, continued
  renewal, one timeout event, UNKNOWN, 503 and rejection after the obstruction
  was removed. Both fixtures removed their own sentinel and retained exactly
  one reservation in each stopped database. Teardown did not authorize release.
- Lifecycle `154606-05ea78ec` passed 11/11. The observation gap was 18.940376 s.
  The timed-out STOP preserved the original runtime. On explicit retry, exit
  169 preceded drain 171 and release 172. The final held count was zero.
  No assertion or timeout was relaxed. This does not resolve the transport incident.
- Service `154931-ac2d4e1f` passed 14/14 including command fencing, health
  signals, Job isolation, shared capacity and natural observer lease expiry.
  The stopped test database retained one intentional UNKNOWN reservation.
  Across the four final runs the lead checked source and contract hashes,
  individual outcomes, command records and database exit evidence. The
  standalone restart, update-failure and rollback-failure wrappers were
  reviewed statically. Their shared signal helper ran in the Service suite.
  No full historical or cross-platform rerun is claimed.

The [M4 assessment](M4_ASSESSMENT.md) compares three regional candidates and
three monthly ceilings at the user's request. An independent review checked
the budget arithmetic and source publication boundaries. The example costs
do not establish an available offer. No procurement, exposure change or
deployment occurred.
