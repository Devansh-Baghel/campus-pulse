'use client';
import Link from 'next/link';
import { useState } from 'react';
import { Bell, CheckCircle2, FlaskConical, Pause, Play, ShieldCheck, Clock3 } from 'lucide-react';
import { api } from '../lib/api';
import type { Alert, Status, Twin } from '../lib/types';
import { Action, Badge, Empty, Panel, percent, timestamp, virtualTime } from './ui';

const scenarios = [
  {value:'gradual',label:'Gradual degradation',description:'Signals worsen over the chosen duration until the simulated device stops transmitting.'},
  {value:'moderate',label:'Moderate fault',description:'Introduce a sustained, moderate change. Compare how quickly the detector responds.'},
  {value:'severe',label:'Severe fault',description:'Introduce a large, sustained change. Advance time to observe the health score and alert.'},
  {value:'transient',label:'One-minute spike',description:'A short spike may fall between samples. Three consecutive flagged readings are needed for an alert.'},
  {value:'load_increase',label:'Non-fault load increase',description:'Simulate a 15% load change. The fixed calibration baseline can flag this healthy operating change.'},
  {value:'healthy',label:'Healthy operation',description:'Leave the current signal unchanged. This does not repair a fault already injected.'},
];

export function PlaybackControls({status,disabled,action}:{status:Status;disabled:boolean;action:Action}) {
  const [speed,setSpeed]=useState(status.speed);
  return <Panel title="Advance virtual time" description="Control when the simulated devices generate new readings." kicker="Playback">
    <div className="clock-display"><span className="field-caption">Simulation clock</span><strong>{virtualTime(status.minute)}</strong><span className={`badge ${status.running?'running':'unknown'}`}>{status.completed?'14-day session complete':status.running?'Playing':'Paused'}</span></div>
    <div className="control-row"><label>Playback speed<select value={speed} disabled={disabled||status.running} onChange={e=>setSpeed(Number(e.target.value))}>{[1,10,60,100].map(n=><option key={n} value={n}>{n} simulated min / tick</option>)}</select></label><button className="button primary" disabled={disabled||status.completed} onClick={()=>action(()=>api('/simulation/playback',{running:!status.running,speed}),status.running?'Playback paused.':'Playback started.')} >{status.running?<Pause size={17}/>:<Play size={17}/>} {status.running?'Pause playback':'Start playback'}</button></div>
    <div className="step-controls"><span className="field-caption">Or advance in steps</span><div className="button-row">{[1,60,1440].map(n=><button className="button" key={n} disabled={disabled||status.running||status.completed} onClick={()=>action(()=>api('/simulation/advance',{minutes:n}),`Advanced ${n===1440?'one day':n===60?'one hour':'one minute'} of simulated time.`)}>Advance {n===1440?'1 day':n===60?'1 hour':'1 minute'}</button>)}</div><p>{status.completed?'Create or reopen a session in Sessions & settings.':status.running?'Pause playback to advance time manually.':'One tick takes about a second plus processing time.'}</p></div>
    <div className="simulation-summary"><div><strong>{status.messages.toLocaleString()}</strong><span>Readings transmitted</span></div><div><strong>{status.fixed_rate_opportunities.toLocaleString()}</strong><span>At one-minute sampling</span></div></div>
    <p className="section-note">Playback pauses when the API restarts. Your saved clock and readings are retained.</p>
  </Panel>;
}

