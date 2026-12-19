import {AudioLines, Feather, Orbit, Waves} from 'lucide-react'

export const games=[
 {id:'wuwa',name:'鸣潮',short:'鸣潮',version:'2.6',pic:'main',pos:'67% 28%',focus:'66% 27%',role:'气动 · 臂铠',symbol:Waves,
  frame:'lunar',texture:'orbit',typeface:'serif',shader:1,speed:30,theme:0},
 {id:'genshin',name:'原神',short:'原神',version:'月之一',pic:'lauma',pos:'45% 24%',focus:'46% 19%',role:'草 · 法器',symbol:Feather,
  frame:'bloom',texture:'petals',typeface:'serif',shader:2,speed:20,theme:1},
 {id:'hsr',name:'崩坏：星穹铁道',short:'星穹铁道',version:'3.5',pic:'cerydra',pos:'52% 34%',focus:'48% 28%',role:'风 · 同谐',symbol:Orbit,
  frame:'orbit',texture:'orbit',typeface:'serif',shader:2,speed:42,theme:2,replayOnly:true},
 {id:'zzz',name:'绝区零',short:'绝区零',version:'2.2',pic:'seed',pos:'45% 20%',focus:'44% 21%',role:'电 · 强攻',symbol:AudioLines,
  frame:'signal',texture:'stripes',typeface:'display',shader:1,speed:58,theme:3,replayOnly:true},
]
export const themes=[
 {name:'月白',light:'#b5e5ff',color:'#679eff',deep:'#101c34',tint:0},
 {name:'薄荷',light:'#a4f4d2',color:'#2fbea3',deep:'#0e2728',tint:-60},
 {name:'暮紫',light:'#dfc9ff',color:'#9d7eff',deep:'#251c39',tint:49},
 {name:'琥珀',light:'#ffda89',color:'#ff873d',deep:'#332117',tint:177}
]
export function skin(index,custom,poster){
 const preset=themes[index]
 if(custom!==-2||!/^#[a-f0-9]{6}$/i.test(poster?.accent))return preset
 // Blend the extracted hue towards white for text, never use raw poster RGB as foreground.
 const mix=(target,weight)=>'#'+poster.accent.slice(1).match(/../g)
  .map(channel=>Math.round(parseInt(channel,16)*(1-weight)+target*weight).toString(16).padStart(2,'0')).join('')
 return {...preset,name:'海报取色',light:mix(255,.68),color:mix(255,.23),deep:mix(10,.82)}
}
export function colors(theme) {
 const {light,color,deep}=typeof theme==='number'?themes[games[theme].theme]:theme
 return {'--ice':light,'--blue':color,'--ink':deep}
}
