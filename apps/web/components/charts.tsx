'use client';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { Observation } from '../lib/types';

export function Trend({history, field='health', color='#087f72', unit='', domain}: {history:Observation[];field?:string;color?:string;unit?:string;domain?:[number,number]}) {
  if (!history.length) return <div className="empty chart-empty">Advance the simulation to collect observations.</div>;
  const data = history.map(o=>({time:Date.parse(o.telemetry.timestamp),value:field==='health'?o.state.health*100:field==='interval'?o.state.interval_minutes:o.telemetry.readings[field as keyof typeof o.telemetry.readings]}));
  const gradient = `g-${field}`;
  return <div className="chart" role="img" aria-label={`${field} time series, ${history.length} observations`}><ResponsiveContainer width="100%" height="100%"><AreaChart data={data} margin={{top:12,right:12,bottom:0,left:-20}}>
    <defs><linearGradient id={gradient} x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={color} stopOpacity={.18}/><stop offset="100%" stopColor={color} stopOpacity={0}/></linearGradient></defs>
    <CartesianGrid vertical={false} stroke="#e9eeef" strokeDasharray="3 4"/><XAxis dataKey="time" type="number" domain={['dataMin','dataMax']} tickFormatter={t=>new Date(t).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',timeZone:'UTC'})} minTickGap={45} tick={{fontSize:12}} axisLine={false} tickLine={false}/>
    <YAxis domain={domain || ['auto','auto']} tick={{fontSize:12}} axisLine={false} tickLine={false} tickFormatter={v=>Number(v).toFixed(0)}/><Tooltip labelFormatter={v=>new Date(Number(v)).toLocaleString('en-GB',{timeZone:'UTC'})+' UTC'} formatter={v=>[`${Number(v).toFixed(2)}${unit}`,field.replaceAll('_',' ')]} contentStyle={{borderRadius:10,borderColor:'#dbe4e5',fontSize:14}}/>
    <Area type="linear" dataKey="value" stroke={color} strokeWidth={2} fill={`url(#${gradient})`} isAnimationActive={false}/>
  </AreaChart></ResponsiveContainer></div>;
}

export function Comparison({data, field, unit}: {data:Record<string,string|number|null>[];field:string;unit:string}) {
  return <div className="chart" role="img" aria-label={`Comparison of ${field}`}><ResponsiveContainer width="100%" height="100%"><BarChart data={data} margin={{left:-12,right:12,top:8,bottom:8}}><CartesianGrid vertical={false} stroke="#edf0f2"/><XAxis dataKey="name" tick={{fontSize:12}} axisLine={false} tickLine={false}/><YAxis tick={{fontSize:12}} axisLine={false} tickLine={false}/><Tooltip formatter={v=>[`${Number(v).toLocaleString(undefined,{maximumFractionDigits:2})} ${unit}`,field]} cursor={{fill:'#f0f6f5'}}/><Bar dataKey={field} fill="#138778" radius={[5,5,0,0]} maxBarSize={64}/></BarChart></ResponsiveContainer></div>;
}
