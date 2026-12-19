import test from 'node:test'
import assert from 'node:assert/strict'
import {calc, monthGrid, normalize, featured, sourceHealth} from '../calendar/schedule.mjs'

const games = [{id:'wuwa', pic:'main'}, {id:'genshin', pic:'lauma'}]

test('China calendar day stays stable across UTC midnight', () => {
  assert.equal(calc(Date.parse('2026-12-19T00:30:00+08:00')), calc(Date.parse('2026-12-18T16:30:00Z')))
})

test('month grid can cross a year boundary', () => {
  const day = calc(Date.parse('2026-12-19T12:00:00+08:00'))
  const grid = monthGrid(day)
  assert.equal(grid.year, 2026)
  assert.equal(grid.m, 11)
  const next = grid.turn(1)
  assert.equal(monthGrid(next).year, 2027)
  assert.equal(monthGrid(next).m, 0)
})

test('official rows keep source links and update markers', () => {
  const [row] = normalize([{
    id:'genshin:2', game:'genshin', title:'7.3版本活动祈愿预告第一期', kind:'banner',
    start:'2026-12-16T06:00:00+08:00', end:'2027-01-05T17:59:00+08:00',
    source:'https://ys.mihoyo.com/main/news/detail/168365', summary:'祈愿', update:true,
    focal:[0.4, 0.2]
  }], games)
  assert.equal(row.g, 1)
  assert.equal(row.type, 0)
  assert.equal(row.url, 'https://ys.mihoyo.com/main/news/detail/168365')
  assert.equal(row.update, true)
  assert.equal(row.focal, '40% 20%')
})

test('featured event prefers the one ending soonest', () => {
  const now = Date.parse('2026-12-19T12:00:00+08:00')
  const events = normalize([
    {id:'a', game:'wuwa', title:'晚结束', kind:'event', start:'2026-12-01T04:00:00+08:00', end:'2026-12-28T04:00:00+08:00', source:'https://mc.kurogames.com/main/news/detail/1'},
    {id:'b', game:'wuwa', title:'早结束', kind:'event', start:'2026-12-01T04:00:00+08:00', end:'2026-12-21T04:00:00+08:00', source:'https://mc.kurogames.com/main/news/detail/1'},
  ], games)
  assert.equal(featured(events, now).title, '早结束')
})

test('active character banner uses its own art, title and source until the deadline', () => {
  const start='2026-12-03T10:00:00+08:00', end='2026-12-21T11:59:00+08:00'
  const rows=normalize([
    {game:'wuwa',kind:'event',title:'活动',start,end:'2026-12-21T03:59:00+08:00'},
    {game:'wuwa',kind:'banner',title:'牵翎祈万声',start,end,characters:['秧秧·玄翎'],pool:'角色唤取',
     hero:'art/hero.webp',source:'https://mc.kurogames.com/main/news/detail/5748',origin:'notes'},
  ],games)
  const hero=featured(rows,Date.parse(start))
  assert.equal(hero.name,'秧秧·玄翎')
  assert.equal(hero.title,'牵翎祈万声')
  assert.equal(hero.tag,'角色唤取')
  assert.equal(hero.hero,'art/hero.webp')
  assert.equal(hero.origin,'notes')
  assert.equal(featured(rows,Date.parse(end)),undefined)
})

test('content age is independent of last official verification and optional feed outages',()=>{
  const snapshot={status:{wuwa:{ok:true,bilibili:{ok:false}}},checked:{wuwa:'2026-12-19T10:00:00+08:00'}}
  assert.equal(sourceHealth(snapshot,'wuwa',Date.parse('2026-12-20T11:00:00+08:00')).problem,null)
  assert.equal(sourceHealth(snapshot,'wuwa',Date.parse('2026-12-21T11:00:00+08:00')).problem,'数据可能过期')
  snapshot.status.wuwa.ok=false
  assert.equal(sourceHealth(snapshot,'wuwa',0).problem,'官网同步失败')
})
