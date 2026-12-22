"""Pure Service projections: durable intent/history are distinct from fresh evidence."""


def stable_chain(service):
    """Promote a proven revision once, including a fresh START after a failed switch."""
    target = service['revision_id']
    last = service['last_stable_revision']
    previous = service['previous_stable_revision'] if target == last else last
    return target, previous


def observation_current(runtime, generation, now):
    received = runtime.get('observation_at')
    sample = runtime.get('observation') or {}
    return bool(received and 0 <= (now - received).total_seconds() <= 15
                and runtime['lease_until'] > now and sample.get('generation') == generation
                and sample.get('lease_epoch', 0) == runtime.get('lease_epoch', 0))


def next_health(runtime, generation, now, state, outcome):
    """An expired observation breaks the streak even when the lease stays live."""
    current = observation_current(runtime, generation, now)
    good = state == 'RUNNING' and outcome == 'HTTP_OK'
    bad = state == 'RUNNING' and outcome in ('HTTP_STATUS_FAILED', 'HTTP_TIMEOUT', 'INVALID_RESPONSE')
    successes = (runtime['successes'] if current else 0) + 1 if good else 0
    failures = (runtime['failures'] if current else 0) + 1 if bad else 0
    health = runtime['health'] if current else 'UNKNOWN'
    if state != 'RUNNING' or outcome == 'UNKNOWN':
        health = 'UNKNOWN'
    elif successes >= 2:
        health = 'HEALTHY'
    elif failures >= 2:
        health = 'UNHEALTHY'
    elif health not in ('HEALTHY', 'UNHEALTHY'):
        health = 'PROBING'
    return health, successes, failures


def stamp(value):
    return value.isoformat() if hasattr(value, 'isoformat') else value


def operation_view(row, runtime, now):
    effective = row['state']
    if effective == 'RUNNING' and (not runtime or runtime['lease_until'] <= now):
        effective = 'UNKNOWN'
    return dict(id=str(row['id']), type=row['kind'], desired_generation=row['generation'],
                revision_id=str(row['revision_id']), state=row['state'], effective_state=effective,
                reason=row['reason'], accepted_at=stamp(row['accepted_at']),
                claimed_at=stamp(row['claimed_at']), completed_at=stamp(row['completed_at']),
                phase=row.get('phase'),launch_claimed_at=stamp(row.get('launch_claimed_at')),
                superseded_by=str(row['superseded_by']) if row['superseded_by'] else None)


def representation(service, runtime, operation, now):
    proof = service['cleanup']
    confirmed = proof and proof['generation'] == service['generation'] and service['desired'] in ('STOPPED','DELETED')
    observation = (runtime or {}).get('observation') or {}
    container = observation.get('container', {})
    probe = observation.get('probe', {})
    received = (runtime or {}).get('observation_at')
    stale = bool(runtime and not observation_current(runtime, service['generation'], now))
    health = (runtime or {}).get('health', 'NOT_CHECKED')
    current_health = 'NOT_CHECKED' if confirmed else ('UNKNOWN' if stale else health)
    reason = 'NOT_READY'
    serving = False
    pending_without_runtime = bool(operation['state']=='PENDING' and (not runtime or not runtime['held']))
    cleaning_update = bool(operation.get('kind') in ('UPDATE','ROLLBACK') and operation.get('phase')=='CLEANING_OLD'
                           and operation['state'] in ('PENDING','RUNNING') and runtime
                           and runtime['held'] and runtime['lease_until']>now)
    if confirmed:
        effective = service['desired']
        stale = False
        reason = 'CLEANUP_CONFIRMED'
    elif pending_without_runtime or not runtime:
        effective = 'PENDING'
        current_health = 'NOT_CHECKED'
        stale = False
    elif cleaning_update:
        effective = 'STARTING'
        current_health = 'UNKNOWN'
        reason = 'REVISION_SWITCH_IN_PROGRESS'
    elif stale or container.get('state') == 'UNKNOWN':
        effective = 'UNKNOWN'
        current_health = 'UNKNOWN'
        reason = 'OBSERVATION_UNAVAILABLE'
    elif service['desired'] != 'RUNNING':
        effective = 'STOPPING' if service['desired'] == 'STOPPED' else 'DELETING'
    elif container.get('state') == 'EXITED':
        effective = 'EXITED'
        current_health = 'UNKNOWN'
        reason = 'CONTAINER_EXITED'
    elif operation['state'] in ('FAILED','UNKNOWN'):
        effective = 'NOT_READY'
        reason = 'DEPLOYMENT_FAILED_REQUIRES_STOP'
    elif operation['state'] in ('PENDING','RUNNING'):
        effective = 'STARTING'
    else:
        effective = health if health in ('HEALTHY','UNHEALTHY') else 'STARTING'
        serving = bool(service['route_enabled'] and health == 'HEALTHY' and runtime['successes'] >= 2
                       and probe.get('outcome') == 'HTTP_OK')
        reason = 'READY' if serving else 'HEALTH_WINDOW_NOT_MET'
    return dict(id=str(service['id']),project_id=service['project_id'],target=service['target'],
        desired=dict(state=service['desired'],revision_id=str(service['revision_id']),
                     generation=service['generation'],updated_at=stamp(service['updated_at'])),
        observed=dict(container_state=container.get('state','NOT_OBSERVED'),revision_id=str(runtime['revision_id']) if runtime else None,
                      generation=observation.get('generation'),exit_code=container.get('exit_code'),
                      sampled_at=container.get('sampled_at'),received_at=stamp(received)),
        health=dict(reported_state=health,state=current_health,last_outcome=probe.get('outcome','NOT_CHECKED'),
                    http_status=probe.get('http_status'),reason=probe.get('reason'),checked_at=probe.get('checked_at'),
                    received_at=stamp(received),consecutive_successes=(runtime or {}).get('successes',0),
                    consecutive_failures=(runtime or {}).get('failures',0)),effective_state=effective,stale=stale,
        last_stable_revision_id=str(service['last_stable_revision']) if service['last_stable_revision'] else None,
        previous_stable_revision_id=str(service['previous_stable_revision']) if service['previous_stable_revision'] else None,
        current_operation_id=str(service['current_operation']),serving=dict(enabled=serving,reason=reason),cleanup=proof,
        reservation=dict(held=bool(runtime and runtime['held']),cpu=runtime['cpu'] if runtime and runtime['held'] else 0,
                         memory_mb=runtime['memory_mb'] if runtime and runtime['held'] else 0),snapshot_at=stamp(now))
