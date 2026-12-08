// Real installed Chrome, real Vue page/API. No Playwright trace, HAR, video or credential logs.
import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import path from 'node:path'
import crypto from 'node:crypto'
import os from 'node:os'
const config = JSON.parse(await fs.readFile(process.argv[2], 'utf8'))
const folder = config.evidence, secrets = Object.values(config.credentials)
const redact = value => [...secrets, config.root, os.homedir()].reduce((s, token) => s.split(token).join('<redacted>'), String(value))
const result = { status: 'RUNNING', operations: [], assertions: [], network: [], console_errors: [], fixture_actions: [] }
const stamp = () => new Date().toISOString()
const save = () => fs.writeFile(path.join(folder, 'demo-browser-results.json'), redact(JSON.stringify(result, null, 2)))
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
  const headless = process.env.UI_HEADED === '0'
  browser = await chromium.launch({ channel: 'chrome', headless })
  result.browser = { name: 'installed Google Chrome', version: browser.version(), headless, tracing: false, har: false, video: false }
  const context = await browser.newContext({ acceptDownloads: true, viewport: { width: 1260, height: 960 } })
  page = await context.newPage(); page.setDefaultTimeout(15000)
  await page.addInitScript(() => {
    window.demoStates = []
    document.addEventListener('DOMContentLoaded', () => {
      let previous = ''
      new MutationObserver(() => {
        const get = id => document.querySelector(`[data-testid="${id}"]`)?.textContent?.trim() || ''
        const state = { job_id: get('selected-id'), status: get('job-status'), reason: get('queue-reason'), queue_status: get('queue-job-status') }
        const key = JSON.stringify(state)
        if (key !== previous) { previous = key; window.demoStates.push({ at: new Date().toISOString(), ...state }) }
      }).observe(document.body, { childList: true, subtree: true, characterData: true })
    })
  })
  let navigations = 0
  page.on('framenavigated', frame => { if (frame === page.mainFrame()) navigations++ })
  page.on('pageerror', error => result.console_errors.push(redact(error.message)))
  page.on('response', async response => {
    const route = new URL(response.url()).pathname
    if (!route.startsWith('/api/')) return
    const entry = { at: stamp(), route, method: response.request().method(), status: response.status() }
    try { if (route.includes('/admin/') && response.status() === 200) entry.response = await response.json() } catch {}
    result.network.push(entry)
  })
  await page.goto(config.url); await record('Open fresh built local UI', { url: config.url })
  await login('user', 'A'); await by('empty-list').waitFor()
  const job = await submit(); result.job_id = job
  await by('job-' + job).waitFor(); await status('QUEUED')
  await fixture('blocked-worker', { job_id: job })
  await check('Page-created A Job queued; real one-shot Worker exits IDLE without attempt', async () => {
    assert.equal(await text('selected-id'), job); assert.equal(await text('job-status'), 'QUEUED')
  }); await screenshot('01-A-queued')
  await logout(); await login('reader', 'reader')
  await by('queue-job-input').fill(job); await by('inspect-queue').click()
  await waitFor(async () => (await text('queue-reason')).includes('NODE_CAPACITY'), 'Missing NODE_CAPACITY')
  await check('Same Job has full node reservation and independent observed_at responses', async () => {
    assert.equal(await text('cpu-reservation'), '2 / 2'); assert.equal(await text('memory-reservation'), '1024 / 1024')
    assert.equal(await text('queue-job-status'), 'QUEUED')
    for (const [id, route] of [['nodes-observed', '/api/admin/nodes'], ['reason-observed', '/api/admin/jobs/' + job + '/queue-reason']]) {
      const time = (await text(id)).split('：')[1]
      await waitFor(async () => result.network.some(n => n.route === route && n.response?.observed_at === time), 'Response timestamp mismatch')
    }
  }); await screenshot('02-reader-capacity')
  await fixture('release-holder', { job_id: job })
  await waitFor(async () => (await text('queue-reason')).includes('ELIGIBLE') && await text('cpu-reservation') === '0 / 2', 'Release snapshot not observed')
  await check('Confirmed fixture exit releases capacity; no automatic Worker restart', async () => {
    assert.equal(await text('queue-job-status'), 'QUEUED'); assert.match(await text('queue-reason'), /当前满足领取条件/)
  }); await screenshot('03-reader-eligible')
  await logout(); await login('user', 'A'); await by('job-' + job).waitFor(); await by('job-' + job).click(); await status('QUEUED')
  await fixture('execute-one-job', { job_id: job })
  await status('SUCCEEDED'); await readCurrentLogs(job)
  await check('Explicit fresh Worker invocation; same first attempt succeeds without refresh', async () => {
    assert.equal(await text('selected-id'), job); assert.equal(navigations, 1)
  }); await screenshot('04-A-success-logs')
  const downloaded = {}
  for (const extension of ['json', 'csv']) {
    const event = page.waitForEvent('download'); await by('download-' + extension).click(); const download = await event
    assert.equal(download.suggestedFilename(), 'summary.' + extension)
    const file = 'demo-summary.' + extension; await download.saveAs(path.join(folder, file))
    downloaded[extension] = await fs.readFile(path.join(folder, file))
    await record('Owner page downloads same Job artifact', { job_id: job, file, sha256: crypto.createHash('sha256').update(downloaded[extension]).digest('hex') })
  }
  await check('Both downloaded artifacts equal independent synthetic dataset expectation', async () => {
    assert.deepEqual(JSON.parse(downloaded.json), config.expected)
    assert.equal(downloaded.csv.toString(), 'group,count,mean,min,max\nm3-demo,3,6.0,2.0,10.0\n')
  })
  await logout(); await login('reader', 'reader'); await by('queue-job-input').fill(job); await by('inspect-queue').click()
  await waitFor(async () => (await text('queue-reason')).includes('NOT_QUEUED') && await text('queue-job-status') === 'SUCCEEDED', 'Final queue snapshot missing')
  await check('Reader final same Job NOT_QUEUED / SUCCEEDED and zero reservation', async () => {
    assert.equal(await text('cpu-reservation'), '0 / 2'); assert.equal(await text('memory-reservation'), '0 / 1024')
  }); await screenshot('05-reader-terminal')
  result.rendered_state_timeline = await page.evaluate(() => window.demoStates)
  await check('Isolated runtime identity, no credential persistence or browser errors', async () => {
    const storage = await context.storageState(); assert.equal(storage.cookies.length, 0); assert.equal(storage.origins.length, 0)
    assert.equal(result.console_errors.length, 0); assert.equal(navigations, 1)
  })
  await logout(); result.status = 'PASSED'; result.ended = stamp(); await save()
} catch (error) {
  result.status = 'FAILED'; result.failure = { type: error.name, message: redact(error.message), stack: redact(error.stack) }
  if (page) try { await screenshot('failure') } catch {}
  await save(); process.exitCode = 1
} finally { if (browser) await browser.close() }
