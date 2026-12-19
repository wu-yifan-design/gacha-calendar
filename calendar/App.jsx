import React,{useState as useState,useRef,useContext,useEffect,createContext} from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Card, Tabs, Switch, Slider} from '@heroui/react'
import {CalendarDays,Bell,ChevronLeft,ChevronRight,ArrowUpRight,Bookmark,Check,X,Clock3,Orbit,Palette,Sparkles,CloudMoon,Moon,SwatchBook,Waves,LayoutGrid,Plus,ChevronsRight,CalendarClock,History} from 'lucide-react'
import {Atmosphere,Sky} from './Atmosphere'
import {games,themes,colors,skin} from './themes.mjs'
import {calc,at,md,full,weekday,date,pad,monthGrid,byStart,byEnd,normalize,featured,sourceHealth} from './schedule.mjs'
import replayEvents from './replay.json'
import snapshot from './events.json'
import {art,thumbs,accents} from 'calendar-art'
const C=createContext({}), use=()=>useContext(C)
const storage='tideform:calendar:1'
const framed=(src,fallback)=>src?.startsWith('art/')?'50% 50%':fallback
const titleOf=e=>e.weapons||e.characters||e.name===e.title||!e.type&&e.tag!=='武器唤取'?e.name:e.title
const modes=[['静态',Moon],['潮光',Waves],['极光',Sparkles]]
const icons=[['今日',Orbit],['日历',CalendarDays],['追踪',Bookmark],['外观',SwatchBook]]
const terms=['1 小时','6 小时','1 天','3 天']
const Arrow=({size=17})=><ChevronRight size={size} strokeWidth={1.6}/>
function Btn({children,label,go,cls='',...props}){
 return <Button aria-label={label} variant="ghost" onPress={go} className={'b '+cls} {...props}>{children}</Button>
}
function Icon({children,label,go,cls='',...p}){
 return <Btn {...p} label={label} go={go} cls={'orb '+cls} isIconOnly>{children}</Btn>
}
function SymbolMark({width=34}){
 return <svg width={width} viewBox="0 0 48 44" fill="none" aria-hidden="true"><g stroke="currentColor" strokeWidth="1.6">
 <circle cx="24" cy="22" r="16.5" strokeDasharray="64 11 26 6" transform="rotate(-58 24 22)"/>
 <ellipse cx="24" cy="22" rx="25" ry="6.2" transform="rotate(-32 24 22)"/></g>
 <path fill="currentColor" d="M24 5Q25 20 38 22Q25 23 24 39Q23 24 10 22Q23 20 24 5Z"/><circle cx="39" cy="7" r="2" fill="currentColor"/></svg>
}
function Toggle({value,go,title}){
 return <Switch isSelected={value} onChange={go} aria-label={title}><Switch.Content aria-label={title}><Switch.Control><Switch.Thumb/></Switch.Control></Switch.Content></Switch>
}
function Range({label,value,onChange}){
 return <Slider aria-label={label} value={value} onChange={onChange} className="range"><div className="row"><span>{label}</span><small>{value}%</small></div><Slider.Track><Slider.Fill/><Slider.Thumb/></Slider.Track></Slider>
}
function EffectTabs(){
 const {mode,choose}=use()
 return <Tabs className="fx" selectedKey={String(mode)} onSelectionChange={key=>choose(Number(key))}><Tabs.List aria-label="光效预设">{modes.map(([name,I],i)=><Tabs.Tab key={i} id={String(i)}><I size={15}/>{name}<Tabs.Indicator/></Tabs.Tab>)}</Tabs.List></Tabs>
}
function initial(){try{return JSON.parse(localStorage.getItem(storage))||{}}catch{return {}}}
function Countdown({e}){
 const {now,replay}=use()
 const [begin]=useState(Date.now)
 const [base]=useState(now)
 const [elapsed,set]=useState(0)
 useEffect(()=>{if(replay)return;const i=setInterval(()=>set(Date.now()-begin),1000);return()=>clearInterval(i)},[begin,replay])
 const future=e.start>now,n=Math.max(0,Math.floor(((future?e.start:e.end)-(replay?now:base)-(replay?0:elapsed))/1000))
 return <span className="counter"><Clock3 size={14}/> {future?'距开启':'距结束'} <strong>{Math.floor(n/86400)}</strong>天 <strong>{pad(Math.floor(n/3600)%24)} : {pad(Math.floor(n/60)%60)} : {pad(n%60)}</strong></span>
}
function Portrait({g}){
 const a=games[g]
 return <span className="avatar">{a?<img src={thumbs[a.pic]||art[a.pic]} style={{objectPosition:framed(thumbs[a.pic]||art[a.pic],a.pos)}} alt=""/>:<LayoutGrid size={22}/>}</span>
}
function Rail(){
 const {game,ids,select,popup,catalog}=use()
 return <aside aria-label="游戏切换">{[-1,...ids.filter(g=>catalog.includes(g))].map(g=><button className="game" key={g} aria-pressed={game===g} aria-label={games[g]?.name||'全部游戏'} onClick={()=>select(g)} style={colors(g<0?0:g)}>
 <Portrait g={g}/><span>{games[g]?.short||'全部'}</span></button>)}
 <button className="game add" aria-label="管理游戏" onClick={()=>popup('管理游戏')}><span className="avatar"><Plus size={21}/></span><span>管理</span></button></aside>
}
function Fav({e}){
 const {saved,save,notify}=use(),on=saved.includes(e.id)
 return <Icon label={on?'取消追踪':'追踪活动'} cls={on?'lit':''} aria-pressed={on} go={()=>{save(on?saved.filter(i=>i!==e.id):[...saved,e.id]);notify(on?'已取消追踪':'已加入我的追踪')}}><Bookmark size={18} fill={on?'currentColor':'none'}/></Icon>
}

