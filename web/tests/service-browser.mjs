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
  let navigations = 0
  page.on('framenavigated', frame => { if (frame === page.mainFrame()) navigations++ })
  await page.goto(config.url); await login('A'); await by('empty-services').waitFor()
  await check('A empty list excludes B fixture and requests Service view only', async () => {
    assert.equal(await by('service-' + config.b_service).count(), 0)
    assert.ok(!result.network.some(n => n.route.startsWith('/api/jobs') || n.route.startsWith('/api/admin')))
  })
  const deployed = await action('deploy-service', '/services'), sid = deployed.service_id
  result.service_id = sid; await fixture('boot-page-deploy', deployed)
  await equals('service-desired-version', 'v1'); await equals('service-last-stable-version', 'v1'); await equals('service-health', 'HEALTHY')
  await by('service-' + sid).waitFor(); await entry(200, 'v1', 'service-a')
  await wait(async () => (await text('service-log-text')).includes('/healthz'), 'owner service logs missing')
  await check('Page deploy/list/detail/log and actual controlled entry v1 without reload', async () => {
    assert.equal(await text('service-selected-id'), sid); assert.equal(navigations, 1)
    assert.ok((await text('service-log-identity')).includes(sid))
  })
  await action('stop-service', `/services/${sid}/stop`); await equals('service-effective', 'STOPPED')
  await action('start-service', `/services/${sid}/start`); await current('DEPLOY', 'SUCCEEDED'); await equals('service-health', 'HEALTHY')
  await check('Page STOP confirmation and explicit start use real operations', async () => { await entry(200, 'v1', 'service-a') })
  const updated = await action('update-service', `/services/${sid}/update`)
  await fixture('v2-ready', updated); await equals('service-desired-version', 'v2'); await equals('service-last-stable-version', 'v2')
  await current('UPDATE', 'SUCCEEDED'); await entry(200, 'v2', 'service-b')
  await check('Page healthy update exposes v2 and both stable pointers', async () => { assert.equal(await text('service-previous-stable-version'), 'v1') })
  await fixture('prepare-rollback-gate')
  const rollback = await action('rollback-service', `/services/${sid}/rollback`); result.rollback_id = rollback.operation_id
  await fixture('arm-restored-failure', rollback)
  await equals('service-desired-version', 'v1'); await equals('service-last-stable-version', 'v2'); await current('ROLLBACK', 'RUNNING')
  await entry(503); await fixture('release-failed-probes')
  await equals('service-health', 'UNHEALTHY'); await current('ROLLBACK', 'FAILED', 45000)
  await equals('service-current-op-reason', 'ROLLBACK_FAILED')
  await check('Accepted page ROLLBACK naturally fails while stable v2 and entry remain separate', async () => {
    assert.equal(await text('service-desired-version'), 'v1'); assert.equal(await text('service-observed-version'), 'v1')
    assert.equal(await text('service-last-stable-version'), 'v2'); assert.equal(await text('service-previous-stable-version'), 'v1')
    assert.match(await text('service-reservation'), /true/); assert.match(await text('service-ready'), /当前未就绪/)
  })
  await entry(503); await screenshot('service-01-rollback-failed-unhealthy')
  await fixture('restore-health-after-failure'); await equals('service-health', 'HEALTHY')
  await check('Late real health200 cannot change page ROLLBACK FAILED or closed entry', async () => {
    await current('ROLLBACK', 'FAILED', 45000); assert.equal(await text('service-last-stable-version'), 'v2')
    assert.equal(await text('service-effective'), 'NOT_READY'); assert.match(await text('service-ready'), /当前未就绪/)
    await entry(503)
  })
  await screenshot('service-02-healthy-observation-failed-operation')
  await fixture('arm-stop'); const stopped = await action('stop-service', `/services/${sid}/stop`)
  await fixture('assert-stop-pending', stopped); await current('STOP', 'RUNNING')
  await check('Page STOP accepted is not cleanup success;capacity remains held', async () => {
    assert.match(await text('service-reservation'), /true/); assert.equal(await text('service-op-state-' + rollback.operation_id), 'FAILED')
  })
  await screenshot('service-03-stop-pending-proof'); await fixture('release-stop'); await equals('service-effective', 'STOPPED')
  await check('Automatic polling reaches confirmed STOP and preserves failed history', async () => {
    await current('STOP', 'SUCCEEDED'); assert.match(await text('service-reservation'), /false \/ 0 CPU \/ 0 MiB/)
    assert.equal(await text('service-op-state-' + rollback.operation_id), 'FAILED'); assert.equal(await text('service-last-stable-version'), 'v2')
  })
  await screenshot('service-04-stop-confirmed-history-retained')
  let resolveHeld
  const held = new Promise(r => { resolveHeld = r }), release = new Promise(r => { releaseLate = r })
  const pattern = '**/api/services/' + sid + '/logs'
  await page.route(pattern, async route => { const response = await route.fetch(); resolveHeld(); await release; try { await route.fulfill({ response }) } catch {} })
  await held; await logout(); await login('B'); await by('service-' + config.b_service).click()
  await equals('service-selected-id', config.b_service); await equals('service-effective', 'STOPPED')
  releaseLate(); await page.unroute(pattern); await sleep(1800)
  await check('Same browser A→B clears Service list/detail/log/entry and rejects late A response', async () => {
    assert.equal(await by('service-' + sid).count(), 0); assert.ok((await text('service-log-identity')).includes(config.b_service))
    assert.ok(!(await page.locator('body').innerText()).includes(sid)); assert.equal(await by('service-entry-body').count(), 0)
  })
  await action('start-service', `/services/${config.b_service}/start`); await current('DEPLOY', 'SUCCEEDED'); await equals('service-health', 'HEALTHY')
  await entry(200, 'v1', 'service-b')
  await check('B own positive Service uses B saved configuration through page', async () => { assert.equal(await text('service-last-stable-version'), 'v1') })
  await screenshot('service-05-B-own-positive')
  await logout(); await login('A'); await by('service-' + sid).click(); await equals('service-effective', 'STOPPED')
  await openKnown(config.b_service); await by('service-detail-error').waitFor()
  await check('A cannot inspect B real healthy Service;404 has no B detail/log content', async () => {
    assert.match(await text('service-detail-error'), /404/); assert.equal(await by('service-log-text').count(), 0)
    assert.equal(await by('read-service-entry').count(), 0)
  })
  await by('service-' + sid).click(); await equals('service-effective', 'STOPPED')
  await action('delete-service', `/services/${sid}/delete`); await equals('service-effective', 'DELETED')
  await logout(); await login('B'); await openKnown(sid); await by('service-detail-error').waitFor()
  await check('B cannot inspect A tombstone which remains readable to its owner', async () => { assert.match(await text('service-detail-error'), /404/) })
  await by('service-' + config.b_service).click(); await equals('service-health', 'HEALTHY')
  await action('stop-service', `/services/${config.b_service}/stop`); await equals('service-effective', 'STOPPED')
  await action('delete-service', `/services/${config.b_service}/delete`); await equals('service-effective', 'DELETED')
  await check('Page DELETE preserves tombstones after owner-confirmed cleanup', async () => {
    await current('DELETE', 'SUCCEEDED'); assert.match(await text('service-reservation'), /false/)
    assert.equal(navigations, 1); assert.deepEqual(result.page_errors, [])
  })
  await fixture('collect')
  result.status = 'PASSED'; await save()
} catch (error) {
  result.status = 'FAILED'; result.failure = redact(error.stack || error); await save()
  if (page) try { await screenshot('service-failure') } catch {}
  process.exitCode = 1
} finally { releaseLate?.(); if (browser) await browser.close(); await save() }
