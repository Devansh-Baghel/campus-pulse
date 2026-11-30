'use client';
import { Monitor, Presentation, Inbox } from 'lucide-react';
import type { ReactNode } from 'react';
import { motion } from 'motion/react';

export const equipmentLabel = (type:string) => type === 'pc' ? 'PC' : 'Touchscreen board';
export const percent = (n:number|null|undefined) => n == null ? '—' : `${(n * 100).toFixed(1)}%`;
export const timestamp = (value:string) => new Date(value).toLocaleString('en-GB', {timeZone:'UTC',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'}) + ' UTC';
export const virtualTime = (minute:number) => `Day ${Math.floor(minute / 1440) + 1} · ${String(Math.floor(minute % 1440 / 60)).padStart(2,'0')}:${String(minute % 60).padStart(2,'0')}`;
export type Action = (fn:()=>Promise<unknown>, message?:string)=>Promise<boolean>;
export function DeviceIcon({type,size=20}:{type:string;size?:number}) { return type === 'pc' ? <Monitor size={size}/> : <Presentation size={size}/>; }
export function Badge({status}:{status:string}) {
  const labels:Record<string,string> = {low:'Low risk',medium:'Medium risk',high:'High risk',open:'Needs review',acknowledged:'In progress',resolved:'Resolved',unknown:'Awaiting readings'};
  return <span className={`badge ${status}`}>{labels[status] || status}</span>;
}
export function Panel({title,description,kicker,children,action,className=''}:{title:string;description?:string;kicker?:string;children:ReactNode;action?:ReactNode;className?:string}) {
  // Fluid, interruptible spring entrance (critically damped, no overshoot).
  // MotionConfig reducedMotion="user" suppresses it for reduced-motion users.
  return <motion.section className={`panel ${className}`}
    initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} transition={{type:'spring',bounce:0,duration:0.42}}>
    <header className="panel-head"><div>{kicker&&<span className="eyebrow">{kicker}</span>}<h2>{title}</h2>{description&&<p>{description}</p>}</div>{action}</header>{children}</motion.section>;
}
export function Empty({title,children,action}:{title:string;children:ReactNode;action?:ReactNode}) {
  return <div className="empty"><span className="empty-icon"><Inbox size={26}/></span><h3>{title}</h3><p>{children}</p>{action}</div>;
}
export function Stat({label,value,detail,icon,tone=''}:{label:string;value:string;detail:string;icon:ReactNode;tone?:string}) {
  return <div className={`stat ${tone}`}><div className="stat-label">{label}<span>{icon}</span></div><strong>{value}</strong><p>{detail}</p></div>;
}
