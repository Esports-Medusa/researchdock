// Installed Chrome against the built Vue Service view and real API/agent/Engine.
import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import path from 'node:path'
const config = JSON.parse(await fs.readFile(process.argv[2], 'utf8'))
const secrets = Object.values(config.credentials), result = { status: 'RUNNING', operations: [], assertions: [], network: [], fixtures: [], page_errors: [] }
const redact = value => secrets.reduce((text, s) => text.split(s).join('<redacted>'), String(value))
const save = () => fs.writeFile(path.join(config.evidence, 'service-browser-results.json'), redact(JSON.stringify(result, null, 2)))
const sleep = ms => new Promise(r => setTimeout(r, ms))
const stamp = () => new Date().toISOString()
async function record(operation, evidence = {}) { result.operations.push({ at: stamp(), operation, ...evidence }); await save() }
async function check(name, work) { await work(); result.assertions.push({ name, status: 'PASSED', at: stamp() }); await save() }
async function wait(work, message, timeout = 25000) {
  const end = Date.now() + timeout
  while (Date.now() < end) { if (await work()) return; await sleep(100) }
  throw new Error(message)
}
let fixtureId = 0, browser, page, releaseLate
async function fixture(action, args = {}) {
  const id = String(++fixtureId).padStart(3, '0')
  await fs.writeFile(path.join(config.ipc, id + '.request.json'), JSON.stringify({ action, args }))
  const end = Date.now() + 65000
  while (Date.now() < end) {
    try {
      const value = JSON.parse(await fs.readFile(path.join(config.ipc, id + '.response.json'), 'utf8'))
      if (value.error) throw new Error('Fixture: ' + value.error)
      result.fixtures.push({ action, args, result: value, through_page: false, at: stamp() }); await save(); return value
    } catch (e) { if (e.code !== 'ENOENT') throw e }
    await sleep(80)
  }
  throw new Error('Fixture timeout: ' + action)
}
const by = id => page.getByTestId(id)
async function text(id) { return await by(id).count() ? (await by(id).textContent()).trim() : '' }
async function equals(id, value, timeout = 25000) { await wait(async () => await text(id) === value, id + ' did not become ' + value, timeout) }
async function screenshot(name) { await page.screenshot({ path: path.join(config.evidence, name + '.png'), fullPage: true, mask: [by('credential')] }) }
async function login(who) {
  await by('login-mode').selectOption('services'); await by('credential').fill(config.credentials[who]); await by('connect').click()
  await by('service-view').waitFor(); await record('Runtime login [redacted]', { identity: who, mode: 'services' })
}
async function logout() { await by('logout').click(); await by('login-form').waitFor(); await record('Logout clears identity and all view slots') }
async function action(button, endpoint, expected = 202) {
  const got = page.waitForResponse(r => r.request().method() === 'POST' && new URL(r.url()).pathname === '/api' + endpoint)
  await by(button).click(); const response = await got; assert.equal(response.status(), expected)
  const value = await response.json(); await record('Owner operation through page', { button, endpoint, status: response.status(), ...value }); return value
}
async function entry(expected, revision, message) {
  const got = page.waitForResponse(r => r.request().method() === 'GET' && new URL(r.url()).pathname.endsWith('/http'))
  await by('read-service-entry').click(); const response = await got; assert.equal(response.status(), expected)
  const body = await response.json()
  if (expected === 200) assert.deepEqual(body, { service: 'http-example', revision, message })
  else { assert.equal(body.detail.code, 'SERVICE_NOT_READY'); await by('service-entry-error').waitFor() }
  await record('Read controlled owner entry through page', { status: expected, body }); return body
}
async function current(type, state, timeout = 25000) { await equals('service-current-op-type', type); await equals('service-current-op-state', state, timeout) }
async function openKnown(id) { await by('service-id-input').fill(id); await by('inspect-service').click() }
try {
  browser = await chromium.launch({ channel: 'chrome', headless: process.env.UI_HEADED !== '1' })
  result.browser = { name: 'installed Chrome', version: browser.version(), headless: process.env.UI_HEADED !== '1', tracing: false, har: false, video: false }
  const context = await browser.newContext({ viewport: { width: 1360, height: 1000 } })
  page = await context.newPage(); page.setDefaultTimeout(18000)
  page.on('pageerror', e => result.page_errors.push(redact(e.message)))
  page.on('response', async response => {
    const url = response.url(); assert.ok(!secrets.some(s => url.includes(s)))
    if (!new URL(url).pathname.startsWith('/api/')) return
    const authorization = response.request().headers().authorization
    const who = Object.entries(config.credentials).find(([, v]) => authorization === 'Bearer ' + v)?.[0] || 'none'
    result.network.push({ at: stamp(), identity: who, method: response.request().method(), route: new URL(url).pathname, status: response.status() })
  })
  await page.goto(config.url); await login('A'); await by('empty-services').waitFor()
  const deployed=await action('deploy-service','/services'),sid=deployed.service_id
  result.service_id=sid
  await fixture('boot-page-deploy',deployed)
  await equals('service-health','HEALTHY');await current('DEPLOY','SUCCEEDED')
  await check('Real page deploy and distinct desired/runtime/health/operation fields',async()=>{
    assert.equal(await text('service-desired-version'),'v1');assert.equal(await text('service-observed-version'),'v1')
    await entry(200,'v1','service-a')
  })
  await wait(async()=> (await text('service-log-text')).includes('/healthz'),'captured logs')
  await screenshot('demo-01-ready-service')
  const mixed=await fixture('mixed-jobs');result.jobs=mixed.submitted_jobs
  await check('Explicit real Job API fixtures execute small Job and block large Job',async()=>{
    assert.equal(mixed.small_status,'SUCCEEDED');assert.equal(mixed.waiting_reason.reason,'NODE_CAPACITY')
    await entry(200,'v1','service-a')
  })
  await screenshot('demo-02-service-while-job-waits')
  const stopped=await action('stop-service',`/services/${sid}/stop`)
  await fixture('assert-stop-pending',stopped);await current('STOP','RUNNING')
  await check('STOP accepted still holds allocation before owned cleanup',async()=>{assert.match(await text('service-reservation'),/true/);await entry(503)})
  await screenshot('demo-03-stop-pending')
  const drained=await fixture('release-stop');await equals('service-effective','STOPPED');await current('STOP','SUCCEEDED')
  await check('Confirmed STOP frees capacity and waiting Job completes with actual downloads',async()=>{
    assert.equal(drained.waiting_status,'SUCCEEDED');assert.equal(drained.downloaded_artifacts.length,4)
    assert.match(await text('service-reservation'),/false/);await entry(503)
  })
  await screenshot('demo-04-stopped-and-drained')
  await action('delete-service',`/services/${sid}/delete`);await equals('service-effective','DELETED');await current('DELETE','SUCCEEDED')
  await check('DELETE retains owner tombstone and successful operation history',async()=>{assert.equal(await text('service-op-state-'+deployed.operation_id),'SUCCEEDED');assert.deepEqual(result.page_errors,[])})
  await screenshot('demo-05-deleted-history')
  await fixture('collect');result.status='PASSED';await save()
} catch(error){result.status='FAILED';result.failure=redact(error.stack||error);await save();if(page)try{await screenshot('demo-failure')}catch{};process.exitCode=1}
finally{if(browser)await browser.close();await save()}
