import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdir, readFile} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {python} from '../tools/python.mjs'

const out = 'calendar/.screenshots'
await mkdir(out, {recursive: true})
const snapshot = JSON.parse(await readFile('calendar/.built-events.json', 'utf8'))
const executablePath = process.env.CHROME_PATH || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/local/bin/google-chrome', '/usr/bin/chromium',
].find(existsSync)
const server = spawn(python, ['-X', 'utf8', 'server.py', '--port', '0'], {stdio:['ignore','pipe','pipe']})
let browser
try {
  const url = await Promise.race([
    once(server.stdout, 'data').then(([data]) => data.toString().trim()),
    once(server, 'exit').then(() => { throw Error('Preview failed to start') }),
  ])
  browser = await chromium.launch({executablePath, args:['--disable-gpu']})
  const page = await browser.newPage({viewport: {width: 1360, height: 900}, reducedMotion:'reduce'})
  const errors = []
  page.on('pageerror', err => errors.push(String(err)))
  page.on('response', r => {if (!r.ok() && r.status() !== 304) errors.push(r.url())})
  const button = name => page.getByRole('button', {name, exact:true})
  const capture = async name => {
    await page.waitForLoadState('networkidle')
    await page.screenshot({path: out + '/' + name + '.png'})
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
  }
  await page.clock.setFixedTime(new Date(snapshot.updated))
  await page.goto(url)
  await page.locator('.hero').waitFor()
  assert.match(await page.locator('body').innerText(), /官网/)
  assert.equal(await button('绝区零').count(), 0)
  assert.equal(await button('崩坏：星穹铁道').count(), 0)
  for (const [game, label] of [['wuwa','鸣潮'], ['genshin','原神']]) {
    await button(label).click()
    const active = snapshot.events.filter(e=>e.game===game && e.characters && e.start<=snapshot.updated && snapshot.updated<e.end)
    if (active.length) {
      const title = await page.locator('.caption h1').textContent()
      assert.ok(active.some(e=>e.characters.join('、')===title), title)
      await button('查看详情').click()
      const dialog=page.getByRole('dialog')
      assert.equal(await dialog.locator('h2').innerText(), title)
      assert.ok(await dialog.locator('a').first().getAttribute('href'))
      await capture(game+'_details')
      await button('关闭').click()
    }
    await capture(game)
  }
  await button('数据来源').click()
  assert.match(await page.getByRole('dialog').innerText(), /鸣潮[\s\S]+原神/)
  await button('关闭').click()
  await button('查看历史回放').click()
  assert.equal(new URL(page.url()).hash, '#replay')
  await button('鸣潮').click()
  assert.match(await page.locator('.caption h1').innerText(), /尤诺/)
  await button('全部游戏').click()
  assert.equal(await page.locator('.panels button').count(), 4)
  await button('返回官网日程').click()
  assert.equal(new URL(page.url()).hash, '')
  await page.reload({waitUntil:'networkidle'})
  assert.equal(await page.locator('.panels button').count(), 2)
  await page.setViewportSize({width:390, height:844})
  await button('鸣潮').click()
  await capture('mobile')
  await button('原神').click()
  for (const name of await page.locator('.poolName').all()) {
    assert.ok(await name.evaluate(el=>el.offsetHeight<=Math.ceil(parseFloat(getComputedStyle(el).lineHeight))))
  }
  await capture('mobile_genshin')
  await button('日历').click()
  await capture('mobile_calendar')
  assert.deepEqual(errors, [])
  console.log('browser ok')
} finally {
  server.kill()
  await browser?.close()
}
