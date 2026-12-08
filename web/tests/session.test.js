import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createSession, initialState } from '../src/session.js'
const response = (data, status = 200) => ({ ok: status < 400, status, json: async () => data })
const turn = () => new Promise(resolve => setImmediate(resolve))
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }

test('an uncancellable late identity response cannot restore old data; queue stays serial', async () => {
  const state = initialState(), old = deferred(), calls = []
  let active = 0, peak = 0
  const session = createSession(state, { interval: 10000, fetchImpl: async (path, options) => {
    calls.push({ path, auth: options.headers.Authorization }); active++; peak = Math.max(peak, active)
    const result = options.headers.Authorization.endsWith('identity-A') ? await old.promise : response({ jobs: [{ id: 'B' }] })
    active--; return result
  } })
  session.connect('user', 'identity-A'); await turn()
  session.connect('user', 'identity-B')
  assert.equal(state.list.data, null); old.resolve(response({ jobs: [{ id: 'A' }] }))
  await turn(); await session.settled()
  assert.deepEqual(state.list.data, { jobs: [{ id: 'B' }] }); assert.equal(peak, 1)
  assert.equal(calls.at(-1).auth, 'Bearer identity-B')
  assert.ok(!JSON.stringify(state).includes('identity-')); session.logout()
})

test('late selected-task detail cannot refill a new selection or logout', async () => {
  const state = initialState(), old = deferred()
  const session = createSession(state, { interval: 10000, fetchImpl: async path => {
    if (path === '/api/jobs') return response({ jobs: [] })
    if (path === '/api/jobs/A') return old.promise
    return response({ id: 'B', job_id: 'B', attempts: [] })
  } })
  session.connect('user', 'secret'); await session.settled(); session.select('A'); await turn()
  session.select('B'); assert.equal(state.detail.data, null)
  old.resolve(response({ id: 'A' })); await turn(); await session.settled()
  assert.equal(state.detail.data.id, 'B'); session.logout()
  assert.equal(state.detail.data, null); assert.equal(state.logs.data, null); assert.equal(state.connected, false)
})

test('slow polling does not overlap; failures retain last successful data and independent times', async () => {
  const state = initialState(), slow = deferred(); let requests = 0, fail = false
  const session = createSession(state, { interval: 5, fetchImpl: async path => {
    requests++
    if (requests === 1) return slow.promise
    if (path === '/api/admin/nodes') return fail ? response({ detail: 'synthetic outage' }, 503) : response({ observed_at: 'NODE-TIME', nodes: [] })
    return response({ observed_at: 'REASON-TIME', reason: 'ELIGIBLE' })
  } })
  session.connect('reader', 'secret'); await new Promise(r => setTimeout(r, 30)); assert.equal(requests, 1)
  slow.resolve(response({ observed_at: 'NODE-TIME', nodes: [] })); await session.settled()
  const successful = state.nodes.lastSuccess; fail = true; session.select('known-job'); await session.settled()
  assert.match(state.nodes.error, /HTTP 503/); assert.equal(state.nodes.lastSuccess, successful)
  assert.equal(state.nodes.data.observed_at, 'NODE-TIME'); assert.equal(state.reason.data.observed_at, 'REASON-TIME')
  assert.ok(state.nodes.lastAttempt); session.logout()
})

test('non-JSON proxy failure retains its HTTP status and request time', async () => {
  const state = initialState()
  const session = createSession(state, { interval: 10000, fetchImpl: async () => ({
    ok: false, status: 502, json: async () => { throw new SyntaxError('Unexpected token <') }
  }) })
  session.connect('user', 'secret'); await session.settled()
  try {
    assert.match(state.list.error, /^HTTP 502:/)
    assert.ok(state.list.lastAttempt); assert.equal(state.list.lastSuccess, null)
  } finally { session.logout() }
})

test('Service polling keeps failed operation, healthy observation and closed entry distinct', async () => {
  const state = initialState(), paths = []
  const session = createSession(state, { interval: 10000, fetchImpl: async path => {
    paths.push(path)
    if (path === '/api/services') return response({ services: [{ id: 'second' }, { id: 'first' }] })
    if (path.endsWith('/operations')) return response({ operations: [{ id: 'rollback', type: 'ROLLBACK', state: 'FAILED' }] })
    if (path.endsWith('/logs')) return response({ service_id: 'service', runtime_id: 'runtime', text: 'current' })
    if (path.endsWith('/http')) return response({ detail: { code: 'SERVICE_NOT_READY' } }, 503)
    return response({ id: 'service', desired: { version: 'v1' }, stable_revisions: { last: { version: 'v2' } }, health: { state: 'HEALTHY' }, serving: { enabled: false } })
  } })
  try {
    session.connect('services', 'secret'); await session.settled(); session.select('service'); await session.settled()
    assert.deepEqual(state.list.data.services.map(x => x.id), ['second', 'first'])
    assert.equal(state.detail.data.health.state, 'HEALTHY'); assert.equal(state.detail.data.serving.enabled, false)
    assert.equal(state.history.data.operations[0].state, 'FAILED')
    assert.ok(!paths.some(p => p.endsWith('/http') || p.includes('/jobs') || p.includes('?')))
    await session.serviceEntry(); assert.match(state.entry.error, /503/)
    assert.equal(state.history.data.operations[0].state, 'FAILED')
  } finally { session.logout() }
})

test('uncancellable late Service detail cannot cross identity or refill entry/logs', async () => {
  const state = initialState(), old = deferred()
  const session = createSession(state, { interval: 10000, fetchImpl: async (path, options) => {
    if (path === '/api/services') return response({ services: [] })
    if (options.headers.Authorization.endsWith('identity-A') && path === '/api/services/A') return old.promise
    return response({ id: 'B', service_id: 'B', operations: [], text: 'B-only' })
  } })
  try {
    session.connect('services', 'identity-A'); await session.settled(); session.select('A'); await turn()
    session.connect('services', 'identity-B'); assert.equal(state.detail.data, null); assert.equal(state.entry.data, null)
    old.resolve(response({ id: 'A', text: 'A-private' })); await turn(); await session.settled()
    assert.equal(state.detail.data, null); assert.equal(state.logs.data, null)
    session.select('B'); await session.settled(); assert.equal(state.detail.data.id, 'B')
    assert.ok(!JSON.stringify(state).includes('A-private'))
  } finally { session.logout() }
})

test('uncertain Service mutation only replays its original key/body on explicit action', async () => {
  const state = initialState(), posts = []; let fail = true
  const session = createSession(state, { interval: 10000, fetchImpl: async (path, options) => {
    if (options.method === 'POST') {
      posts.push({ path, key: options.headers['Idempotency-Key'], body: JSON.parse(options.body) })
      if (fail) { fail = false; throw new TypeError('connection lost') }
      return response({ service_id: 'created', operation_id: 'deploy-op', applied: true }, 202)
    }
    return response(path.endsWith('/operations') ? { operations: [] } : { services: [] })
  } })
  try {
    session.connect('services', 'private-token'); await session.settled()
    const body = { configuration: { message: 'service-a' } }
    await session.serviceAction('deploy', body); assert.ok(state.serviceRequest)
    body.configuration.message = 'changed-form'; await session.replayService()
    assert.equal(posts.length, 2); assert.deepEqual(posts[1], posts[0]); assert.equal(state.serviceRequest, null)
    assert.equal(state.selectedId, 'created'); assert.ok(!JSON.stringify(state).includes('private-token'))
  } finally { session.logout() }
})
