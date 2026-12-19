import {existsSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'

const win = process.platform === 'win32'
const venv = resolve(win ? '.venv/Scripts/python.exe' : '.venv/bin/python')
export const python = process.env.PYTHON || (existsSync(venv) ? venv : win ? 'python' : 'python3')

if (resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const run = spawnSync(python, ['-X', 'utf8', ...process.argv.slice(2)], {stdio: 'inherit'})
  if (run.error) throw run.error
  process.exitCode = run.status ?? 1
}
