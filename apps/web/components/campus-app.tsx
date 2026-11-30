'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Activity, Bell, Building2, ChevronRight, CircleHelp, Cpu, FlaskConical, LayoutDashboard, Leaf, Menu, Pause, Play, RefreshCw, Settings2, ShieldCheck, SlidersHorizontal, Waves, X, Zap } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { Alert, Feature, Observation, Status, Twin } from '../lib/types';
import { Trend } from './charts';
import { Experiments } from './experiments';

const features: {key:Feature;name:string;unit:string;color:string}[] = [
  {key:'temperature_c',name:'Temperature',unit:' °C',color:'#d28b34'}, {key:'current_a',name:'Current',unit:' A',color:'#447de4'},
  {key:'voltage_v',name:'Voltage',unit:' V',color:'#9673cb'}, {key:'vibration_mm_s',name:'Vibration',unit:' mm/s',color:'#128778'}, {key:'power_w',name:'Power',unit:' W',color:'#637891'},
];
const nav = [{href:'/dashboard',label:'Overview',icon:LayoutDashboard},{href:'/assets',label:'Asset registry',icon:Cpu},{href:'/alerts',label:'Maintenance alerts',icon:Bell},{href:'/simulations',label:'Simulation lab',icon:SlidersHorizontal},{href:'/analytics',label:'Research analytics',icon:FlaskConical},{href:'/settings',label:'Configuration',icon:Settings2}];
const scenarios = [{value:'gradual',label:'Gradual degradation'},{value:'transient',label:'Single transient spike'},{value:'moderate',label:'Moderate abrupt fault'},{value:'severe',label:'Severe abrupt fault'},{value:'load_increase',label:'Permanent 15% load increase'},{value:'healthy',label:'Healthy operation'}];
const pct=(n:number|null|undefined)=>n==null?'—':`${(n*100).toFixed(1)}%`;
const when=(t:string)=>new Date(t).toLocaleString('en-GB',{timeZone:'UTC',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'})+' UTC';
export function Badge({risk}:{risk:string}) { return <span className={`badge ${risk}`}>{risk==='low'?'Low risk':risk==='medium'?'Medium risk':risk==='high'?'High risk':risk}</span>; }
export function Panel({title,kicker,children,action}:{title:string;kicker?:string;children:React.ReactNode;action?:React.ReactNode}) { return <section className="panel"><div className="panel-head"><div>{kicker&&<span className="eyebrow">{kicker}</span>}<h2>{title}</h2></div>{action}</div>{children}</section>; }

export default function CampusApp() {
  const path=usePathname();
  const page=path.split('/')[1]||'dashboard';
  const detail=page==='assets'?decodeURIComponent(path.split('/')[2]||''):'';
  const [status,setStatus]=useState<Status|null>(null), [assets,setAssets]=useState<Twin[]>([]), [alerts,setAlerts]=useState<Alert[]>([]);
  const [error,setError]=useState(''), [notice,setNotice]=useState(''), [busy,setBusy]=useState(false), [loading,setLoading]=useState(true), [connected,setConnected]=useState(false), [mobile,setMobile]=useState(false);
  const inFlight=useRef(false);
  const refresh=useCallback(async()=>{
    if(inFlight.current)return;
    inFlight.current=true;
    try {
      let next:Status;
      try { next=await api<Status>('/simulation'); }
      catch(e){ if(e instanceof ApiError && e.status===409 && e.message.includes('Create a simulation')){setStatus(null);setAssets([]);setAlerts([]);setError('');return;}throw e; }
      const [twins,events]=await Promise.all([api<Twin[]>('/assets'),api<Alert[]>('/alerts')]);
      setStatus(next);setAssets(twins);setAlerts(events);setError('');
    } catch(e){setError(e instanceof Error?e.message:'Cannot reach the monitoring service');}
    finally{inFlight.current=false;setLoading(false);}
  },[]);
  useEffect(()=>{
    refresh();
    const timer=setInterval(refresh,4000);
    let socket:WebSocket|undefined, retry:ReturnType<typeof setTimeout>, disposed=false, previous='';
    function open(){
      if(disposed)return;
      const origin=process.env.NEXT_PUBLIC_WS_URL || `${location.protocol==='https:'?'wss':'ws'}://${location.hostname}:8000/api/v1/events`;
      socket=new WebSocket(origin);
      socket.onopen=()=>{setConnected(true);refresh();};
      socket.onmessage=e=>{const event=JSON.parse(e.data);const version=`${event.session_id}:${event.revision}`;if(version!==previous){previous=version;refresh();}};
      socket.onerror=()=>socket?.close();
      socket.onclose=()=>{setConnected(false);if(!disposed)retry=setTimeout(open,3000);};
    }
    open();
    return()=>{disposed=true;clearInterval(timer);clearTimeout(retry);socket?.close();};
  },[refresh]);
  const action=async(fn:()=>Promise<unknown>,message='Updated successfully')=>{
    setBusy(true);setError('');setNotice('');
    try{await fn();await refresh();setNotice(message);}catch(e){setError(e instanceof Error?e.message:'Action failed');}finally{setBusy(false);}
  };
  const [history,setHistory]=useState<Observation[]>([]);
  const active=assets.find(t=>t.asset.id===detail)||(!detail?assets[0]:undefined);
  useEffect(()=>{
    let cancelled=false;
    if(!active){setHistory([]);return;}
    api<Observation[]>(`/assets/${active.asset.id}/history?limit=500`).then(data=>{if(!cancelled)setHistory(data);}).catch(e=>{if(!cancelled)setError(e.message);});
    return()=>{cancelled=true;};
  },[active?.asset.id,status?.session_id,status?.minute]);
  const healthy=assets.filter(a=>a.latest?.state.risk_class==='low').length;
  const high=assets.filter(a=>a.latest?.state.risk_class==='high').length;
  const title=detail?(active?.asset.name||'Asset details'):(nav.find(n=>n.href===`/${page}`)?.label||'Overview');
  return <div className="app-shell">
    {mobile&&<button className="scrim" aria-label="Close navigation" onClick={()=>setMobile(false)}/>}
    <aside className={`sidebar ${mobile?'is-open':''}`}>
      <Link href="/dashboard" className="brand"><span className="brand-mark"><Activity size={23}/></span><span>Campus<span className="brand-light">Pulse</span><small>INFRASTRUCTURE INTELLIGENCE</small></span></Link>
      <div className="workspace"><Building2 size={20}/><div><strong>NIET Campus</strong><small>Infrastructure workspace</small></div><ChevronRight size={15}/></div>
      <span className="nav-caption">WORKSPACE</span>
      <nav>{nav.map(n=><Link onClick={()=>setMobile(false)} className={page===n.href.slice(1)?'active':''} key={n.href} href={n.href}><n.icon size={19}/>{n.label}{n.href==='/alerts'&&!!status?.unresolved_alerts&&<span className="nav-count">{status.unresolved_alerts}</span>}</Link>)}</nav>
      <div className="semester"><span className="mini-icon"><Leaf size={19}/></span><strong>Software-first semester</strong><p>Virtual assets today.<br/>Connected campus tomorrow.</p><span className="semester-label">SIMULATION ENVIRONMENT</span></div>
      <div className="sidebar-foot"><ShieldCheck size={18}/><span>Research implementation<small>Campus AIoT · v0.2</small></span></div>
    </aside>
    <div className="main-shell"><header className="topbar"><div className="crumb"><button className="icon-btn mobile-menu" aria-label="Open navigation" onClick={()=>setMobile(true)}><Menu size={20}/></button><span>Workspace</span><ChevronRight size={15}/><strong>{title}</strong></div><div className="top-actions"><span className="sim-tag"><FlaskConical size={14}/> Simulated data</span><Link href="/alerts" className="icon-btn" aria-label="Maintenance alerts"><Bell size={19}/></Link><span className="avatar">NI</span></div></header>
    <main>
      <div className="page-heading"><div><div className="eyebrow">CAMPUS INFRASTRUCTURE / {page==='dashboard'?'LIVE OVERVIEW':page.toUpperCase()}</div><h1>{page==='dashboard'?'A healthier campus, in view.':title}</h1><p>{page==='dashboard'?'Monitor equipment health, spot changes early, and put maintenance in motion.':page==='analytics'?'Run reproducible experiments. Compare computed outcomes across monitoring policies.':'Your equipment, its operating context, and the signals that matter.'}</p></div><div className="heading-status"><span className={`connection ${connected?'online':''}`}/>{connected?'Live updates connected':'Polling · reconnecting'}<small>{status?`Day ${Math.floor(status.minute/1440)+1} · ${String(Math.floor(status.minute%1440/60)).padStart(2,'0')}:${String(status.minute%60).padStart(2,'0')} virtual time`:'No active session'}</small></div></div>
      {error&&<div role="alert" className="banner error"><strong>Couldn’t complete the request.</strong> {error}<button aria-label="Dismiss error" onClick={()=>setError('')}><X size={17}/></button></div>}
      {notice&&<div role="status" className="banner success">{notice}<button aria-label="Dismiss notification" onClick={()=>setNotice('')}><X size={17}/></button></div>}
      {status?.playback_error&&<div className="banner error" role="alert">{status.playback_error}</div>}
      {loading?<div className="panel empty">Connecting to the monitoring service…</div>:<>
        {!status&&page!=='analytics'&&<div className="welcome panel"><div className="welcome-icon"><Waves size={35}/></div><span className="eyebrow">READY WHEN YOU ARE</span><h2>Bring your virtual campus online.</h2><p>Create 20 motors and pumps, calibrate their normal behavior, and follow their health through a 14-day simulation.</p><button className="button primary" disabled={busy} onClick={()=>action(()=>api('/simulation',{seed:1,assets:20}),'Campus created. Calibration is complete; advance time to see readings.')}>{busy?'Calibrating assets…':'Create campus simulation'}</button><small>24-hour calibration · seeded signals · persistent history</small></div>}
        {status&&(page==='dashboard'||page==='assets'&&!detail)&&<>
          <div className="stats"><Stat title="Monitored assets" value={String(assets.length)} sub="Motors & water pumps" icon={<Cpu size={20}/>}/><Stat title="Healthy equipment" value={String(healthy)} sub={`${high} assets currently at high risk`} icon={<ShieldCheck size={20}/>} accent/><Stat title="Open maintenance" value={String(status.unresolved_alerts)} sub="Unresolved maintenance alerts" icon={<Bell size={20}/>}/><Stat title="Communication saved" value={status.communication_reduction_percent==null?'—':`${status.communication_reduction_percent.toFixed(1)}%`} sub="Compared with 1-minute sampling" icon={<Zap size={20}/>}/></div>
          {page==='dashboard'&&<div className="overview-grid"><Panel title={active?`${active.asset.name} health trend`:'Health trend'} kicker="LATEST OBSERVATIONS" action={<span className="subtle-pill">Health score / 100</span>}><Trend history={history} domain={[0,100]} unit="%"/><div className="chart-foot"><span><i/> Observed health</span><Link href={active?`/assets/${active.asset.id}`:'/assets'}>Inspect digital twin</Link></div></Panel><Panel title="Campus operating picture" kicker="ASSET DISTRIBUTION"><div className="health-count"><strong>{healthy}<span> / {assets.length}</span></strong><span>assets at low risk</span></div><div className="distribution">{['low','medium','high'].map(r=><span key={r} className={r} style={{flex:assets.filter(a=>a.latest?.state.risk_class===r).length||.001}}/>)}<span className="unknown" style={{flex:assets.filter(a=>!a.latest).length||.001}}/></div><div className="legend">{['low','medium','high'].map(r=><span key={r}><i className={r}/>{r[0].toUpperCase()+r.slice(1)} <strong>{assets.filter(a=>a.latest?.state.risk_class===r).length}</strong></span>)}</div><div className="context-note"><Activity size={19}/><p>{assets.some(a=>!a.latest)?'Calibrated and ready. Advance virtual time to collect the first observations.':'Sampling follows smoothed risk. Higher-risk assets are observed more frequently.'}</p></div></Panel></div>}
          <AssetTable assets={assets}/>
          {page==='dashboard'&&<div className="bottom-strip"><div><FlaskConical size={23}/><span><strong>A controlled environment. Real calculations.</strong><small>Inject faults and explore how the monitoring policy responds.</small></span></div><Link className="button" href="/simulations">Open simulation lab</Link></div>}
        </>}
        {status&&detail&&(active?<AssetDetail twin={active} history={history}/>:<div className="empty panel">Asset not found in this session. <Link href="/assets">View current assets</Link></div>)}
        {status&&page==='alerts'&&<Panel title="Maintenance queue" kicker={`${alerts.length} RECORDED ALERTS`}><p className="section-note">Acknowledgement and resolution record maintenance work. They do not change sensor readings or clear the detector’s latched condition.</p>{alerts.length?alerts.map(a=><AlertCard key={a.id} alert={a} busy={busy} onAction={(actionName,note)=>action(()=>api(`/alerts/${a.id}`,{action:actionName,note},'PATCH'),`Alert ${actionName==='resolve'?'resolved':'acknowledged'}.`)}/>):<div className="empty"><ShieldCheck size={32}/><h3>No maintenance alerts yet.</h3><p>Three consecutive abnormal observations are required to raise an alert.</p><Link href="/simulations" className="button">Explore fault scenarios</Link></div>}</Panel>}
        {status&&page==='simulations'&&<div className="two-col"><Panel title="Virtual time, your pace" kicker="PLAYBACK CONTROL"><PlaybackControls status={status} busy={busy} action={action}/><div className="simulation-summary"><span><strong>{status.messages.toLocaleString()}</strong>transmitted readings</span><span><strong>{status.fixed_rate_opportunities.toLocaleString()}</strong>fixed-rate opportunities</span><span><strong>{status.storage}</strong>durable storage</span></div><p className="section-note">Speed is a target of virtual minutes per processing tick (about one wall-clock second plus compute time). Playback pauses on restart; the saved clock and history remain.</p></Panel><FaultPanel assets={assets} busy={busy} action={action}/></div>}
        {status&&page==='settings'&&<NewSession status={status} busy={busy} action={action}/>}
        {page==='analytics'&&<Experiments onError={setError}/>}
      </>}
      <footer><span><ShieldCheck size={14}/> Simulation evidence · hardware validation pending</span><span>CampusPulse / AIoT Research Platform</span></footer>
    </main></div>
  </div>;
}

function Stat({title,value,sub,icon,accent}:{title:string;value:string;sub:string;icon:React.ReactNode;accent?:boolean}){return <div className={`stat ${accent?'accent':''}`}><div className="stat-label">{title}<span>{icon}</span></div><strong>{value}</strong><small>{sub}</small></div>;}

function AssetTable({assets}:{assets:Twin[]}) {
  const [search,setSearch]=useState(''),[filter,setFilter]=useState('all');
  const visible=assets.filter(a=>`${a.asset.name} ${a.asset.id} ${a.asset.location}`.toLowerCase().includes(search.toLowerCase())&&(filter==='all'||a.latest?.state.risk_class===filter));
  return <Panel title="Asset health registry" kicker="YOUR CONNECTED CAMPUS" action={<span className="subtle-pill">{assets.length} virtual assets</span>}><div className="table-toolbar"><label className="search"><span className="sr-only">Search assets</span><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search equipment or location…"/></label><label><span className="sr-only">Filter risk</span><select value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All risk levels</option><option value="low">Low risk</option><option value="medium">Medium risk</option><option value="high">High risk</option></select></label></div><div className="table-scroll"><table><thead><tr><th>Equipment</th><th>Location</th><th>Health score</th><th>Risk level</th><th>Sampling interval</th><th>Last observation</th></tr></thead><tbody>{visible.map(t=><tr key={t.asset.id}><td><Link className="asset-link" href={`/assets/${t.asset.id}`}><span className={`asset-icon ${t.asset.equipment_type}`}><Cpu size={18}/></span><span><strong>{t.asset.name}</strong><small>{t.asset.id} · {t.asset.equipment_type}</small></span></Link></td><td>{t.asset.location}</td><td><div className="health-cell"><strong>{pct(t.latest?.state.health)}</strong><span className="health-track"><i style={{width:`${(t.latest?.state.health||0)*100}%`,background:t.latest?.state.risk_class==='high'?'#d86450':'#138778'}}/></span></div></td><td>{t.latest?<Badge risk={t.latest.state.risk_class}/>:<span className="subtle-pill">Awaiting sample</span>}</td><td>{t.latest?`${t.latest.state.interval_minutes} min`:'—'}</td><td className="muted">{t.latest?when(t.latest.telemetry.timestamp):'Calibrated'}</td></tr>)}</tbody></table></div>{!visible.length&&<div className="empty">No assets match these filters.</div>}<div className="table-foot">Showing {visible.length} of {assets.length} assets <span>Health and risk are computed from observed samples.</span></div></Panel>;
}

function AssetDetail({twin,history}:{twin:Twin;history:Observation[]}) {
  const observation=twin.latest;
  return <><div className="asset-summary panel"><div className="asset-title"><span className="large-icon"><Cpu size={30}/></span><div><h2>{twin.asset.name}</h2><p>{twin.asset.location} · {twin.asset.equipment_type} · {twin.asset.id}</p></div></div><div><span className="eyebrow">CURRENT HEALTH</span><strong className="big-number">{pct(observation?.state.health)}</strong></div><div><span className="eyebrow">RISK CLASSIFICATION</span>{observation?<Badge risk={observation.state.risk_class}/>:<span>Awaiting sample</span>}</div><div><span className="eyebrow">NEXT INTERVAL</span><strong className="big-number">{observation?.state.interval_minutes||'—'}<small> min</small></strong></div></div>
    <div className="sensor-stats">{features.map(f=><div key={f.key}><span>{f.name}</span><strong>{observation?.telemetry.readings[f.key].toFixed(f.key==='power_w'?0:2)??'—'}<small>{f.unit}</small></strong></div>)}</div>
    <div className="two-col"><Panel title="Health & operating history" action={<span className="subtle-pill">Newest {history.length} observations</span>}><Trend history={history} domain={[0,100]} unit="%"/><p className="section-note">UTC timestamps · irregular observation spacing reflects adaptive sampling.</p></Panel><Panel title="What is affecting health?"><p className="section-note">Each bar is a weighted contribution to health loss, not Isolation Forest feature importance.</p><div className="contributions">{features.map(f=><div key={f.key}><span>{f.name}</span><div><i style={{width:`${(observation?.state.contributions[f.key]||0)*100/0.3}%`,background:f.color}}/></div><strong>{((observation?.state.contributions[f.key]||0)*100).toFixed(1)} pts</strong></div>)}</div><div className="context-note"><CircleHelp size={18}/><p>{observation?`Isolation Forest: ${observation.state.isolation_anomaly?'anomaly':'normal'}. Flagged streak: ${observation.state.flagged_streak}. Occupancy: ${observation.telemetry.readings.occupied==null?'unknown':observation.telemetry.readings.occupied?'occupied':'unoccupied'}.`:'Model trained on the first full day. No evaluation observation yet.'}</p></div></Panel></div>
    <div className="sensor-chart-grid">{features.map(f=><Panel key={f.key} title={`${f.name} (${f.unit.trim()})`}><Trend history={history} field={f.key} color={f.color} unit={f.unit}/></Panel>)}<Panel title="Adaptive sampling (minutes)"><Trend history={history} field="interval" color="#557a96" unit=" min" domain={[1,15]}/></Panel></div>
    <Panel title="Learned normal baseline" kicker="24-HOUR CALIBRATION"><div className="table-scroll"><table><thead><tr><th>Parameter</th><th>Mean</th><th>Standard deviation</th><th>Unit</th></tr></thead><tbody>{features.map(f=><tr key={f.key}><td>{f.name}</td><td>{twin.calibration[f.key].mean.toFixed(3)}</td><td>{twin.calibration[f.key].sd.toFixed(3)}</td><td>{f.unit}</td></tr>)}</tbody></table></div><p className="section-note">{twin.retained_observations.toLocaleString()} observations stored. The charts show the newest 500; the paginated history API retains the complete session.</p></Panel>
  </>;
}

function PlaybackControls({status,busy,action}:{status:Status;busy:boolean;action:(fn:()=>Promise<unknown>,message?:string)=>Promise<void>}) {
  const [speed,setSpeed]=useState(status.speed);
  return <><div className="clock-display"><span>SIMULATION CLOCK</span><strong>Day {Math.floor(status.minute/1440)+1}<em>{String(Math.floor(status.minute%1440/60)).padStart(2,'0')}:{String(status.minute%60).padStart(2,'0')}</em></strong><small>{status.completed?'Simulation complete':status.running?'Playback is running':'Paused · ready to advance'}</small></div><div className="control-row"><label>Playback speed<select value={speed} onChange={e=>setSpeed(Number(e.target.value))} disabled={status.running}>{[1,10,60,100].map(s=><option key={s} value={s}>{s} min / tick</option>)}</select></label><button className="button primary" disabled={busy||status.completed} onClick={()=>action(()=>api('/simulation/playback',{running:!status.running,speed}),status.running?'Playback paused.':'Playback started.')}>{status.running?<Pause size={17}/>:<Play size={17}/>} {status.running?'Pause':'Start playback'}</button></div><div className="button-row">{[1,60,1440].map(m=><button key={m} className="button" disabled={busy||status.running||status.completed} onClick={()=>action(()=>api('/simulation/advance',{minutes:m}),`Advanced ${m} virtual minutes.`)}>Advance {m===1440?'1 day':m===60?'1 hour':'1 minute'}</button>)}</div></>;
}

function FaultPanel({assets,busy,action}:{assets:Twin[];busy:boolean;action:(fn:()=>Promise<unknown>,message?:string)=>Promise<void>}) {
  const [asset,setAsset]=useState(assets[0]?.asset.id||''),[scenario,setScenario]=useState('gradual'),[duration,setDuration]=useState(72);
  return <Panel title="Introduce a scenario" kicker="FAULT INJECTION"><form onSubmit={e=>{e.preventDefault();action(()=>api('/simulation/faults',{asset_id:asset,scenario,duration_minutes:duration*60}),'Scenario injected. Advance time to observe the response.');}}><label>Target equipment<select value={asset} onChange={e=>setAsset(e.target.value)}>{assets.map(a=><option key={a.asset.id} value={a.asset.id}>{a.asset.name} · {a.asset.location}</option>)}</select></label><label>Scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}>{scenarios.map(s=><option key={s.value} value={s.value}>{s.label}</option>)}</select></label>{scenario==='gradual'&&<label>Degradation duration (hours)<input type="number" min={1} max={96} value={duration} onChange={e=>setDuration(Number(e.target.value))}/></label>}<div className="context-note"><FlaskConical size={20}/><p>Faults start at the current virtual time. The sampler still decides when the next reading is observed.</p></div><button className="button primary" disabled={busy||!asset} type="submit">Inject scenario</button><p className="section-note">One scenario per asset per session. “Healthy operation” leaves the signal unchanged; it does not repair an existing fault.</p></form></Panel>;
}

function AlertCard({alert,busy,onAction}:{alert:Alert;busy:boolean;onAction:(action:string,note:string)=>void}) {
  const [note,setNote]=useState(alert.note);
  return <article className="alert-card"><div className="alert-top"><span className="alert-symbol"><Bell size={21}/></span><div><Link href={`/assets/${alert.asset_id}`}><h3>{alert.asset_id}</h3></Link><p>{alert.reason} · {when(alert.timestamp)}</p></div><Badge risk={alert.status}/></div><div className="alert-meta"><span>Health at trigger: <strong>{pct(alert.health)}</strong></span><span>{alert.acknowledged_at?`Acknowledged ${when(alert.acknowledged_at)}`:'Awaiting acknowledgement'}</span>{alert.resolved_at&&<span>Resolved {when(alert.resolved_at)}</span>}</div>{alert.status!=='resolved'?<div className="alert-actions"><label className="grow"><span className="sr-only">Maintenance note for {alert.asset_id}</span><input placeholder="Add a maintenance note…" maxLength={1000} value={note} onChange={e=>setNote(e.target.value)}/></label><button className="button" disabled={busy} onClick={()=>onAction(alert.status==='open'?'acknowledge':'resolve',note)}>{alert.status==='open'?'Acknowledge':'Resolve alert'}</button></div>:<p className="section-note">{alert.note||'No maintenance note recorded.'}</p>}</article>;
}

function NewSession({status,busy,action}:{status:Status;busy:boolean;action:(fn:()=>Promise<unknown>,message?:string)=>Promise<void>}) {
  const [seed,setSeed]=useState(status.seed),[count,setCount]=useState(status.assets),[threshold,setThreshold]=useState(Number(status.algorithm.health_alert)),[maxInterval,setMaxInterval]=useState(Number(status.algorithm.max_interval_minutes));
  return <div className="two-col"><Panel title="Create a new monitoring session" kicker="EXPERIMENT CONFIGURATION"><p className="section-note">This archives the active session and starts a fresh calibrated campus. Old sessions remain in the database. Configuration changes apply only to the new session.</p><form onSubmit={e=>{e.preventDefault();action(()=>api('/simulation',{seed,assets:count,algorithm:{...status.algorithm,health_alert:threshold,max_interval_minutes:maxInterval}}),'New session created. Previous history is archived.');}}><div className="form-grid"><label>Random seed<input type="number" min={0} max={4294967295} value={seed} onChange={e=>setSeed(Number(e.target.value))}/></label><label>Assets<input type="number" min={1} max={30} value={count} onChange={e=>setCount(Number(e.target.value))}/></label><label>Health alert threshold<input type="number" step={.01} min={0} max={1} value={threshold} onChange={e=>setThreshold(Number(e.target.value))}/></label><label>Maximum interval (minutes)<input type="number" min={Number(status.algorithm.min_interval_minutes)} max={15} value={maxInterval} onChange={e=>setMaxInterval(Number(e.target.value))}/></label></div><button className="button primary" disabled={busy}>{busy?'Calibrating…':'Archive & create session'}</button></form></Panel><Panel title="Active scientific configuration"><pre className="config-code">{JSON.stringify(status.algorithm,null,2)}</pre><p className="section-note">Research jobs use the documented default configuration, independently of interactive session settings. Occupancy is contextual and excluded from the five-channel health model.</p></Panel></div>;
}
