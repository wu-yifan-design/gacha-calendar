import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'

const out = '/opt/cursor/artifacts'
await mkdir(out, {recursive: true})
const browser = await chromium.launch({executablePath: '/usr/local/bin/google-chrome', args: ['--no-sandbox', '--disable-gpu']})
try {
  const page = await browser.newPage({viewport: {width: 1360, height: 900}})
  const errors = []
  page.on('pageerror', err => errors.push(String(err)))
  await page.goto('http://127.0.0.1:8888/', {waitUntil: 'networkidle'})
  await page.locator('.hero, .overview').first().waitFor()
  const body = await page.locator('body').innerText()
  assert.match(body, /官网/)
  assert.doesNotMatch(body, /HeroUI|组件出处|WebGPU/)
  await page.screenshot({path: out + '/tideform_live_desktop.png'})
  await page.getByRole('button', {name: '原神', exact: true}).click()
  await page.locator('.caption h1').waitFor()
  assert.match(await page.locator('.caption').innerText(), /祈愿|活动|纪行|暂无/)
  await page.screenshot({path: out + '/tideform_live_genshin.png'})
  await page.getByRole('button', {name: '查看历史回放'}).click()
  assert.equal(new URL(page.url()).hash, '#replay')
  await page.getByRole('button', {name: '鸣潮', exact: true}).click()
  assert.match(await page.locator('.caption h1').innerText(), /尤诺/)
  await page.getByRole('button', {name: '全部游戏', exact: true}).click()
  assert.equal(await page.locator('.panels button').count(), 4)
  await page.screenshot({path: out + '/tideform_replay_all.png'})
  await page.getByRole('button', {name: '返回官网日程'}).click()
  assert.equal(new URL(page.url()).hash, '')
  await page.reload({waitUntil: 'networkidle'})
  assert.match(await page.locator('body').innerText(), /官网/)
  await page.setViewportSize({width: 390, height: 844})
  await page.goto('http://127.0.0.1:8888/', {waitUntil: 'networkidle'})
  await page.screenshot({path: out + '/tideform_live_mobile.png'})
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
  assert.deepEqual(errors, [])
  console.log('browser ok')
} finally {
  await browser.close()
}
