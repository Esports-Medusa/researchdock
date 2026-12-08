# M3 minimal polling UI evidence — 2026-12-01

**UI item accepted for the local M3 envelope. M3 remains IN_PROGRESS.**
Stage demo and existing other phase limits remain open. Scope, launch and
reproduction: [web README](../web/README.md). No Service/deployment, production
identity, generic admin system or backend authority change.

## Implementation and boundaries

Vue3/Vite in web/ connects to existing API through a loopback-only same-origin
/api proxy. Credentials are supplied in a runtime password input, cleared from
the draft immediately and retained only in a private session closure. No URL,
local/session storage, cookies, build environment credential or trace/HAR/video.
A view choice is not a grant; API bearer/owner rules remain authoritative.

Ordinary users submit local statistics/v1 and read the unsorted/unfiltered server
GET /jobs array, selected detail/log/history and JSON/CSV downloads. Lifecycle-
appropriate cancel and one eligible owner manual retry use existing contracts.
A202 response applies the actual returned CANCEL_REQUESTED; no terminal state or
release is guessed. Retry requires the first confirmed FAILED execution's narrow
ADR-012 proof; no automatic retry. No reconciliation controls are added.

Scheduling-read uses only nodes and an explicitly selected known job reason.
Nodes and reason have separate slots/observed_at labels. ELIGIBLE is rendered
"当前满足领取条件"; NOT_QUEUED "已离开队列", with actual job_status separately.
Contact wording is DB heartbeat freshness, explicitly not Engine/network online.

A serial queue and next-poll-after-completion timer avoid slow-cycle overlap.
Only current-view data is polled, one second after completion. Ten-second request
timeouts expose failures. Identity/selection/logout invalidate an epoch, abort
requests and clear relevant old data; every response guards before applying.
Selected-task changes clear detail/log/history/reason, identity changes clear
all old owner/view state. Failed reads retain last good data with explicit error,
request time and last-success browser time; server observed_at remains separate.

## Preserved preparation and repair evidence

1. `researchdock-api-20261201T132045-883082e7`: two passed, one failed/blocked,
   five not run. PostgreSQL pull failed before any browser/API/Worker launch:
   Docker Hub anonymous-token authorization EOF. Original command exit1,
   stderr and failure traceback/results remain. Not a UI/application assertion
   or the historical BuildKit lease fault.
2. Optional immutable-image support was added only to the existing verifier
   PostgreSQL bootstrap; default pull behavior stays unchanged. The UI verifier
   explicitly inspects/reuses the accepted local PostgreSQL16 image ID and checks
   actual architecture/digests/server version. No prune, new builder, global
   Docker change or dependency reinstall workaround. Four verifier evidence-
   reporting tests passed. No production API/schema/Worker/task change.
3. `researchdock-api-20261201T135431-fb2789be`: first real browser pass, eight
   gates/ten browser assertions, original records retained. Static follow-up found
   non-JSON proxy failures lost the HTTP code. Added a deterministic unit:
   before fix three passed/one failed for expected /^HTTP502:/ vs SyntaxError;
   minimal response parsing repair then all four passed. Browser fault changed
   to HTML503 to exercise the repaired branch. Red/green logs, exit/status and
   before/after source hashes are preserved in the final run. This is frontend
   error reporting, not a cure for the old report RemoteDisconnected.
4. The final changed snapshot was executed anew below. Older passes do not
   certify the newer error-handling source.

## Final real browser/API/Worker execution

Command: `sh scripts/verify_ui.sh`.
Run: `runs/researchdock-api-20261201T141351-c8a43f8f/results.json`.
**Eight PASSED gates, zero failed/blocked, zero not run; ten real-browser assertions
passed; four frontend async/error tests passed.** Installed Google Chrome
158.0.8127.88, headless isolated context (not a normal user profile), actual built
Vue artifact via Vite preview, real isolated PostgreSQL/API and Docker Worker.
No Playwright trace/HAR/video. This is automated browser interaction, not a
claim of manual human acceptance or mock-API substitution.

