// Credentials remain in this closure, never in reactive state or persistent storage.
export const newSlot = () => ({ data: null, error: null, lastSuccess: null, lastAttempt: null })
export function initialState() {
  return { connected: false, mode: 'user', selectedId: '', busy: false,
    list: newSlot(), detail: newSlot(), logs: newSlot(), history: newSlot(),
    nodes: newSlot(), reason: newSlot(), operation: newSlot(), entry: newSlot(), serviceRequest: null }
}
export function createSession(state, { fetchImpl = globalThis.fetch, interval = 1000, clock = () => new Date().toISOString() } = {}) {
  let token = '', epoch = 0, controller, timer, chain = Promise.resolve(), pendingSubmit = null, pendingService = null
  const current = e => e === epoch && state.connected
  function invalidate() {
    epoch++; clearTimeout(timer); controller?.abort()
    return epoch
  }
  function clear(names) { for (const name of names) state[name] = newSlot() }
  function enqueue(e, work) {
    const next = chain.then(() => current(e) ? work() : undefined)
    chain = next.catch(() => {})
    return next
  }
  async function request(e, path, options = {}, binary = false) {
    if (!current(e)) throw new Error('obsolete request')
    controller = new AbortController()
    const owned = controller
    const timeout = setTimeout(() => owned.abort(new Error('请求超时（10 秒）')), 10000)
    try {
      const response = await fetchImpl('/api' + path, { ...options, signal: owned.signal,
        cache: 'no-store', headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json', ...options.headers } })
      let value
      if (binary && response.ok) value = await response.blob()
      else {
        try { value = await response.json() }
        catch { throw new Error(`HTTP ${response.status}: 响应不是 JSON（可能为代理错误）`) }
      }
      if (!current(e)) throw new Error('obsolete response')
      if (!response.ok) {
        const error = new Error(`HTTP ${response.status}: ${typeof value.detail === 'string' ? value.detail : JSON.stringify(value.detail)}`)
        error.httpStatus = response.status
        throw error
      }
      return value
    } finally { clearTimeout(timeout) }
  }
  async function read(e, slot, path) {
    if (!current(e)) return
    state[slot].lastAttempt = clock()
    try {
      const value = await request(e, path)
      if (current(e)) Object.assign(state[slot], { data: value, error: null, lastSuccess: clock() })
    } catch (error) {
      if (current(e)) state[slot].error = error.message
    }
  }
  async function refresh(e) {
    if (state.mode === 'user') {
      await read(e, 'list', '/jobs') // Preserve server order; no query parameters.
      const id = state.selectedId
      if (id && current(e)) {
        await read(e, 'detail', '/jobs/' + encodeURIComponent(id))
        if (current(e)) await read(e, 'logs', '/jobs/' + encodeURIComponent(id) + '/logs')
        if (current(e)) await read(e, 'history', '/jobs/' + encodeURIComponent(id) + '/attempts')
      }
    } else if (state.mode === 'services') {
      await read(e, 'list', '/services')
      const id = state.selectedId
      if (id && current(e)) {
        await read(e, 'detail', '/services/' + encodeURIComponent(id))
        if (current(e)) await read(e, 'logs', '/services/' + encodeURIComponent(id) + '/logs')
        if (current(e)) await read(e, 'history', '/services/' + encodeURIComponent(id) + '/operations')
      }
    } else {
      await read(e, 'nodes', '/admin/nodes')
      const id = state.selectedId
      if (id && current(e)) await read(e, 'reason', '/admin/jobs/' + encodeURIComponent(id) + '/queue-reason')
    }
  }
  function poll(e) {
    if (!current(e)) return
    enqueue(e, () => refresh(e)).finally(() => {
      if (current(e)) timer = setTimeout(() => poll(e), interval)
    })
  }
  function logout() {
    invalidate(); token = ''; pendingSubmit = null; pendingService = null
    Object.assign(state, initialState())
  }
  function connect(mode, credential) {
    logout(); token = credential.trim(); state.mode = mode; state.connected = true
    poll(epoch)
  }
  function select(id) {
    if (state.busy) return
    const e = invalidate()
    state.selectedId = id.trim()
    clear(['detail', 'logs', 'history', 'reason', 'operation', 'entry'])
    poll(e)
  }
  function action(work) {
    if (state.busy || !state.connected) return Promise.resolve()
    const e = invalidate(); state.busy = true; state.operation = newSlot(); state.operation.lastAttempt = clock()
    return enqueue(e, async () => {
      try {
        const value = await work(e)
        if (current(e)) Object.assign(state.operation, { data: value, lastSuccess: clock() })
      } catch (error) {
        if (current(e)) state.operation.error = error.message
      } finally {
        if (current(e)) { state.busy = false; poll(e) }
      }
    })
  }
  function submit(body) {
    // An uncertain response keeps its key/body for an explicit user replay, never automatic execution retry.
    pendingSubmit ||= { key: globalThis.crypto.randomUUID(), body: JSON.parse(JSON.stringify(body)) }
    return action(async e => {
      const value = await request(e, '/jobs', { method: 'POST', headers: { 'Idempotency-Key': pendingSubmit.key }, body: JSON.stringify(pendingSubmit.body) })
      if (current(e)) {
        pendingSubmit = null; state.selectedId = value.id
        clear(['detail', 'logs', 'history']); state.detail.data = value; state.detail.lastSuccess = clock()
      }
      return value
    })
  }
  function cancel() {
    const id = state.selectedId
    return action(async e => {
      const value = await request(e, '/jobs/' + encodeURIComponent(id) + '/cancel', { method: 'POST', body: '{}' })
      if (current(e) && state.detail.data) state.detail.data.status = value.status // 202 is CANCEL_REQUESTED, not assumed cancellation.
      return value
    })
  }
  function retry(previous) {
    const id = state.selectedId
    return action(async e => {
      const value = await request(e, '/jobs/' + encodeURIComponent(id) + '/retry', {
        method: 'POST', body: JSON.stringify({ previous_attempt_id: previous }) })
      if (current(e) && state.detail.data) state.detail.data.status = value.status
      return value
    })
  }
  function download(filename) {
    const id = state.selectedId
    return action(async e => {
      const blob = await request(e, '/jobs/' + encodeURIComponent(id) + '/artifacts/' + filename, {}, true)
      if (current(e)) {
        const url = URL.createObjectURL(blob), anchor = document.createElement('a')
        anchor.href = url; anchor.download = filename; anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 1000)
      }
      return { downloaded: filename, job_id: id }
    })
  }
  function executeService(descriptor) {
    return action(async e => {
      try {
        const value = await request(e, descriptor.path, { method: 'POST',
          headers: { 'Idempotency-Key': descriptor.key }, body: JSON.stringify(descriptor.body) })
        if (current(e)) {
          pendingService = null; state.serviceRequest = null; state.selectedId = value.service_id
          clear(['detail', 'logs', 'history', 'entry'])
        }
        // Acceptance is intent only. Detail/operation polling establishes readiness or cleanup.
        return { ...value, action: descriptor.kind }
      } catch (error) {
        if (current(e) && error.httpStatus >= 400 && error.httpStatus < 500) {
          pendingService = null; state.serviceRequest = null
        }
        throw error
      }
    })
  }
  function serviceAction(kind, body = {}) {
    if (!state.connected || state.mode !== 'services' || state.busy) return Promise.resolve()
    if (pendingService) return action(async () => { throw new Error('存在待确认请求，请先重发同一请求') })
    const id = state.selectedId
    const descriptor = { kind, service_id: kind === 'deploy' ? null : id,
      path: kind === 'deploy' ? '/services' : '/services/' + encodeURIComponent(id) + '/' + kind,
      key: globalThis.crypto.randomUUID(), body: JSON.parse(JSON.stringify(body)) }
    pendingService = descriptor; state.serviceRequest = { action: kind, service_id: descriptor.service_id }
    return executeService(descriptor)
  }
  function replayService() { return pendingService ? executeService(pendingService) : Promise.resolve() }
  function serviceEntry() {
    const id = state.selectedId
    return action(async e => {
      state.entry.lastAttempt = clock()
      try {
        const value = await request(e, '/services/' + encodeURIComponent(id) + '/http')
        if (current(e)) Object.assign(state.entry, { data: value, error: null, lastSuccess: clock() })
        return { entry_read_for: id }
      } catch (error) { if (current(e)) state.entry.error = error.message; throw error }
    })
  }
  return { connect, logout, select, submit, cancel, retry, download, serviceAction, replayService, serviceEntry, settled: () => chain }
}
