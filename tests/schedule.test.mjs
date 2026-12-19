import test from 'node:test'
import assert from 'node:assert/strict'
import {calc, monthGrid, normalize, featured} from '../calendar/schedule.mjs'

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
