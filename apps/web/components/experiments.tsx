'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Download, FlaskConical, Play, Square } from 'lucide-react';
import { api } from '../lib/api';
import type { Experiment } from '../lib/types';
import { Comparison } from './charts';

const policyNames:Record<string,string> = {fixed_threshold:'Fixed threshold',health_if_fixed:'Health + IF, fixed',health_if_adaptive:'Proposed adaptive'};
const shortNames:Record<string,string> = {fixed_threshold:'Threshold',health_if_fixed:'Fixed AI',health_if_adaptive:'Adaptive'};
const cases:Record<string,string>={study:'Main gradual-fault study',TC1:'TC1 · Healthy operation',TC2:'TC2 · Gradual degradation',TC3:'TC3 · Transient spikes',TC4:'TC4 · Moderate abrupt faults',TC5:'TC5 · Severe abrupt faults',TC6:'TC6 · Permanent load increase'};
const number=(n:number|null|undefined,digits=2)=>n==null?'—':n.toLocaleString(undefined,{maximumFractionDigits:digits});

export function Experiments({onError}:{onError:(message:string)=>void}) {
  const [jobs,setJobs]=useState<Experiment[]>([]),[selected,setSelected]=useState<Experiment|null>(null),[kind,setKind]=useState('study'),[full,setFull]=useState(false),[pending,setPending]=useState(false),[caseId,setCase]=useState('study');
  const selectedId=useRef('');
  const refresh=useCallback(async()=>{
    try{
      const list=await api<Experiment[]>('/experiments');setJobs(list);
      const id=selectedId.current||list[0]?.id;
      if(id){selectedId.current=id;const result=await api<Experiment>(`/experiments/${id}`);setSelected(result);}
    }catch(e){onError(e instanceof Error?e.message:'Failed to load experiments');}
  },[onError]);
  useEffect(()=>{refresh();const timer=setInterval(refresh,3000);return()=>clearInterval(timer);},[refresh]);
  const start=async()=>{
    setPending(true);onError('');
    try{
      const startSeed=kind==='study'?1:31;
      const seeds=Array.from({length:full?30:1},(_,i)=>startSeed+i);
      const job=await api<{id:string}>('/experiments',{kind,seeds});selectedId.current=job.id;setCase(kind==='study'?'study':'TC1');await refresh();
    }catch(e){onError(e instanceof Error?e.message:'Failed to start experiment');}finally{setPending(false);}
  };
  const select=async(id:string)=>{selectedId.current=id;await refresh();};
  const available=Object.keys(selected?.result?.summary||{});
  const activeCase=available.includes(caseId)?caseId:available[0];
  const summary=selected?.result?.summary?.[activeCase];
  const comparison=summary?Object.entries(summary).map(([key,m])=>({name:shortNames[key],messages:m.mean_messages,lead:m.mean_lead_hours,delay:m.mean_detection_delay_minutes})):[];
  const active=jobs.some(j=>j.status==='running'||j.status==='queued');
  function download(){
    if(!selected)return;
    const blob=new Blob([JSON.stringify(selected,null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=`campus-experiment-${selected.id}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  return <>
    <div className="research-intro panel"><span className="large-icon"><FlaskConical size={27}/></span><div><h2>From an idea to measurable evidence.</h2><p>Three monitoring policies. Identical signals. Actual computed results.</p><small>Simulator assumptions differ where the source documents omit details. These runs do not claim exact reproduction or hardware validation.</small></div><span className="subtle-pill">REPRODUCIBLE RESEARCH</span></div>
    <div className="experiment-layout"><section className="panel"><div className="panel-head"><div><span className="eyebrow">EXPERIMENT RUNNER</span><h2>Configure a run</h2></div></div><div className="panel-body"><label>Experiment suite<select value={kind} onChange={e=>setKind(e.target.value)}><option value="study">Main study · 20 assets, 8 faults</option><option value="scenarios">All six cases · TC1–TC6</option></select></label><label>Evaluation scope<select value={String(full)} onChange={e=>setFull(e.target.value==='true')}><option value="false">One seeded run</option><option value="true">30 independent seeded runs</option></select></label><div className="run-spec"><span>Calibration<strong>24 hours</strong></span><span>Evaluation<strong>13 days</strong></span><span>Seeds<strong>{kind==='study'?(full?'1–30':'1'):(full?'31–60':'31')}</strong></span><span>Policies<strong>3 matched comparisons</strong></span></div><button className="button primary full-width" disabled={pending||active} onClick={start}><Play size={16}/>{pending?'Submitting…':active?'Experiment running':'Run experiment'}</button><p className="section-note">Jobs run in the background. Completed units are saved after each seed/case. Cancellation takes effect between assets. Scenario cohorts use fresh seeds.</p></div></section>
      <section className="panel"><div className="panel-head"><div><span className="eyebrow">PERSISTENT JOB HISTORY</span><h2>Experiment runs</h2></div><span className="subtle-pill">{jobs.length} jobs</span></div><div className="jobs">{jobs.length?jobs.map(j=><button key={j.id} onClick={()=>select(j.id)} className={`job ${selected?.id===j.id?'selected':''}`}><span className="job-icon"><FlaskConical size={20}/></span><span className="grow"><strong>{j.request.kind==='study'?'Main study':'TC1–TC6 suite'} · {j.request.seeds.length} seed{j.request.seeds.length!==1?'s':''}</strong><small>{new Date(j.created_at).toLocaleString()} · {j.id.slice(0,8)}</small><span className="progress"><i style={{width:`${100*j.progress/j.total}%`}}/></span></span><span><span className={`badge ${j.status}`}>{j.status}</span><small>{j.progress} / {j.total} units</small></span></button>):<div className="empty"><FlaskConical size={30}/><h3>Your first experiment starts here.</h3><p>Run a seeded comparison to see computed metrics.</p></div>}</div></section></div>
    {selected&&<section className="panel"><div className="panel-head"><div><span className="eyebrow">COMPUTED RESULTS · {selected.status.toUpperCase()}</span><h2>{selected.request.kind==='study'?'Monitoring policy comparison':'Scenario comparison'}</h2></div><div className="button-row">{['running','queued'].includes(selected.status)&&<button className="button" onClick={async()=>{try{await api(`/experiments/${selected.id}/cancel`,{});await refresh();}catch(e){onError((e as Error).message);}}}><Square size={15}/>Cancel job</button>}<button className="button" onClick={download}><Download size={16}/>Export JSON</button></div></div>{selected.error&&<div className="banner error">{selected.error}</div>}{summary?<div className="panel-body"><label className="case-select">Result cohort<select value={activeCase} onChange={e=>setCase(e.target.value)}>{available.map(c=><option key={c} value={c}>{cases[c]||c}</option>)}</select></label><div className="two-col"><div><h3>Mean transmitted messages per run</h3><Comparison data={comparison} field="messages" unit="messages"/></div><div><h3>{activeCase==='TC4'||activeCase==='TC5'?'Mean fault detection delay':'Mean early-warning lead time'}</h3>{comparison.some(d=>(activeCase==='TC4'||activeCase==='TC5'?d.delay:d.lead)!=null)?<Comparison data={comparison} field={activeCase==='TC4'||activeCase==='TC5'?'delay':'lead'} unit={activeCase==='TC4'||activeCase==='TC5'?'minutes':'hours'}/>:<div className="empty chart-empty">This non-fault cohort has no early-warning lead time.</div>}</div></div><div className="table-scroll"><table><thead><tr><th>Monitoring policy</th><th>Precision</th><th>Recall</th><th>F1</th><th>False alarms</th><th>Missed faults</th><th>Message reduction</th></tr></thead><tbody>{Object.entries(summary).map(([key,m])=><tr key={key}><td><strong>{policyNames[key]}</strong></td><td>{number(m.precision,3)}</td><td>{number(m.recall,3)}</td><td>{number(m.f1,3)}</td><td>{m.false_positives}</td><td>{m.false_negatives}</td><td>{number(m.communication_reduction_percent,1)}%</td></tr>)}</tbody></table></div><p className="section-note">Detection counts are pooled at asset level; message volumes and savings are averaged per run. Undefined ratios are shown as —. Research jobs use the paper’s default algorithm parameters.</p></div>:<div className="empty">{selected.status==='running'||selected.status==='queued'?'Processing the first cohort… results will appear as units finish.':'No completed cohorts available in this job.'}</div>}</section>}
  </>;
}
