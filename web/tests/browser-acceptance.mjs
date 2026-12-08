// Real installed Chrome, real Vue page/API. No Playwright trace, HAR, video or credential logs.
import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import path from 'node:path'
import crypto from 'node:crypto'
const config = JSON.parse(await fs.readFile(process.argv[2], 'utf8'))
const folder = config.evidence, secrets = Object.values(config.credentials)
const redact = value => secrets.reduce((s, token) => s.split(token).join('<redacted>'), String(value))
const result = { status: 'RUNNING', operations: [], assertions: [], network: [], console_errors: [], fixture_actions: [] }
const stamp = () => new Date().toISOString()
const save = () => fs.writeFile(path.join(folder, 'browser-results.json'), redact(JSON.stringify(result, null, 2)))
async function record(operation, evidence = {}) { result.operations.push({ at: stamp(), operation, ...evidence }); await save() }
async function check(name, work) { await work(); result.assertions.push({ name, status: 'PASSED', at: stamp() }); await save() }
let fixtureIndex = 0
async function fixture(action, args = {}) {
  const id = String(++fixtureIndex).padStart(3, '0')
  await fs.writeFile(path.join(config.ipc, id + '.request.json'), JSON.stringify({ action, args }))
  const until = Date.now() + 60000
  while (Date.now() < until) {
    try {
      const value = JSON.parse(await fs.readFile(path.join(config.ipc, id + '.response.json'), 'utf8'))
      if (value.error) throw new Error('Fixture failed: ' + value.error)
      result.fixture_actions.push({ action, args, response: value, at: stamp() }); await save(); return value
    } catch (error) { if (error.code !== 'ENOENT') throw error }
    await new Promise(r => setTimeout(r, 80))
  }
  throw new Error('Fixture response deadline: ' + action)
}
let browser, page
const sleep = ms => new Promise(r => setTimeout(r, ms))
async function waitFor(work, message, timeout = 20000) {
  const until = Date.now() + timeout
  while (Date.now() < until) { if (await work()) return; await sleep(100) }
  throw new Error(message)
}
const by = id => page.getByTestId(id)
async function text(id) { return (await by(id).textContent())?.trim() || '' }
async function screenshot(name) { await page.screenshot({ path: path.join(folder, name + '.png'), fullPage: true, mask: [by('credential')] }) }
async function login(role, credentialName) {
  await by('login-mode').selectOption(role)
  await by('credential').fill(config.credentials[credentialName])
  await by('connect').click()
  await record('Enter runtime credential [redacted] and connect', { view: role, identity: credentialName })
}
async function logout() { await by('logout').click(); await by('login-form').waitFor(); await record('Exit; clear current identity/view data') }
async function submit() {
  const response = page.waitForResponse(r => r.request().method() === 'POST' && new URL(r.url()).pathname === '/api/jobs')
  await by('submit-job').click(); const actual = await response
  assert.equal(actual.status(), 201); const value = await actual.json()
  await record('Submit statistics/v1 through page', { job_id: value.id }); return value.id
}
async function status(value) { await waitFor(async () => await text('job-status') === value, 'Task status did not become ' + value) }
async function readCurrentLogs(job) { await waitFor(async () => await by('log-identity').count() && (await text('log-identity')).includes(job) && (await text('log-identity')).includes('complete'), 'Current owner complete log not observed') }
try {
  browser = await chromium.launch({ channel: 'chrome', headless: process.env.UI_HEADED !== '1' })
  result.browser = { name: 'installed Google Chrome', version: browser.version(), headless: process.env.UI_HEADED !== '1', tracing: false, har: false, video: false }
  const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1260, height: 960 } })
  page = await context.newPage(); page.setDefaultTimeout(15000)
  page.on('pageerror', e => result.console_errors.push(redact(e.message)))
  let navigations = 0
  page.on('framenavigated', frame => { if (frame === page.mainFrame()) navigations++ })
  page.on('response', async response => {
    const url = response.url()
    if (secrets.some(secret => url.includes(secret))) { result.console_errors.push('Credential appeared in URL'); return }
    if (new URL(url).pathname.startsWith('/api/')) {
      const entry = { at: stamp(), method: response.request().method(), route: new URL(url).pathname, status: response.status() }
      try {
        if (entry.status === 200 && /\/admin\//.test(entry.route)) {
          const body = await response.json(); entry.observed_at = body.observed_at; entry.reason = body.reason; entry.job_status = body.job_status
        }
      } catch {}
      result.network.push(entry)
    }
  })
  await page.goto(config.url)
  await record('Open built Vue UI in isolated real Chrome context', { url: config.url })
  await login('user', 'A')
  await by('empty-list').waitFor()
  const first = await submit()
  await by('job-' + first).waitFor()
  await fixture('execute-first', { job_id: first })
  await status('SUCCEEDED'); await readCurrentLogs(first)
  await check('A page submit → automatic list/detail/log terminal polling without refresh', async () => {
    assert.equal(await text('selected-id'), first); assert.equal(navigations, 1)
    assert.ok((await text('job-list')).includes(first))
  })
  const downloaded = {}
  for (const extension of ['json', 'csv']) {
    const event = page.waitForEvent('download'); await by('download-' + extension).click(); const download = await event
    assert.equal(download.suggestedFilename(), 'summary.' + extension)
    const filename = 'A-summary.' + extension; await download.saveAs(path.join(folder, filename))
    downloaded[extension] = await fs.readFile(path.join(folder, filename))
    await record('Download owner artifact through page', { file: filename, sha256: crypto.createHash('sha256').update(downloaded[extension]).digest('hex') })
  }
  await check('Both page-downloaded artifacts match fixed synthetic expectation', async () => {
    assert.deepEqual(JSON.parse(downloaded.json), { groups: [{ group: 'owner-a-only', count: 2, mean: 3, min: 2, max: 4 }] })
    assert.equal(downloaded.csv.toString(), 'group,count,mean,min,max\nowner-a-only,2,3.0,2.0,4.0\n')
  })
  await screenshot('01-A-success-downloads')
  // Hold a genuine upstream A log response, then return it after identity switching.
  let releaseLate, heldResolve
  const held = new Promise(r => { heldResolve = r }), release = new Promise(r => { releaseLate = r })
  const pattern = '**/api/jobs/' + first + '/logs'
  await page.route(pattern, async route => { const response = await route.fetch(); heldResolve(); await release; try { await route.fulfill({ response }) } catch {} })
  await held; await logout()
  await check('Exit clears list/detail/log data before the next identity', async () => {
    assert.equal(await by('detail-panel').count(), 0); assert.equal(await by('log-text').count(), 0); assert.equal(await by('job-list').count(), 0)
  })
  await login('user', 'B'); await by('job-' + config.b_job).waitFor()
  await by('job-' + config.b_job).click(); await status('SUCCEEDED'); await readCurrentLogs(config.b_job)
  releaseLate(); await page.unroute(pattern); await sleep(2300)
  await check('Same browser A→B rejects late A response; list/detail/log belong to B', async () => {
    assert.equal(await by('job-' + first).count(), 0)
    assert.equal(await text('selected-id'), config.b_job); assert.ok((await text('log-identity')).includes(config.b_job))
    assert.ok(!(await page.locator('body').innerText()).includes(first))
  })
  await screenshot('02-B-isolated-after-late-A')
  let faulted = false
  await page.route('**/api/jobs', async route => {
    if (route.request().method() === 'GET' && !faulted) { faulted = true; await route.fulfill({ status: 503, contentType: 'text/html', body: '<html>synthetic browser proxy failure</html>' }) }
    else await route.continue()
  })
  await by('list-error').waitFor()
  await check('Failed poll displays HTTP error/request time and retained last-success time', async () => {
    assert.match(await text('list-error'), /HTTP 503/); assert.match(await text('list-updated'), /最近成功接收/)
  })
  await screenshot('03-explicit-poll-error')
  await page.unroute('**/api/jobs'); await waitFor(async () => await by('list-error').count() === 0, 'Polling did not recover')
  await logout(); await fixture('prepare-cancel'); await login('user', 'A')
  await by('job-list').waitFor(); const cancelled = await submit()
  await fixture('start-paused-worker', { job_id: cancelled }); await status('RUNNING')
  await by('cancel-job').click(); await status('CANCEL_REQUESTED')
  await check('Page cancellation202 shows server CANCEL_REQUESTED before confirmed exit', async () => {
    assert.match(await text('operation-result'), /CANCEL_REQUESTED/)
    assert.ok(await by('cancel-job').isDisabled())
  })
  await screenshot('04-cancel-requested')
  await fixture('resume-cancel-worker'); await status('CANCELLED')
  await record('Continue polling to confirmed CANCELLED, no manual refresh', { job_id: cancelled })
  await logout(); const retry = await fixture('prepare-retry'); await login('user', 'A')
  await by('job-' + retry.job_id).waitFor(); await by('job-' + retry.job_id).click(); await status('FAILED')
  await by('retry-job').waitFor()
  const retryResponse = page.waitForResponse(r => r.request().method() === 'POST' && new URL(r.url()).pathname.endsWith('/retry'))
  await by('retry-job').click(); assert.equal((await retryResponse).status(), 200)
  await record('Explicit eligible manual retry through page', { job_id: retry.job_id })
  await fixture('execute-retry', { job_id: retry.job_id }); await status('SUCCEEDED')
  await waitFor(async () => (await by('detail-panel').innerText()).includes('执行 2'), 'Second attempt history not observed')
  await check('Page offers only eligible owner manual retry and observes second attempt success', async () => {
    assert.ok((await by('detail-panel').innerText()).includes('执行 2'))
    assert.equal(await by('retry-job').count(), 0)
  })
  await screenshot('05-manual-retry-success')
  await logout(); const capacity = await fixture('prepare-capacity'); await login('reader', 'reader')
  await by('queue-job-input').fill(capacity.waiting_job); await by('inspect-queue').click()
  await waitFor(async () => (await text('queue-reason')).includes('NODE_CAPACITY'), 'Capacity reason not observed')
  await check('Read-only page sees exact full reservation and actual NODE_CAPACITY', async () => {
    assert.equal(await text('cpu-reservation'), '2 / 2'); assert.equal(await text('memory-reservation'), '1024 / 1024')
    assert.equal(await text('queue-job-status'), 'QUEUED')
  })
  await screenshot('06-readonly-capacity-full')
  await fixture('advance-capacity')
  await waitFor(async () => (await text('queue-reason')).includes('NOT_QUEUED') && (await text('queue-job-status')) === 'SUCCEEDED' && (await text('cpu-reservation')) === '0 / 2', 'Reader did not observe post-claim actual state')
  await check('Reader updates to NOT_QUEUED / actual SUCCEEDED with independent response timestamps', async () => {
    assert.match(await text('queue-reason'), /已离开队列/)
    assert.equal(await text('cpu-reservation'), '0 / 2')
    const nodeTime = (await text('nodes-observed')).replace('节点观测时间：', '')
    const reasonTime = (await text('reason-observed')).replace('原因观测时间：', '')
    assert.ok(result.network.some(n => n.route === '/api/admin/nodes' && n.observed_at === nodeTime))
    assert.ok(result.network.some(n => n.route.endsWith('/queue-reason') && n.observed_at === reasonTime))
  })
  await screenshot('07-readonly-after-real-claim')
  await check('No credential persistence, URL/build/evidence credentials or unneeded user polling in reader view', async () => {
    const storage = await context.storageState(); assert.equal(storage.cookies.length, 0); assert.equal(storage.origins.length, 0)
    assert.ok(!secrets.some(secret => page.url().includes(secret)))
    assert.equal(result.console_errors.length, 0)
    const readerStart = result.operations.findLast(o => o.operation.includes('connect') && o.view === 'reader').at
    assert.ok(!result.network.some(n => n.at > readerStart && n.route.startsWith('/api/jobs')))
    for (const name of await fs.readdir(path.join(config.root, 'web/dist/assets'))) {
      const content = await fs.readFile(path.join(config.root, 'web/dist/assets', name))
      assert.ok(!secrets.some(secret => content.includes(Buffer.from(secret))))
    }
  })
  result.jobs = { submitted_A: first, fixture_B: config.b_job, cancelled, retried: retry.job_id, capacity_waiting: capacity.waiting_job }
  await logout(); assert.equal(navigations, 1)
  result.status = 'PASSED'; result.ended = stamp(); await save()
} catch (error) {
  result.status = 'FAILED'; result.failure = { type: error.name, message: redact(error.message), stack: redact(error.stack) }
  if (page) try { await screenshot('failure') } catch {}
  await save(); process.exitCode = 1
} finally { if (browser) await browser.close() }