export function FaultPanel({assets,status,disabled,action}:{assets:Twin[];status:Status;disabled:boolean;action:Action}) {
  const [asset,setAsset]=useState(assets[0]?.asset.id||''), [scenario,setScenario]=useState('severe'), [duration,setDuration]=useState(72);
  const selected=assets.find(t=>t.asset.id===asset);
  const explanation=scenarios.find(s=>s.value===scenario)?.description;
  return <Panel title="Test a device scenario" description="Choose a device and a change to introduce into its simulated signals." kicker="Fault injection">
    <form onSubmit={async e=>{e.preventDefault();await action(()=>api('/simulation/faults',{asset_id:asset,scenario,duration_minutes:duration*60}),'Scenario applied. Advance one hour to inspect its effect.');}}>
      <fieldset disabled={disabled||status.completed}><label>Device<select value={asset} onChange={e=>setAsset(e.target.value)}>{assets.map(t=><option key={t.asset.id} value={t.asset.id}>{t.asset.name} · {t.asset.location}</option>)}</select></label>
      <label>Scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}>{scenarios.map(s=><option key={s.value} value={s.value}>{s.label}</option>)}</select></label>
      <div className="scenario-description"><FlaskConical size={20}/><p>{explanation}</p></div>
      {scenario==='gradual'&&<label>Time to simulated failure <span>(hours)</span><input type="number" required min={1} max={96} value={duration} onChange={e=>setDuration(Number(e.target.value))}/></label>}
      <button className="button primary" type="submit" disabled={!selected}><FlaskConical size={16}/>Apply scenario</button></fieldset>
      <p className="field-help">One injected scenario per device per session. Start a new session to try another scenario on the same device.</p>
    </form>
  </Panel>;
}

export function AlertQueue({alerts,assets,disabled,action}:{alerts:Alert[];assets:Twin[];disabled:boolean;action:Action}) {
  const [filter,setFilter]=useState('active');
  const counts={active:alerts.filter(a=>a.status!=='resolved').length,open:alerts.filter(a=>a.status==='open').length,acknowledged:alerts.filter(a=>a.status==='acknowledged').length,resolved:alerts.filter(a=>a.status==='resolved').length};
  const visible=alerts.filter(a=>filter==='all'||(filter==='active'?a.status!=='resolved':a.status===filter)).sort((a,b)=>b.timestamp.localeCompare(a.timestamp));
  return <>
    <div className="maintenance-guide"><div><Bell size={20}/><span><strong>Review</strong>Inspect the device readings.</span></div><div><Clock3 size={20}/><span><strong>Acknowledge</strong>Record that work has started.</span></div><div><CheckCircle2 size={20}/><span><strong>Resolve</strong>Close the maintenance record.</span></div></div>
    <Panel title="Maintenance queue" description="Maintenance status is separate from the detector’s condition. Resolving a record does not repair a simulated fault.">
      <div className="queue-tabs" role="group" aria-label="Maintenance status">{[['active','Active',counts.active],['open','Needs review',counts.open],['acknowledged','In progress',counts.acknowledged],['resolved','Resolved',counts.resolved],['all','All',alerts.length]].map(([value,label,count])=><button key={value} aria-pressed={filter===value} onClick={()=>setFilter(String(value))}>{label}<span>{count}</span></button>)}</div>
      {visible.length?visible.map(a=><AlertCard key={a.id} alert={a} device={assets.find(t=>t.asset.id===a.asset_id)} disabled={disabled} action={action}/>):<Empty title={filter==='active'?'No active maintenance work':'No matching maintenance records'} action={<Link className="button" href="/assets">Inspect devices</Link>}>{filter==='active'?'Any new three-reading alert will appear here. Current risk levels are still available in Devices.':'Choose another status to view your records.'}</Empty>}
    </Panel>
  </>;
}
function AlertCard({alert,device,disabled,action}:{alert:Alert;device?:Twin;disabled:boolean;action:Action}) {
  const [note,setNote]=useState(alert.note);
  return <article className={`alert-card ${alert.status}`}><div className="alert-top"><span className="alert-symbol"><Bell size={21}/></span><div className="grow"><Link href={`/assets/${alert.asset_id}`}><h3>{device?.asset.name||alert.asset_id}</h3></Link><p>{device?.asset.location} · Triggered {timestamp(alert.timestamp)}</p></div><Badge status={alert.status}/></div>
    <p className="alert-reason">{alert.reason} · Health at trigger <strong>{percent(alert.health)}</strong></p>
    <div className="alert-meta">{alert.acknowledged_at&&<span>Acknowledged {timestamp(alert.acknowledged_at)}</span>}{alert.resolved_at&&<span>Resolved {timestamp(alert.resolved_at)}</span>}</div>
    {alert.status!=='resolved'?<form className="alert-actions" onSubmit={async e=>{e.preventDefault();const name=alert.status==='open'?'acknowledge':'resolve';await action(()=>api(`/alerts/${alert.id}`,{action:name,note},'PATCH'),name==='acknowledge'?'Alert acknowledged. Add your findings before resolving it.':'Maintenance record resolved.');}}><label className="grow">Maintenance note <span>(optional)</span><input value={note} onChange={e=>setNote(e.target.value)} maxLength={1000} disabled={disabled} placeholder="What did you inspect or change?"/></label><button className="button primary" disabled={disabled} type="submit">{alert.status==='open'?'Acknowledge':'Resolve record'}</button></form>:<p className="resolved-note"><ShieldCheck size={16}/>{alert.note||'Resolved without a maintenance note.'}</p>}
  </article>;
}

