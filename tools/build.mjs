import {createHash} from 'node:crypto'
import {mkdir, readFile, writeFile, copyFile} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import * as esbuild from 'esbuild'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const artDir = path.join(root, 'calendar', 'art')
const outDir = path.join(root, 'tideform')
const cacheDir = path.join(root, 'calendar', '.cache')
const hosts = new Set([
  'pbs.twimg.com',
  'media-cdn-mingchao.kurogame.com',
  'fastcdn.mihoyo.com',
  'upload-bbs.mihoyo.com',
  'webstatic.mihoyo.com',
])

async function download(url) {
  const host = new URL(url).hostname
  if (!hosts.has(host)) throw new Error('blocked host ' + host)
  const cached = path.join(cacheDir, createHash('sha1').update(url).digest('hex'))
  if (existsSync(cached)) return readFile(cached)
  const res = await fetch(url, {headers: {'User-Agent': 'TideformCalendar/1.0'}})
  if (!res.ok) throw new Error(url + ' ' + res.status)
  const bytes = Buffer.from(await res.arrayBuffer())
  await writeFile(cached, bytes)
  return bytes
}

function processImage(bytes, focal) {
  const tmp = path.join(cacheDir, createHash('sha1').update(bytes).digest('hex'))
  const input = tmp + '.img'
  const py = existsSync(path.join(root, '.venv/bin/python')) ? path.join(root, '.venv/bin/python') : 'python3'
  return writeFile(input, bytes).then(() => {
    const args = [path.join(root, 'tools/artwork.py'), input, artDir]
    if (focal) args.push('--focal', String(focal[0]), String(focal[1]))
    const run = spawnSync(py, args, {encoding: 'utf8'})
    if (run.status !== 0) throw new Error(run.stderr || run.stdout || 'artwork failed')
    return JSON.parse(run.stdout)
  })
}

async function main() {
  await mkdir(artDir, {recursive: true})
  await mkdir(cacheDir, {recursive: true})
  await mkdir(path.join(outDir, 'art'), {recursive: true})
  const posters = JSON.parse(await readFile(path.join(root, 'calendar/posters.json'), 'utf8'))
  const art = {}
  const thumbs = {}
  const accents = {}
  for (const [key, item] of Object.entries(posters)) {
    try {
      const bytes = await download(item.url)
      const focal = item.crop ? [item.crop[0] + item.crop[2] / 2, item.crop[1] + item.crop[3] / 2] : null
      const made = await processImage(bytes, focal)
      art[key] = 'art/' + made.hero
      thumbs[key] = 'art/' + made.thumb
      accents[key] = made.accent
      await copyFile(path.join(artDir, made.hero), path.join(outDir, 'art', made.hero))
      await copyFile(path.join(artDir, made.thumb), path.join(outDir, 'art', made.thumb))
    } catch (err) {
      console.warn('poster', key, err.message)
    }
  }
  const snapshot = JSON.parse(await readFile(path.join(root, 'calendar/events.json'), 'utf8'))
  for (const event of snapshot.events) {
    if (!event.image) continue
    try {
      const made = await processImage(await download(event.image))
      event.hero = 'art/' + made.hero
      event.thumb = 'art/' + made.thumb
      event.accent = made.accent
      event.focal = made.focal
      await copyFile(path.join(artDir, made.hero), path.join(outDir, 'art', made.hero))
      await copyFile(path.join(artDir, made.thumb), path.join(outDir, 'art', made.thumb))
    } catch (err) {
      console.warn('event art', event.id, err.message)
    }
  }
  const built = path.join(root, 'calendar/.built-events.json')
  await writeFile(built, JSON.stringify(snapshot))
  const artModule = `export const art=${JSON.stringify(art)};export const thumbs=${JSON.stringify(thumbs)};export const accents=${JSON.stringify(accents)};`
  const bundled = await esbuild.build({
    entryPoints: [path.join(root, 'calendar/App.jsx')],
    bundle: true,
    write: false,
    format: 'iife',
    target: 'es2022',
    minify: true,
    jsx: 'automatic',
    define: {'process.env.NODE_ENV': '"production"'},
    plugins: [{
      name: 'calendar-art',
      setup(build) {
        build.onResolve({filter: /^calendar-art$/}, () => ({path: 'calendar-art', namespace: 'art'}))
        build.onLoad({filter: /.*/, namespace: 'art'}, () => ({contents: artModule, loader: 'js'}))
        build.onResolve({filter: /events\.json$/}, () => ({path: built}))
      },
    }],
  })
  const css = [
    await readFile(path.join(root, 'node_modules/@heroui/styles/dist/heroui.min.css'), 'utf8'),
    await readFile(path.join(root, 'calendar/calendar.css'), 'utf8'),
    ':root{--serif:"Songti SC","Noto Serif SC","Source Han Serif SC",serif}body{font-family:dm,"PingFang SC","Microsoft YaHei",sans-serif}',
  ].join('\n')
  const font = await readFile(path.join(root, 'node_modules/@fontsource-variable/dm-sans/files/dm-sans-latin-wght-normal.woff2'))
  const html = `<!doctype html><html lang="zh-CN" class="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="color-scheme" content="dark"><title>潮序 · 游戏日历</title><style>@font-face{font-family:dm;font-weight:100 1000;src:url(data:font/woff2;base64,${font.toString('base64')})}${css}</style></head><body><main id="root"></main><script>${bundled.outputFiles[0].text.replace(/<\/script/gi, '<\\/script')}</script></body></html>`
  await writeFile(path.join(outDir, 'index.html'), html)
  console.log('built', path.join(outDir, 'index.html'), 'events', snapshot.events.length, 'posters', Object.keys(art).length)
}

main().catch(err => { console.error(err); process.exit(1) })
