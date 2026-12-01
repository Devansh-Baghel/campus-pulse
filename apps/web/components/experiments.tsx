'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Download, FlaskConical, Play, Square, CheckCircle2 } from 'lucide-react';
import { api } from '../lib/api';
import type { Experiment } from '../lib/types';
import { Comparison } from './charts';
import { Badge, Empty, Panel } from './ui';

const policies:Record<string,string>={fixed_threshold:'Fixed thresholds',health_if_fixed:'Health + anomaly · fixed',health_if_adaptive:'Health + anomaly · adaptive'};
const shortNames:Record<string,string>={fixed_threshold:'Threshold',health_if_fixed:'Fixed AI',health_if_adaptive:'Adaptive'};
const cases:Record<string,string>={study:'Main study · gradual faults',TC1:'TC1 · Healthy operation',TC2:'TC2 · Gradual degradation',TC3:'TC3 · Transient spikes',TC4:'TC4 · Moderate abrupt faults',TC5:'TC5 · Severe abrupt faults',TC6:'TC6 · Non-fault load increase'};
const number=(n:number|null|undefined,digits=2)=>n==null?'—':n.toLocaleString(undefined,{maximumFractionDigits:digits});

export function Experiments({onError,readOnly=false}:{onError:(message:string)=>void;readOnly?:boolean}) {
  const [jobs,setJobs]=useState<Experiment[]>([]),[selected,setSelected]=useState<Experiment|null>(null);
  const [kind,setKind]=useState('study'),[full,setFull]=useState(false),[pending,setPending]=useState(false),[caseId,setCase]=useState('study');
  const [loading,setLoading]=useState(true),[loadError,setLoadError]=useState('');
  const selectedId=useRef(''),generation=useRef(0);
  const refresh=useCallback(async()=>{
    const ticket=++generation.current;
    try{
      const list=await api<Experiment[]>('/experiments');
      if(ticket!==generation.current)return;
      setJobs(list);
      const id=selectedId.current||list[0]?.id;
      if(id){selectedId.current=id;const result=await api<Experiment>(`/experiments/${id}`);if(ticket===generation.current&&selectedId.current===id)setSelected(result);}
      setLoadError('');
    }catch(e){if(ticket===generation.current)setLoadError(e instanceof Error?e.message:'Could not load experiment history.');}
    finally{if(ticket===generation.current)setLoading(false);}
  },[]);
  useEffect(()=>{void refresh();const timer=setInterval(()=>void refresh(),3000);return()=>{clearInterval(timer);generation.current++;};},[refresh]);
  async function start(){
    setPending(true);onError('');
    try{const startSeed=kind==='study'?1:31;const seeds=Array.from({length:full?30:1},(_,i)=>startSeed+i);const job=await api<{id:string}>('/experiments',{kind,seeds});selectedId.current=job.id;setSelected(null);setCase(kind==='study'?'study':'TC1');await refresh();}
    catch(e){onError((e as Error).message);}finally{setPending(false);}
  }
  async function jobAction(action:'resume'|'cancel'){
    if(!selected)return;
    setPending(true);onError('');
    try{await api(`/experiments/${selected.id}/${action}`,{});await refresh();}catch(e){onError((e as Error).message);}finally{setPending(false);}
  }
  const active=jobs.some(j=>['running','queued'].includes(j.status));
  const available=Object.keys(selected?.result?.summary||{});
  const activeCase=available.includes(caseId)?caseId:available[0];
  const summary=selected?.result?.summary?.[activeCase];
  const adaptive=summary?.health_if_adaptive;
  const delay=activeCase==='TC4'||activeCase==='TC5';
  const comparison=summary?Object.entries(summary).map(([key,m])=>({name:shortNames[key]||key,messages:m.mean_messages,lead:m.mean_lead_hours,delay:m.mean_detection_delay_minutes})):[];
  function download(){
    if(!selected)return;
    const blob=new Blob([JSON.stringify(selected,null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=`campus-experiment-${selected.id}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  return <>
    <div className="research-intro"><FlaskConical size={27}/><div><h2>Test the policy, not just the dashboard.</h2><p>Each policy receives identical signals. Compare fault detection, warning time, and transmission volume.</p><small>Computed simulation results · not exact paper reproduction or hardware validation</small></div></div>
    <div className="experiment-layout"><Panel title="Run an experiment" description="Start with one seed to check the workflow."><div className="panel-body"><fieldset disabled={readOnly||pending||active}><label>Study<select value={kind} onChange={e=>setKind(e.target.value)}><option value="study">Main study · 20 devices, 8 faults</option><option value="scenarios">Scenario suite · TC1–TC6</option></select></label><label>Evaluation size<select value={String(full)} onChange={e=>setFull(e.target.value==='true')}><option value="false">Quick check · one seed</option><option value="true">Full evaluation · 30 seeds</option></select></label></fieldset>
      <div className="run-spec"><div><span>Calibration</span><strong>24 simulated hours</strong></div><div><span>Evaluation</span><strong>13 simulated days</strong></div><div><span>Seeds</span><strong>{kind==='study'?(full?'1–30':'1'):(full?'31–60':'31')}</strong></div><div><span>Saved work units</span><strong>{(full?30:1)*(kind==='study'?1:6)} seed / case pairs</strong></div></div>
      <button className="button primary full-width" disabled={pending||active||readOnly} onClick={start}><Play size={16}/>{pending?'Submitting…':active?'An experiment is running':'Run experiment'}</button><p className="field-help">{full?'Full evaluations take longer. You can leave this page and return to the saved results.':'Jobs save after each seed and case. You can leave this page while a job runs.'}</p>
    </div></Panel><Panel title="Experiment history" description="Select a run to inspect its results or continue unfinished work." action={<span className="subtle-pill">{jobs.length} runs</span>}>
      {loadError?<div className="inline-error" role="alert">{loadError}<button className="button" onClick={()=>void refresh()}>Retry</button></div>:loading?<div className="empty" role="status">Loading experiment history…</div>:jobs.length?<div className="jobs">{jobs.map(j=><button key={j.id} aria-pressed={selectedId.current===j.id} onClick={()=>{selectedId.current=j.id;setSelected(null);void refresh();}} className="job"><span className="job-icon">{j.status==='completed'?<CheckCircle2 size={20}/>:<FlaskConical size={20}/>}</span><span className="grow"><strong>{j.request.kind==='study'?'Main study':'Scenario suite'} · {j.request.seeds.length} seed{j.request.seeds.length===1?'':'s'}</strong><small>{new Date(j.created_at).toLocaleString()}</small><span className="progress" role="progressbar" aria-label="Completed experiment units" aria-valuemin={0} aria-valuemax={j.total} aria-valuenow={j.progress}><i style={{width:`${j.total?100*j.progress/j.total:0}%`}}/></span></span><span className="job-status"><Badge status={j.status}/><small>{j.progress} / {j.total} complete</small></span></button>)}</div>:<Empty title="No experiments yet">Run a quick check to compare all three monitoring policies.</Empty>}
    </Panel></div>
    {selected&&<Panel title={selected.request.kind==='study'?'Monitoring policy comparison':'Scenario comparison'} kicker={`Results · ${selected.status}`} action={<div className="button-row">{['running','queued'].includes(selected.status)&&<button className="button" disabled={readOnly||pending} onClick={()=>void jobAction('cancel')}><Square size={15}/>Stop job</button>}{['interrupted','cancelled','failed'].includes(selected.status)&&<button className="button" disabled={readOnly||pending||active} onClick={()=>void jobAction('resume')}><Play size={15}/>Resume job</button>}<button className="button" disabled={!selected.progress} onClick={download}><Download size={16}/>Export JSON</button></div>}>
      {selected.error&&<p className="inline-error">{selected.error}</p>}
      {selected.status!=='completed'&&selected.progress>0&&<p className="section-note">Partial results: {selected.progress} of {selected.total} work units are complete. Export includes only saved results.</p>}
      {summary?<div className="panel-body"><label className="case-select">Result cohort<select value={activeCase} onChange={e=>setCase(e.target.value)}>{available.map(c=><option key={c} value={c}>{cases[c]||c}</option>)}</select></label>
        {adaptive&&<div className="result-highlights"><div><span>Adaptive detections</span><strong>{adaptive.true_positives} <small>/ {adaptive.true_positives+adaptive.false_negatives} faults</small></strong></div><div><span>Fewer transmissions</span><strong>{number(adaptive.communication_reduction_percent,1)}%</strong></div><div><span>{delay?'Mean detection delay':'Mean early warning'}</span><strong>{number(delay?adaptive.mean_detection_delay_minutes:adaptive.mean_lead_hours)} <small>{delay?'min':'hours'}</small></strong></div></div>}
        <div className="two-col research-charts"><section><h3>Transmitted readings</h3><p>Mean count per run. Lower means fewer transmissions.</p><Comparison data={comparison} field="messages" unit="messages"/></section><section><h3>{delay?'Fault detection delay':'Early-warning lead time'}</h3><p>{delay?'Time from fault onset to detection.':'Time from detection to simulated failure.'}</p>{comparison.some(d=>(delay?d.delay:d.lead)!=null)?<Comparison data={comparison} field={delay?'delay':'lead'} unit={delay?'minutes':'hours'}/>:<div className="empty chart-empty">No applicable timing observations in this result.</div>}</section></div>
        <div className="table-scroll"><table><caption className="sr-only">Computed policy metrics for {cases[activeCase]}</caption><thead><tr><th>Policy</th><th>Detected</th><th>Missed</th><th>False positives</th><th>Precision</th><th>Recall</th><th>F1</th><th>Fewer transmissions</th></tr></thead><tbody>{Object.entries(summary).map(([key,m])=><tr key={key} className={key==='health_if_adaptive'?'highlight-row':''}><td><strong>{policies[key]||key}</strong></td><td>{m.true_positives}</td><td>{m.false_negatives}</td><td>{m.false_positives}</td><td>{number(m.precision,3)}</td><td>{number(m.recall,3)}</td><td>{number(m.f1,3)}</td><td>{number(m.communication_reduction_percent,1)}%</td></tr>)}</tbody></table></div>
        <details className="advanced"><summary>How to interpret these metrics</summary><dl className="metric-glossary"><div><dt>Precision</dt><dd>True detections divided by true detections plus false-positive asset runs.</dd></div><div><dt>Recall</dt><dd>The fraction of simulated faults detected before failure or the evaluation end.</dd></div><div><dt>F1</dt><dd>A combined measure of precision and recall. Undefined values appear as —.</dd></div><div><dt>False positives</dt><dd>Asset runs with an alert before a fault or with no fault. Not a count of individual alerts.</dd></div><div><dt>Uncertainty</dt><dd>New exports include seed-based confidence intervals when at least two runs are available. One seed is a workflow check, not a robust evaluation.</dd></div></dl></details>
        <p className="section-note">Experiments use the documented research defaults, independently of interactive session settings. TC2 uses a separate 30-device fault cohort. TC3 distinguishes spike observation from persistent alerts.</p>
      </div>:<Empty title={['running','queued'].includes(selected.status)?'Computing the first result':'No completed work units'}>{['running','queued'].includes(selected.status)?'This page updates automatically as each seed and case finishes.':'Resume a compatible interrupted job or start a new experiment.'}</Empty>}
    </Panel>}
  </>;
}