export function NewSession({status,disabled,action}:{status:Status;disabled:boolean;action:Action}) {
  const [seed,setSeed]=useState(status.seed),[count,setCount]=useState(status.assets);
  const [threshold,setThreshold]=useState(Number(status.algorithm.health_alert)),[maxInterval,setMaxInterval]=useState(Number(status.algorithm.max_interval_minutes));
  return <div className="two-col"><Panel title="Start a new campus session" description="Create fresh simulated devices. The current session stays saved and can be reopened."><form onSubmit={async e=>{e.preventDefault();await action(()=>api('/simulation',{seed,assets:count,algorithm:{...status.algorithm,health_alert:threshold,max_interval_minutes:maxInterval}}),'New session created. Your previous session is saved below.');}}><fieldset disabled={disabled}><div className="form-grid"><label>Number of devices<input type="number" required min={1} max={30} value={count} onChange={e=>setCount(Number(e.target.value))}/><small>PCs and boards alternate, up to 30 devices.</small></label><label>Simulation seed<input type="number" required min={0} max={4294967295} value={seed} onChange={e=>setSeed(Number(e.target.value))}/><small>The same seed reproduces the same signals.</small></label></div>
      <details className="advanced"><summary>Advanced health and sampling settings</summary><div className="form-grid"><label>Health alert threshold<input type="number" required step={.01} min={0} max={1} value={threshold} onChange={e=>setThreshold(Number(e.target.value))}/><small>0–1 scale; default 0.70.</small></label><label>Maximum sample interval<input type="number" required min={Number(status.algorithm.min_interval_minutes)} max={15} value={maxInterval} onChange={e=>setMaxInterval(Number(e.target.value))}/><small>Minutes between low-risk readings.</small></label></div></details>
      <button className="button primary" type="submit">Create new session</button></fieldset><p className="field-help">The first simulated day is used for calibration. This does not change research experiment settings.</p></form></Panel>
      <Panel title="Current session" description="A reproducible, local simulation of campus devices."><dl className="definition-list"><div><dt>Session</dt><dd>{status.session_id.slice(0,8)}</dd></div><div><dt>Devices</dt><dd>{status.assets}</dd></div><div><dt>Seed</dt><dd>{status.seed}</dd></div><div><dt>Virtual time</dt><dd>{virtualTime(status.minute)}</dd></div><div><dt>Sampling range</dt><dd>{String(status.algorithm.min_interval_minutes)}–{String(status.algorithm.max_interval_minutes)} min</dd></div><div><dt>Alert persistence</dt><dd>{String(status.algorithm.persistence)} flagged readings</dd></div></dl><details className="advanced panel-details"><summary>View full research configuration</summary><pre className="config-code">{JSON.stringify(status.algorithm,null,2)}</pre></details></Panel></div>;
}
