import {mkdir, readFile, writeFile} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import * as esbuild from 'esbuild'
import {python} from './python.mjs'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const outDir = path.join(root, 'tideform')

async function main() {
  await mkdir(path.join(outDir, 'art'), {recursive: true})
  const assets = JSON.parse(execFileSync(python, ['-X', 'utf8', '-m', 'tools.assets'], {
    cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit']
  }))
  const posters = JSON.parse(await readFile(path.join(root, 'calendar/posters.json'), 'utf8'))
  const art = {}, thumbs = {}, accents = {}
  for (const key of Object.keys(posters)) {
    if (!assets[key]) continue
    const {hero, thumb, accent} = assets[key]
    art[key] = hero
    thumbs[key] = thumb
    accents[key] = accent
  }
  const snapshot = JSON.parse(await readFile(path.join(root, 'calendar/events.json'), 'utf8'))
  const checks = path.join(root, 'calendar/.checks.json')
  snapshot.checked = existsSync(checks) ? JSON.parse(await readFile(checks, 'utf8')) : {}
  for (const event of snapshot.events) {
    Object.assign(event, assets[event.id])
  }
  if (process.env.CI && (!art.main || !art.lauma)) throw new Error('Missing core game posters')
  console.log('Event artwork:', snapshot.events.filter(e => e.hero).length)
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
