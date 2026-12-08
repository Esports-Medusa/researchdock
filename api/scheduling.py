"""Existing local admission gates shared by claim and read-only explanations."""


def reservations(conn, node_id, user_id=None):
    job = conn.execute("SELECT COALESCE(sum(a.cpu),0),COALESCE(sum(a.memory_mb),0),"
                        "count(*) FILTER (WHERE j.user_id=%s) FROM researchdock.attempts a "
                        "JOIN researchdock.jobs j ON j.id=a.job_id WHERE a.state IN ('RUNNING','UNKNOWN') "
                        "AND a.node_id=%s", (user_id, node_id)).fetchone()
    service = conn.execute("SELECT COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) "
                           "FROM researchdock.service_runtimes WHERE held AND node_id=%s", (node_id,)).fetchone()
    return job[0] + service[0], job[1] + service[1], job[2]


def admission_reason(request, node, used):
    cpu, memory, user_limit = node
    if used[0] + request['cpu'] > cpu or used[1] + request['memory_mb'] > memory:
        return 'NODE_CAPACITY'
    if used[2] >= user_limit:
        return 'USER_LIMIT'
    return 'ELIGIBLE'
