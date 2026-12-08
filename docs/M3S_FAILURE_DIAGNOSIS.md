# Service regression failure diagnosis — 2026-12-02

Scope:preserved first-slice failures,transparent diagnostic instrumentation,and
current20 regression. No production timeout/lease/fencing or acceptance predicate
change. Restart17 has independently passed;closure depends on current regression.
M3S remains IN_PROGRESS;P1-09 awaits the user's answers.

## Read-only evidence review before another execution

Two independently delegated read-only reviews inspected existing files only.
Main waited for both summaries before selecting new instrumentation;neither
reviewer started a process,changed a DB or mutated the original scene.

| Incident | Direct evidence | Limit / unknown |
| --- | --- | --- |
| HTTP response loss:122540-e6ee8481 | STOP479cec53-3e1e-4c44-bee4-e9c7939fe77b has matching client/server service-0062 and202. Last successful0067 is STOPPING/held=true. Traceback reports RemoteDisconnected while polling detail. Server0068 records200 application end. Final DB count held=1 | Client's old exception branch did not persist0068. Exception↔0068 is strong inference from sequential numbering/path/time,not two-sided direct trace evidence. No final STOP terminal state or release proof |
| DB connect timeout:121621-2e7737fe | Main verifier observer_loss→lease_expired→psycopg.connect(admin_dsn),not API. Instance is same-named isolated PostgreSQL,local port50500,database researchdock;configured connect_timeout2s. API69172 served proxy50304:19:13.057293Z;gate error04:21:59.427674Z;cleanup begins04:22:04.011780Z | Original verifier PID/connect start/client port were not recorded. Cannot locate TCP versus authentication failure or infer monotonic duration from wall clocks |

All names above are suffixes of `runs/researchdock-api-20261202T...` directories.
Raw tracebacks,results,API/agent logs and diagnostic JSON remain local there.

### HTTP evidence and limits

Original tests/load_api.py collected response status/body around ASGI send and
emitted request_end after the application returned. That is not proof of client
receipt. Existing logs do not independently establish socket bytes/close timing.
Uvicorn's installed h11 send can return without writing after disconnection;an
ASGI return alone must not be described as confirmed delivery.

Agent sequence14 recorded EXITED;sequence15 CLEANUP COMPLETED/UNKNOWN,then
ConnectionResetError and sequence16 UNKNOWN. Agent writes its report event
before network submission,so it is not an API acknowledgement. Engine stop and
inspect succeeded;no product container/network removal proof followed. API70651
was later ended by cleanup(-15),without evidence of a preceding self-crash.
Original STOP's final operation state is unknown;final held1 is directly known.
Do not equate either this loss or the simultaneous agent error with the historical
November report disconnect without causal evidence.

### Database evidence and limits

Cleanup subsequently read held1 successfully. API was terminated04:22:07.540522Z;
host Docker stop command was issued04:22:07.668801Z. Thus cleanup stopping the DB
does not explain the earlier connection exception. Post-run inspect shows no OOM
or restart and normal final stop. PG backend1235 logged authentication timeout
04:22:07.580Z,but no connection identifier links it to the failed verifier call.
Different host/Engine/DB wall clocks do not establish exact cross-domain elapsed
time. This incident is distinct from114800's separately observed clock-domain
discontinuity;neither proves the other's cause.

## Minimal diagnostic changes

- Client persists start/error/read events with the same trace,PID,wall/monotonic
  time,method and route. No credentials/headers/body in diagnostic records.
  Original errors still raise;no automatic replay or timeout extension.
- Test ASGI wrapper records send start/return/exception and observed disconnect,
  including client port. These remain application-interface events,not wire
  delivery acknowledgement;the old routing/auth/response behavior is unchanged.
- Original STOP wait,on transport failure only,performs separately identified
  read-only detail/operation queries. Their business observations do not replace
  the failed request or make the gate pass.
- Original lease-expiry check records process/instance,connect start/return,
  backendPID,query start/end and DB time/lease. On first exception it collects
  only that instance's Docker state/logs/pg_isready,then rethrows. No DB retry,
  state mutation,clock setting or lease change.

Nineteen related unit tests passed,including a deterministic lost-response test
that checks preserved trace/original exception,one request only,and credential
redaction. Production API/agent/Worker/container/migrations are unchanged from
the independently passed restart17 snapshot. Frozen100-file manifest is private
and copied into actual execution evidence by stage_tester;final execution and
applicability findings belong in its independent report.

## Final execution

[Independent report](M3S_DIAGNOSTIC_STAGE_TESTER.md):root
`sh scripts/verify_service.sh` exited0,core125310-61012d63=14/0/0 and
queue125623-a37158bb=6/0/0. No automatic retry;100 frozen files unchanged.
751 client requests/read events,zero client errors;2012 ASGI sends returned
without exception/disconnect;88 lease connects/queries succeeded and natural
expiry was reached. Both old faults were **not reproduced;root cause unknown**.
No claim of a transport/DB reliability repair. The new normal STOP completed
and released before its blocked Job claim;it does not retroactively complete
the old STOP. Current20 plus applicable independent17 support bounded restart
closure as recorded in [acceptance](M3S_RESTART_ACCEPTANCE.md),not whole M3S.