function OfficialCaption({event,setReplay}){
 const {open}=use()
 if(!event)return <div className="caption"><div className="over"><span/>官网日程</div><h1>暂无活动</h1><div className="subtitle">当前公告里没有可核对起止时间的日程</div><div className="actions"><Btn cls="see" go={()=>setReplay(true)}>查看历史回放<ChevronsRight size={17}/></Btn></div></div>
 return <div className="caption"><div className="over"><span/>{event.tag}</div>
 <h1>{event.characters?.length>1 ? event.characters.map((name,i)=>
  <span className="poolName" key={name}>{name}{i<event.characters.length-1?'、':''}</span>
 ) : event.name}</h1>
 <div className="subtitle">{event.title!==event.name?event.title:(event.update?'版本更新后开启':date(event.start)+' 开启')}</div>
 <Countdown e={event}/>
 <div className="actions"><Btn cls="see" go={()=>open(event)}>查看详情<ChevronsRight size={17}/></Btn><Fav e={event}/></div></div>
}
function Hero(){
 const {game,open,ids,select,events,replay,ongoing,now,setReplay,latest,catalog,shown}=use()
 const touch=useRef()
 function swipe(ev){
  const p=touch.current,q=ev.changedTouches[0];touch.current=null
  const ring=ids.filter(id=>catalog.includes(id))
  if(!p||!q||Math.abs(q.clientX-p.clientX)<55||Math.abs(q.clientY-p.clientY)>35||ring.length<2)return
  select(ring[(ring.indexOf(game)+(q.clientX<p.clientX?1:-1)+ring.length)%ring.length])
 }
 if(game<0)return <div className="overview"><div className="row"><h1>全部游戏</h1><span>{events.filter(ongoing).length} 项进行中</span></div><div className="panels">{shown.map(g=>{
 const a=games[g],list=events.filter(e=>e.g===g&&ongoing(e)).sort(byEnd)
 return <button key={g} style={colors(g)} onClick={()=>select(g)} aria-label={'进入'+a.name}>
 <img alt="" src={art[a.pic]} style={{objectPosition:framed(art[a.pic],a.focus)}}/><div><b>{a.short}</b><span>{list.length?md(calc(list[0].end))+' 最早截止':'暂无进行中活动'}</span></div><ArrowUpRight size={17}/></button>
 })}</div></div>
 const a=games[game],e=replay?featured(events,now,a.pic):latest,Sig=a.symbol
 const poster=e?.hero||art[e?.pic||a.pic]
 return <div className={'rim frame-'+a.frame} onTouchStart={ev=>touch.current=ev.touches.length===1?ev.touches[0]:null} onTouchEnd={swipe}><div className={'hero skin-'+a.frame+(replay?'':' official')+(e?.hero?' illustrated':'')}>
 <div className="painting"><img alt={e?.name||a.name} src={poster} style={{objectPosition:framed(poster,e?.focal||a.focus)}}/></div>
 <div className="vignette"/><svg className="orbital" aria-hidden="true" viewBox="0 0 310 360" fill="none" stroke="currentColor">
 {a.texture==='petals'?<g transform="translate(24 191)">{[0,30,60,90,120,150].map(a=><ellipse key={a} rx="177" ry="67" transform={`rotate(${a})`}/>)}</g>:<g transform="translate(24 190) rotate(-42)"><circle r="149"/><circle r="158" strokeDasharray="1 6" strokeWidth="5"/><circle r="109" strokeDasharray="290 60"/><ellipse rx="230" ry="53"/><circle cx="149" r="5" fill="currentColor"/></g>}
 </svg><div className="register"><Sig size={20}/> {a.name}<i/>{replay?a.version:'国服'}</div>
 {!replay?<OfficialCaption event={e} setReplay={setReplay}/>:<div className="caption"><div className="over"><span/>{e.tag}　·　{a.role}</div>
 <h1>{e.name}<small>{e.en}</small></h1>
 <div className="subtitle">{e.title}</div>
 <Countdown e={e}/>
 <div className="actions"><Btn cls="see" go={()=>open(e)}>查看详情<ChevronsRight size={17}/></Btn><Fav e={e}/></div></div>}
 <div className="reticle" aria-hidden="true"><SymbolMark width={27}/></div><div className="rule" aria-hidden="true"/>
 </div></div>
}
function Mini({e,day,alarm}){
 const {open,rem,game}=use()
 const ending=day===calc(e.end),start=day===calc(e.start),t=start?e.start:e.end
 return <button className="entry" onClick={()=>open(e)}>
 <img src={e.thumb||thumbs[e.pic]||art[e.pic]} alt="" style={{objectPosition:framed(e.thumb||thumbs[e.pic]||art[e.pic],e.focal)}}/>
 <span className="meta"><b>{titleOf(e)}</b><span><i className={'pip p'+e.type}/>{game<0?games[e.g].short+' · ':''}{e.tag}{e.id in rem&&<Bell size={12} fill="currentColor"/>}</span></span>
 <span className="time">{alarm?terms[rem[e.id]]:start&&e.update?'更新后':ending||start?date(t).slice(-5):md(calc(t))}<span>{alarm?'结束前':start?'开启':ending?'结束':'截止'}</span></span><Arrow size={15}/></button>
}
function Month(){
 const {day,pick,events,filters,setFilters,mode,palette,speed,strength,today}=use()
 const {m,year,first,last,monday,turn}=monthGrid(day)
 const all=events.filter(e=>filters[e.type]),active=all.filter(e=>calc(e.start)<=day&&day<=calc(e.end))
 const priority=e=>calc(e.end)===day||calc(e.start)===day?0:1
 active.sort((a,b)=>priority(a)-priority(b)||((calc(a.start)===day?a.start:a.end)-(calc(b.start)===day?b.start:b.end)))
 return <section className="monthly">
 <div className="cosmos"><Atmosphere theme={palette} mode={mode} speed={speed} strength={strength}/><Sky/></div>
 <div className="monthTop"><div className="monthNum"><strong>{pad(m+1)}</strong><div>月<span>{year}</span></div></div>
 <div className="turn"><Icon label="上个月" go={()=>pick(turn(-1))}><ChevronLeft size={17}/></Icon><Btn cls="return" go={()=>pick(today)}>今天</Btn><Icon label="下个月" go={()=>pick(turn(1))}><Arrow/></Icon></div></div>
 <div className="grid" role="group" aria-label="选择日期">
 {Array.from('一二三四五六日').map(n=><small key={n}>{n}</small>)}
 {Array.from({length:Math.ceil((last-monday+1)/7)*7},(_,i)=>monday+i).map(d=>{
 const marks=[...new Set(all.filter(e=>calc(e.start)===d||calc(e.end)===d).map(e=>e.type))].sort()
 return <button key={d} className={(d<first||d>last?'out ':'')+(day===d?'selected':d===today?'today':'')}  aria-label={full(d)} aria-pressed={d===day} onClick={()=>pick(d)}><b>{at(d).getUTCDate()}</b><span>{marks.map(c=><i key={c} className={'pip p'+c}/>)}</span></button>
 })}</div>
 <div className="legend">{['卡池','赠礼','活动'].map((t,i)=><button key={t} aria-pressed={filters[i]} onClick={()=>setFilters(filters.map((v,j)=>i===j?!v:v))}><i className={'pip p'+i}/>{t}</button>)}</div>
 <div className="daylist"><div className="row"><h3>{full(day)} <small>{weekday(day)}</small></h3><span>{active.length} 项日程</span></div>
 <div className="entries" key={day+':'+filters}>{active.length?active.map(e=><Mini key={e.id} e={e} day={day}/>):<div className="empty"><CloudMoon/>{filters.every(Boolean)?'当天没有收录的活动':'暂无匹配活动'}{!filters.every(Boolean)&&<Btn go={()=>setFilters([true,true,true])}>显示全部类型</Btn>}</div>}</div></div></section>
}
function Feed({only=false}){
 const {events,saved,game,open,rem,toggleAlarm,tab,setTab,now,ongoing}=use()
 const items=only?events.filter(e=>saved.includes(e.id)).sort(byEnd):events.filter(tab?e=>e.start>now:ongoing).sort(tab?byStart:byEnd)
 return <section className="feed">
 {only?<h2>我的追踪 <small>{items.length}</small></h2>:<div className="bar">{['即将结束','即将开启'].map((t,i)=><button key={t} onClick={()=>setTab(i)} aria-pressed={tab===i}>{t}<span>{events.filter(i?e=>e.start>now:ongoing).length}</span></button>)}</div>}
 <div className="cards">{items.map(e=>{
 const future=e.start>now,ended=e.end<=now,on=e.id in rem,d=future?e.start:e.end,days=Math.floor((d-now)/86400000)
 return <div className="tile" key={e.id} style={game<0?colors(e.g):{}}>
 <button className="activity" onClick={()=>open(e)}>
 <div className="thumb"><img alt="" src={e.thumb||thumbs[e.pic]||art[e.pic]} style={{objectPosition:framed(e.thumb||thumbs[e.pic]||art[e.pic],e.focal)}}/></div>
 <div className="label"><span><i className={'pip p'+e.type}/>{game<0?games[e.g].short+' · ':''}{e.tag}</span><b>{titleOf(e)}</b></div>
 <div className={'due '+(!ended&&!future&&days<7?'soon':'')}><b>{ended?'已结束':future?md(calc(d))+' 开启':days>0?`剩 ${days} 天`:'不足 1 天'}</b><span>{future&&e.update?'版本更新后':date(d)}</span></div>
 </button>
 {!ended&&<Icon label={(on?'取消':'设置')+e.name+'提醒'} cls={on?'lit':''} aria-pressed={on} go={()=>toggleAlarm(e,2)}><Bell size={17} fill={on?'currentColor':'none'}/></Icon>}
 </div>
 })}</div>
 {!items.length&&<div className="empty"><Bookmark/>{only?'点活动详情中的书签，追踪喜欢的活动。':'暂无新日程'}</div>}</section>
}
function Details({e,close}){
 const {rem,toggleAlarm,setRem,now}=use(),[lead,setLead]=useState(rem[e.id]??2),on=e.id in rem
 return <div className="detail"><div className="poster">
 <img src={e.hero||art[e.cover||e.pic]} alt="" style={{objectPosition:e.hero?framed(e.hero,e.focal):(e.cover?'44% 38%':framed(art[e.cover||e.pic],e.focal))}}/>
 <div className="row"><Icon label="关闭" autoFocus go={close}><X size={18}/></Icon><Fav e={e}/></div>
 <div className="name"><span>{games[e.g].name}　/　{e.tag}</span><h2>{e.name}</h2></div></div>
 <div className="inside"><div className="row"><h3>{e.name===e.title?'活动说明':e.title}</h3><a href={e.url} target="_blank" rel="noreferrer">{e.origin==='notes'?'版本资讯':e.origin==='bilibili'?'官方动态':'查看公告'} <ArrowUpRight size={14}/></a></div>
 <p>{e.desc}</p>
 {(e.also?.length || (e.artSource && e.artSource!==e.url))?<div className="references">
 {e.artSource && e.artSource!==e.url && <a href={e.artSource} target="_blank" rel="noreferrer">配图出处 ↗</a>}
 {e.also?.map((link,i)=><a key={link} href={link} target="_blank" rel="noreferrer">补充来源 {i+1} ↗</a>)}</div>:null}
 <Card className="duration"><div className="row"><small>开始时间</small><small>北京时间</small><small>结束时间</small></div><div className="row dates"><b>{e.update?md(calc(e.start))+' 更新后':date(e.start)}</b><span><i/><Sparkles size={12}/><i/></span><b>{date(e.end)}</b></div></Card>
 {e.end<=now?<Btn cls="cta done" go={close}>已结束 · 返回</Btn>:<>
 <div className="before">结束前提醒</div>
 <div className="choices">{terms.map((t,i)=><button key={i} aria-pressed={lead===i} onClick={()=>{setLead(i);if(on)setRem({...rem,[e.id]:i})}}>{t}</button>)}</div>
 <small className="hint">提醒仅保存在本机，不发送通知</small>
 <Btn cls={'cta '+(on?'done':'')} go={()=>toggleAlarm(e,lead)}>{on?<Check size={18}/>:<Bell size={17}/>}{on?'已设置提醒 · 点击取消':'设置提醒'}</Btn></>}</div></div>
}
function Sources(){
 const {catalog,now}=use()
 return catalog.map(g=>{
  const {id,name}=games[g],{state,checked,problem}=sourceHealth(snapshot,id,now)
  return <section className="sourceInfo" key={id}>
   <div className="row"><h3>{name} · 国服</h3><span>{state.count??state.kept} 项日程</span></div>
   <p>{problem && <strong>{problem} · </strong>}{state.ok?'官网公告':'沿用上次快照'}{state.notes?'、版本长图':''}
    <br/>{checked?'最近成功同步 '+date(Date.parse(checked)):'快照更新 '+date(Date.parse(snapshot.updated))}（北京时间）
    <br/>B 站动态 · {state.bilibili?.ok?'已检查':'暂不可用，未补充新动态'}
    {state.conflicts?.length>0 && <><br/>时间有分歧时优先采用官网公告。</>}
   </p>
  </section>
 })
}
function Sheet({panel,close}){
 const {catalog,palette,theme,custom,setCustom,game,ids,manage,events,rem,mode,choose,strength,setStrength,speed,setSpeed}=use()
 const ref=useRef()
 useEffect(()=>{ref.current.showModal();document.body.style.overflow='hidden';return()=>{document.body.style.overflow=''}},[])
 const list=events.filter(e=>e.id in rem).sort(byEnd)
 return <dialog ref={ref} aria-label={panel.name||panel} onCancel={close} onClick={ev=>{if(ev.target===ref.current)close()}}>
 {typeof panel==='object'?<Details e={panel} close={close}/>:<div className="inside"><div className="row top"><h2>{panel}</h2><Icon label="关闭" autoFocus go={close}><X size={16}/></Icon></div>
 {panel==='管理游戏'&&<><p>选择要在日历中显示的游戏，至少保留一个。</p>{games.map((a,g)=>catalog.includes(g)&&<div key={g} className="pick"><Portrait g={g}/>{a.name}<Toggle title={'显示'+a.name} value={ids.includes(g)} go={v=>manage(g,v)}/></div>)}<Btn cls="cta" go={close}>完成</Btn></>}
 {panel==='我的提醒'&&<><p>{games[game]?.name||'全部游戏'} · 仅保存设置，不会发送通知。</p>{list.length?list.map(e=><Mini key={e.id} e={e} alarm/>):<div className="empty"><Bell/>点活动旁的铃铛即可添加提醒</div>}</>}
 {panel==='数据来源'&&<Sources/>}
 {panel==='我的追踪'&&<Feed only/>}
 {panel==='外观'&&<section className="settings">
 <div className="sample"><Atmosphere theme={palette} mode={mode} speed={speed} strength={strength}/><Sky/><b>{palette.name} · {modes[mode][0]}</b></div>
 <div className="row setting">跟随游戏切换配色<Toggle title="跟随游戏切换配色" value={custom===-1} go={v=>setCustom(v?-1:theme)}/></div>
 <div className="row setting">使用海报取色<Toggle title="使用海报取色" value={custom===-2} go={v=>setCustom(v?-2:-1)}/></div>
 <div className="swatches">{themes.map(({name,light:ice,color:blue,deep:bg},i)=><button key={name} onClick={()=>setCustom(i)} aria-pressed={theme===i}><i style={{background:`linear-gradient(125deg,${ice},${blue} 57%,${bg})`}}>{theme===i&&<Check size={15}/>}</i>{name}</button>)}</div>
 <div className="row setting">动态光效<Toggle title="动态光效" value={mode!==0} go={v=>choose(v?1:0)}/></div>
 <EffectTabs/>{mode!==0&&<><Range label="光效强度" value={strength} onChange={setStrength}/><Range label="流动速度" value={speed} onChange={setSpeed}/></>}
 </section>}</div>}</dialog>
}
function App(){
 const [replay,setReplayState]=useState(location.hash==='#replay')
 const setReplay=next=>{setReplayState(next);const hash=next?'#replay':'';if(location.hash!==hash)history.replaceState(null,'',location.pathname+location.search+hash)}
 useEffect(()=>{const sync=()=>setReplayState(location.hash==='#replay');addEventListener('hashchange',sync);return()=>removeEventListener('hashchange',sync)},[])
 const [clock,tick]=useState(Date.now)
 useEffect(()=>{const t=setInterval(()=>tick(Date.now()),15000);return()=>clearInterval(t)},[])
 const now=replay?Date.parse('2025-09-17T10:08:00+08:00'):clock
 const today=calc(now)
 const catalog=games.flatMap((game,i)=>replay||!game.replayOnly?[i]:[])
 const [pref]=useState(initial),[game,setGame]=useState(pref.game??0),[ids,setIds]=useState((pref.ids||[0,1,2,3]).filter(id=>[0,1,2,3].includes(id))),[savedMode,choose]=useState(pref.mode??1),[strength,setStrength]=useState(pref.strength??55),[speed,setSpeed]=useState(pref.speed??30),[custom,setCustom]=useState(pref.custom??-1),[saved,save]=useState(pref.saved||[]),[rem,setRem]=useState(pref.rem||{}),[day,pick]=useState(today),[filters,setFilters]=useState([true,true,true]),[note,say]=useState(''),[panel,popup]=useState(null),[view,go]=useState(0),[tab,setTab]=useState(0)
 const handle=useRef(null),theme=custom>=0?custom:Math.max(0,game)
 const mode=matchMedia('(prefers-reduced-motion:reduce)').matches?0:savedMode
 useEffect(()=>{try{localStorage.setItem(storage,JSON.stringify({game,ids,mode:savedMode,strength,speed,custom,saved,rem}))}catch{}},[game,ids,savedMode,strength,speed,custom,saved,rem])
 const data=React.useMemo(()=>normalize(replay?replayEvents:snapshot.events,games),[replay])
 const ongoing=e=>e.start<=now&&now<e.end
 const shown=ids.filter(id=>catalog.includes(id))
 useEffect(()=>{
  if(!replay&&!ids.some(id=>catalog.includes(id)))setIds(current=>[...new Set([...current,...catalog])].sort())
  if(game>=0&&(!catalog.includes(game)||!ids.includes(game)))setGame(-1)
 },[replay])
 const events=data.filter(e=>shown.includes(e.g)&&(game<0||e.g===game))
 const latest=featured(events,now)
 const poster=game>=0?games[game].pic:games[shown[0]??0].pic
 const palette=skin(theme,custom,{accent:!replay&&game>=0&&latest?.hero?latest.accent:accents?.[poster]})
 useEffect(()=>{pick(today);setTab(0)},[replay,today])
 function notify(s){say(s);clearTimeout(handle.current);handle.current=setTimeout(()=>say(''),1900)}
 function toggleAlarm(e,n){const copy={...rem},on=e.id in rem;if(on)delete copy[e.id];else copy[e.id]=n;setRem(copy);notify(on?'已取消提醒':`已保存结束前 ${terms[n]}提醒 · 仅本机演示`)}
 function select(g){setGame(g);window.scrollTo(0,0)}
 function manage(g,on){const next=on?[...new Set([...ids,g])].sort():ids.filter(v=>v!==g);if(!next.filter(id=>catalog.includes(id)).length)return;setIds(next);if(!on&&game===g)select(-1)}
 const toast=note?<div className="notice" role="status"><Check size={16}/>{note}</div>:null
 return <C.Provider value={{catalog,shown,palette,replay,setReplay,latest,today,now,ongoing,theme,custom,setCustom,mode,choose,strength,setStrength,speed,setSpeed,game,ids,manage,select,events,saved,save,rem,setRem,toggleAlarm,day,pick,filters,setFilters,open:popup,popup,notify,tab,setTab}}>
 <div className={'stage v'+view} style={colors(palette)}>
 <div className="galaxy" aria-hidden="true"/><div className="shell">
 <header><div className="logo"><SymbolMark width={38}/><b>潮序</b><span>TIDEFORM</span></div>
 <button className="stamp" onClick={()=>setReplay(!replay)} aria-label={replay?'返回官网日程':'查看历史回放'}><CalendarClock size={16}/>{at(today).getUTCFullYear()}.{md(today)} <span>{replay?'回放 · 返回今天':'官网 · 查看回放'}</span></button>
 <div className="tools"><Btn cls="desktop" go={()=>popup('我的追踪')}><Bookmark size={17}/>我的追踪</Btn>
 {!replay&&<Icon label="数据来源" cls={shown.some(g=>sourceHealth(snapshot,games[g].id,now).problem)?'has issue':''} go={()=>popup('数据来源')}><History size={18}/></Icon>}
 <Icon label="我的提醒" cls={events.some(e=>e.id in rem)?'has':''} go={()=>popup('我的提醒')}><Bell size={18}/></Icon><Icon label="外观" cls="desktop" go={()=>popup('外观')}><Palette size={18}/></Icon></div></header>
 <div className="workspace"><Rail/><main className="primary" key={game}><Hero key={String(replay)}/><Feed/></main><Month key={'m'+game}/><div className="tracked"><Feed only/></div></div>
 <nav>{icons.map(([t,I],i)=><Btn key={t} aria-pressed={view===i} go={()=>{if(i===3)popup('外观');else{go(i);window.scrollTo(0,0)}}}><I size={20}/>{t}</Btn>)}</nav>
 </div>{panel!==null&&<Sheet key={panel.id??panel} panel={panel} close={()=>popup(null)}/>}{!panel&&toast}
 </div></C.Provider>
}
createRoot(document.querySelector('#root')).render(<App/>)
