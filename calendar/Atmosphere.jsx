import React,{useState as state,useEffect} from 'react'
import {Shader,Aurora,FlowingGradient} from 'shaders/react'
let support
function canRender(){
 return support??=(navigator.gpu?.requestAdapter({powerPreference:'low-power'}).then(a=>!!a&&!a.info?.isFallbackAdapter).catch(()=>false)??Promise.resolve(false))
}
export function Atmosphere({theme,mode,strength,speed}){
 const [rendered,ready]=state(false), [unsupported,fail]=state(false)
 const [gpu,enable]=state(false)
 useEffect(()=>{if(mode&&!gpu)canRender().then(enable);if(!mode)ready(false)},[mode,gpu])
 const {light,color,deep,tint}=theme
 const power=strength/100
 return <div className={'atmos '+(mode===2?'polar':'')} data-layer={mode===0?'off':rendered?'webgpu':'css'} aria-hidden="true" style={{opacity:mode?power:0,'--time':(17-speed*.135)+'s','--tint':tint+'deg'}}>
  {mode>0 && <><div className={'backup '+(!rendered?'flow':'')} style={{opacity:rendered?.09:.8,}}/>
   {gpu&&!unsupported&&<Shader disableTelemetry onReady={()=>ready(true)} onUnavailable={()=>{fail(true);ready(false)}} style={{position:'absolute',inset:0,width:'100%',height:'100%',opacity:rendered?1:0}}>
     {mode===1?<FlowingGradient colorSpace="linear" colorA="#050d22" colorB={color} colorC={deep} colorD={light} speed={.02+speed/34} distortion={.7}/>:<Aurora colorA={color} colorB={light} colorC="#9570ff" intensity={87} speed={.2+speed/16} height={140} center={{x:.55,y:.2}}/>}
    </Shader>}
  </>}
 </div>
}
export function Sky(){const id=React.useId();
 return <svg className="sky" width="100%" height="100%" viewBox="0 0 400 340" aria-hidden="true">
 <defs><radialGradient id={id+'luna'} cx="20%" cy="18%" r="90%"><stop offset="0" stopColor="#fff"/><stop offset=".48" stopColor="var(--ice)"/><stop offset="1" stopColor="var(--blue)"/></radialGradient>
 <filter id={id+'dust'} x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".074" numOctaves="5" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter>
 <clipPath id={id+'disk'}><circle r="31" cx="283" cy="104"/></clipPath></defs>
 {Array.from({length:98},(_,i)=><circle key={i} cx={(Math.cos(i*189)+1)*197} cy={(i*31.491)%250} r={.35+(i*3.141%1)*.7} fill="white" opacity={.24+(i%6)*.1}/>)}
 <g transform="rotate(-17 283 104)" fill="none" stroke="var(--ice)" strokeWidth=".6">
 {[60,81,134,182].map((r,i)=><ellipse key={r} cx="283" cy="104" rx={r} ry={r*.31} opacity={.57-.08*i} strokeDasharray={i===2?'1 3':''}/>)}
 <circle fill="var(--ice)" cx="201" cy="104" r="2"/><circle cx="343" cy="104" r="5"/></g>
 <circle cx="283" cy="104" r="31" fill={`url(#${id}luna)`}/><g clipPath={`url(#${id}disk)`}><rect x="251" y="72" width="65" height="65" filter={`url(#${id}dust)`} opacity=".48" style={{mixBlendMode:'multiply'}}/><circle cx="299" cy="103" r="30" fill="#11224b" opacity=".39"/></g>
 <g fill="none" stroke="var(--ice)" strokeWidth=".65"><path d="M250 117q44 5 86-27"/><circle cx="292" cy="71" r="2.3" fill="white"/></g>
 <path fill="white" d="M318 55l1.3 8L325 64l-5.7 1-1.3 8-1.3-8-5.7-1 5.7-1Z"/></svg>
}
