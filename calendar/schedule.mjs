// Calendar days are integers in China Standard Time, independent of the browser's locale.
const DAY = 86400000
const OFFSET = 8 * 3600000
export const pad = n => String(n).padStart(2,'0')
export const calc = time => Math.floor((time + OFFSET) / DAY)
export const at = day => new Date(day * DAY)
export const md = day => `${pad(at(day).getUTCMonth()+1)}.${pad(at(day).getUTCDate())}`
export const full = day => `${at(day).getUTCMonth()+1}月${at(day).getUTCDate()}日`
export const weekday = day => '周'+'日一二三四五六'[at(day).getUTCDay()]
export const date = time => md(calc(time))+'  '+new Date(time+OFFSET).toISOString().slice(11,16)
export const byEnd = (a,b) => a.end-b.end
export const byStart = (a,b) => a.start-b.start

export function monthGrid(day) {
  const d=at(day), m=d.getUTCMonth(),year=d.getUTCFullYear()
  const first=calc(Date.UTC(year,m,1)),last=calc(Date.UTC(year,m+1,0))
  const monday=first-((at(first).getUTCDay()+6)%7)
  function turn(delta){
    const next=calc(Date.UTC(year,m+delta,d.getUTCDate()))
    return Math.min(next,calc(Date.UTC(year,m+delta+1,0)))
  }
  return {m,year,first,last,monday,turn}
}

const types={banner:[0,'卡池'],gift:[1,'赠礼'],event:[2,'限时活动'],update:[2,'版本更新']}
export function normalize(rows,games) {
  return rows.map(e=>{
    const times={start:Date.parse(e.start),end:Date.parse(e.end)}
    if(Number.isInteger(e.g))return {...e,...times}
    const g=games.findIndex(game=>game.id===e.game)
    const [type,tag]=types[e.kind]
    const focal = Array.isArray(e.focal) ? `${Math.round(e.focal[0]*100)}% ${Math.round(e.focal[1]*100)}%` : (e.focal || '50% 40%')
    const subjects=e.characters || e.weapons
    return {...times,id:e.id,g,type,tag:e.pool || tag,name:subjects?.join('、') || e.title,title:e.title,
      characters:e.characters,weapons:e.weapons,origin:e.origin,also:e.also,artSource:e.artSource,
      desc:e.summary || '具体参与条件和奖励请查看游戏公告。',
      url:e.source,pic:games[g].pic,focal,image:e.image,hero:e.hero,thumb:e.thumb,accent:e.accent,update:!!e.update}
  })
}

export function featured(events,now,replayPic){
  if(replayPic)return events.find(e=>e.pic===replayPic)
  const active=events.filter(e=>e.start<=now&&e.end>now).sort(byEnd)
  return active.find(e=>e.characters?.length) ?? active[0]
    ?? events.filter(e=>e.start>now).sort(byStart)[0]
}

export function sourceHealth(snapshot, id, now) {
  const state=snapshot.status[id]
  const checked=snapshot.checked?.[id]
  const problem=!state?.ok ? '官网同步失败' : state.review?.length ? '版本资讯待核对'
    : state.conflicts?.length ? '来源时间有分歧'
    : now-Date.parse(checked||snapshot.updated)>36*3600000 ? '数据可能过期' : null
  return {state, checked, problem}
}