| Required UI path | Actual observed evidence | Preparation boundary |
| --- | --- | --- |
| A submits → own list → selected detail/log → terminal without refresh | Page-created job `b0412411-69a1-4bc6-8f67-af31d098eb4a`, SUCCEEDED; log metadata matches its real attempt, complete empty output is explicit; one document navigation total | Fixture runs the real independent Worker after page submission; no fixture POST substitutes for A's submit |
| Owner JSON/CSV downloads | Both page download buttons produce expected owner-a-only/count2/mean3/min2/max4; bytes match persistent owner artifacts | Browser download events, not direct test HTTP download; A-summary.json/.csv preserved |
| Same browser A→B; old detail/log isolation | Old real A log response deliberately delayed until B connected; A IDs absent; selected detail/log are fixture-B job `e9920995-f225-4b80-a532-e2f08b11a61f` | B job preseeded/executed before browser, distinct owner-b-only/mean12 fixture; actual login/logout/list/select/read are page operations |
| Failure/error update | Browser-injected HTML503 shows HTTP503 plus request and last-success times, retaining explicit stale data; subsequent real polling recovers | The503 is a controlled browser fault, not a claimed server incident |
| Running cancel202 | Page-created job `c6e39a2d-d1de-412d-bcb2-ff4427188f33` shows CANCEL_REQUESTED while Worker paused, then polls to confirmed CANCELLED | Fixture selects existing fixed sleep image, starts/pauses/resumes only this Worker; cancel POST is through page |
| Explicit eligible manual retry | Job `68509e62-37bc-4085-a1cc-4f96b7837fa1`: page retry of real confirmed exit75; first FAILED preserved, second SUCCEEDED visible | Fixture creates first permission failure and removes only its output fault; owner retry request is page action, second execution real Worker |
| Read-only capacity and reason | Full2 CPU/1024 MiB and NODE_CAPACITY/QUEUED for `e864fc93-5b9b-42ec-9d61-c0d082236bc1`; later NOT_QUEUED/SUCCEEDED and zero reservations | Fixture starts owned live holder, creates B waiter, confirms null claim; later confirms holder exit/publishes FAILED and runs next ordinary claim/Worker. Node/reason requests/rendering are page operations |
| Independent server times | Screenshot/API response log pairs node observed_at06:14:27.623980+00:00 and reason06:14:27.642819+00:00 | Browser reception times are separately labelled; no cross-clock elapsed calculation |
| No persistence/credential evidence | Empty browser storage/cookies, no credential URL/build/evidence match, no page exceptions; reader view does not poll user routes | Private runtime credential config remains only in ignored .local, never public evidence |

Browser response log also captured the intermediate ELIGIBLE/QUEUED snapshot at
06:14:26.603028+00:00; it was not a separately captured/asserted screen. Required
UI assertions check initial capacity and later actual state, without assuming
ELIGIBLE must last a polling interval. Screenshots are actual rendered pages;
01 ordinary-success and07 post-claim reader screenshots were visually inspected.
No page reload/manual refresh was used for state changes.

## Evidence inventory and audit

- `browser-results.json`:17 redacted page operations, ten named assertions,
  safe request paths/statuses/observed_at and browser/version/fault results.
- `results.json` fixture_steps: nine explicit setup/Worker actions, separate
  from page work. Trusted input/image registry switches occur while logged out,
  except the documented capacity-release transition; backend restart is a fixture
  action, not automatic application recovery.
- Screenshots01–07: A success/download, B isolation, explicit poll failure,
  pending cancel, retry success, capacity full and after real claim.
- `A-summary.json/.csv`, API generations/control Docker logs, independent Worker
  logs, preview/browser logs, build/source manifests and `ui-error-red-green.json`
  plus sanitized red/green unit logs.
- Separate `ui-evidence-audit.json`:76 current source and9 contract hashes match,
  empty in-run/current drift; three built-file hashes;48 zero-exit commands/all96
  referenced outputs; both download bytes/hashes match persistent owner output;
  all owned processes confirmed cleaned. Expected API/preview-15 is explicit
  teardown, not a crash. DB/volume/network/private configuration remain retained.
- The audit scanned156 public evidence/build files against all runtime secrets
  obtained internally from private config: zero matches; no secret values logged.
  Credential scan occurred after process cleanup. Backend production hashes match
  the accepted scheduling-read snapshot; only test setup/frontend was changed.

JSON SHA-256: `145381bbc552d349fb7ad0bd2a78d9a7e9b3d43fdd03162d9850ce41f4a163e9`.
CSV SHA-256: `f300d515e3a17c4d54d98c4f45615fe8fc182fb03b11617bfa3a19057a532e8f`.

Actual startup endpoints/ports are recorded in results.local_endpoints; they are
stopped after acceptance. For a reusable manual launch, follow web/README with
this retained run's private api.json/ui-worker.json and matching API port49601.
Run `npm --prefix web ci --cache .local/npm-cache` first on a fresh checkout.
Browser reproduction creates a fresh run and handles fixture lifecycle itself:

```sh
sh scripts/verify_ui.sh
```

No unrelated M1/M2/full permission/load suite was rerun. Accepted permissions,
ADR-012 and fixed-load conclusions retain their scope. The old report disconnect
remains unexplained; no cause/cure inferred from these clean browser paths.
**Close only the minimal UI item. Stage demo and M3 milestone exit remain open.**
No commit, push, sub-agent, new role or next feature.
