'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Activity, Bell, Building2, CheckCircle2, ChevronRight, FlaskConical, LayoutDashboard, LogOut, Menu, Monitor, Pause, Play, Presentation, RefreshCw, Settings2, ShieldCheck, SlidersHorizontal, X, Zap } from 'lucide-react';
import { api, ApiError, accessToken, setAccessToken } from '../lib/api';
import type { Alert, Observation, Status, Twin } from '../lib/types';
import { Trend } from './charts';
import { Experiments } from './experiments';
import { SavedSessions } from './sessions';
import { DeviceDetail, DeviceRegistry, riskRank } from './devices';
import { AlertQueue, FaultPanel, NewSession, PlaybackControls } from './monitoring-controls';
import { MotionConfig } from 'motion/react';
import { Action, Badge, DeviceIcon, Empty, Panel, Stat, percent, virtualTime } from './ui';

const pages = [
  {id:'dashboard',label:'Overview',icon:LayoutDashboard,description:'A clear view of your campus devices and what needs attention.'},
  {id:'assets',label:'Devices',icon:Monitor,description:'Find a PC or touchscreen board and understand its simulated health.'},
  {id:'alerts',label:'Maintenance',icon:Bell,description:'Review alerts, record your findings, and track maintenance work.'},
  {id:'simulations',label:'Simulation lab',icon:SlidersHorizontal,description:'Explore how device health responds to controlled changes.'},
  {id:'analytics',label:'Research',icon:FlaskConical,description:'Compare three monitoring policies using the same seeded signals.'},
  {id:'settings',label:'Sessions & settings',icon:Settings2,description:'Manage saved campuses and configure your next simulation.'},
];

export default function CampusApp() {
  const path=usePathname();
  const page=path.split('/')[1]||'dashboard';
  const detail=page==='assets'?(path.split('/')[2]||''):'';
  const currentPage=pages.find(p=>p.id===page);
  const [status,setStatus]=useState<Status|null>(null), [assets,setAssets]=useState<Twin[]>([]), [alerts,setAlerts]=useState<Alert[]>([]);
  const [error,setError]=useState(''), [connectionError,setConnectionError]=useState(''), [notice,setNotice]=useState('');
  const [busy,setBusy]=useState(false), [loading,setLoading]=useState(true), [connected,setConnected]=useState(false), [mobile,setMobile]=useState(false);
  const [authenticationRequired,setAuthenticationRequired]=useState(false), [token,setToken]=useState(''), [role,setRole]=useState<string|null>(null);
  const [authorized,setAuthorized]=useState(true), [accessRevision,setAccessRevision]=useState(0);
  const inFlight=useRef<Promise<void>|null>(null), navigation=useRef<HTMLElement>(null), menuButton=useRef<HTMLButtonElement>(null);
  const refresh=useCallback(async(force=false)=>{
    if(inFlight.current){if(!force)return inFlight.current;await inFlight.current;}
    const work=(async()=>{
      try {
        const access=await api<{authentication_required:boolean;role:string|null}>('/access');
        setAuthenticationRequired(access.authentication_required);setRole(access.role);
        setAuthorized(!access.authentication_required||!!access.role);
        if(access.authentication_required&&!access.role){setStatus(null);setAssets([]);setAlerts([]);setConnectionError('');return;}
        let next:Status;
        try {next=await api<Status>('/simulation');}
        catch(e){if(e instanceof ApiError&&e.status===409&&e.message.includes('Create a simulation')){setStatus(null);setAssets([]);setAlerts([]);setConnectionError('');return;}throw e;}
        const [twins,events]=await Promise.all([api<Twin[]>('/assets'),api<Alert[]>('/alerts')]);
        setStatus(next);setAssets(twins);setAlerts(events);setConnectionError('');
      }catch(e){setConnectionError(e instanceof Error?e.message:'The monitoring service is unavailable.');}
      finally{setLoading(false);}
    })();
    inFlight.current=work;
    await work;
    if(inFlight.current===work)inFlight.current=null;
  },[]);
  useEffect(()=>{
    void refresh();
    const timer=setInterval(()=>void refresh(),4000);
    let socket:WebSocket|undefined,retry:ReturnType<typeof setTimeout>|undefined,disposed=false,previous='';
    function open(){
      if(disposed)return;
      const origin=process.env.NEXT_PUBLIC_WS_URL||`${location.protocol==='https:'?'wss':'ws'}://${location.hostname}:8000/api/v1/events`;
      socket=new WebSocket(origin);
      socket.onopen=()=>socket?.send(JSON.stringify({token:accessToken()}));
      socket.onmessage=e=>{try{const event=JSON.parse(e.data);setConnected(true);const version=`${event.session_id}:${event.revision}`;if(version!==previous){previous=version;void refresh();}}catch{socket?.close();}};
      socket.onerror=()=>socket?.close();
      socket.onclose=()=>{setConnected(false);if(!disposed)retry=setTimeout(open,3000);};
    }
    open();
    return()=>{disposed=true;clearInterval(timer);clearTimeout(retry);socket?.close();};
  },[refresh,accessRevision]);
  useEffect(()=>{
    if(!mobile)return;
    const previous=document.body.style.overflow;
    document.body.style.overflow='hidden';
    navigation.current?.querySelector<HTMLButtonElement>('button')?.focus();
    const key=(event:KeyboardEvent)=>{
      if(event.key==='Escape'){setMobile(false);return;}
      if(event.key==='Tab'){
        const items=navigation.current?.querySelectorAll<HTMLElement>('a[href],button:not(:disabled)');
        if(!items?.length)return;
        const first=items[0],last=items[items.length-1];
        if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
        else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
      }
    };
    document.addEventListener('keydown',key);
    return()=>{document.body.style.overflow=previous;document.removeEventListener('keydown',key);menuButton.current?.focus();};
  },[mobile]);
  const canEdit=authorized&&(!authenticationRequired||role==='operator');
  const disabled=busy||!canEdit||!!connectionError;
  const action:Action=async(fn,message='Saved successfully.')=>{
    setBusy(true);setError('');setNotice('');
    try{await fn();await refresh(true);setNotice(message);return true;}
    catch(e){setError(e instanceof Error?e.message:'The action could not be completed.');return false;}
    finally{setBusy(false);}
  };
  const [focusedId,setFocusedId]=useState('');
  const active=detail?assets.find(t=>t.asset.id===detail):assets.find(t=>t.asset.id===focusedId)||[...assets].sort((a,b)=>riskRank(a)-riskRank(b))[0];
  const [history,setHistory]=useState<Observation[]>([]),[historyLoading,setHistoryLoading]=useState(false),[historyError,setHistoryError]=useState('');
  const lastHistoryKey=useRef('');
  useEffect(()=>{
    let cancelled=false;
    if(!active||!['dashboard','assets'].includes(page)){setHistory([]);return;}
    const key=`${status?.session_id}:${active.asset.id}`;
    if(lastHistoryKey.current!==key){setHistory([]);setHistoryLoading(true);lastHistoryKey.current=key;}
    api<Observation[]>(`/assets/${active.asset.id}/history?limit=500`).then(data=>{if(!cancelled){setHistory(data);setHistoryError('');}}).catch(e=>{if(!cancelled)setHistoryError(e.message);}).finally(()=>{if(!cancelled)setHistoryLoading(false);});
    return()=>{cancelled=true;};
  },[active?.asset.id,status?.session_id,status?.minute,page]);
  const title=detail?(active?.asset.name||'Device details'):(currentPage?.label||'Page not found');
  async function signIn(){
    setAccessToken(token);setError('');
    try{const access=await api<{role:string|null}>('/access');if(!access.role){setAccessToken('');setError('That access token was not recognized. Check it and try again.');return;}setToken('');setAccessRevision(n=>n+1);await refresh(true);}
    catch(e){setError((e as Error).message);}
  }
  function signOut(){setAccessToken('');setAuthorized(false);setRole(null);setStatus(null);setAssets([]);setAlerts([]);setAccessRevision(n=>n+1);}
  return <MotionConfig reducedMotion="user" transition={{type:'spring',bounce:0}}>
  <div className="app-shell">
    <a href="#main-content" className="skip-link">Skip to content</a>
    {mobile&&<button className="scrim" aria-label="Close navigation" onClick={()=>setMobile(false)} tabIndex={-1}/>}
    <aside ref={navigation} id="main-navigation" aria-label="Main navigation" className={`sidebar ${mobile?'is-open':''}`}>
      <div className="sidebar-brand"><Link className="brand" href="/dashboard" onClick={()=>setMobile(false)}><span className="brand-mark"><Activity size={23}/></span><span>Campus<span className="brand-light">Pulse</span><small>DEVICE HEALTH WORKSPACE</small></span></Link><button className="icon-btn nav-close" aria-label="Close navigation" onClick={()=>setMobile(false)}><X size={20}/></button></div>
      <div className="workspace"><Building2 size={20}/><div><strong>NIET Campus</strong><small>PCs & touchscreen boards</small></div></div>
      <span className="nav-caption">Monitor</span><nav>{pages.map((p,i)=><div key={p.id}>{i===3&&<span className="nav-caption nav-section">Explore & manage</span>}<Link href={`/${p.id}`} aria-current={page===p.id?'page':undefined} onClick={()=>setMobile(false)}><p.icon size={19}/>{p.label}{p.id==='alerts'&&!!status?.unresolved_alerts&&<span className="nav-count">{status.unresolved_alerts}</span>}</Link></div>)}</nav>
      <div className="simulation-note"><FlaskConical size={21}/><strong>Simulation workspace</strong><p>Explore device behavior with reproducible, synthetic readings.</p><Link href="/simulations" onClick={()=>setMobile(false)}>Open simulation lab</Link></div>
      <div className="sidebar-foot"><ShieldCheck size={16}/><span>Local research platform<small>Hardware integration pending</small></span></div>
    </aside>
    <div className="main-shell"><header className="topbar"><div className="crumb"><button ref={menuButton} className="icon-btn mobile-menu" aria-label="Open navigation" aria-expanded={mobile} aria-controls="main-navigation" onClick={()=>setMobile(true)}><Menu size={21}/></button><span>Workspace</span><ChevronRight size={14}/><strong>{title}</strong></div><div className="top-actions"><span className="sim-tag"><FlaskConical size={14}/>Simulated data</span><button className="icon-btn" aria-label="Refresh workspace" onClick={()=>void refresh(true)} disabled={busy}><RefreshCw size={18}/></button>{authenticationRequired&&authorized&&<button className="icon-btn" aria-label="Sign out" onClick={signOut}><LogOut size={18}/></button>}</div></header>
      <main id="main-content" tabIndex={-1}>
        <div className="page-heading"><div><span className="eyebrow">Campus device monitoring</span><h1>{page==='dashboard'?'Your campus, at a glance':title}</h1><p>{detail?'Understand this device’s readings, health score, and sampling behavior.':currentPage?.description}</p></div><div className={`connection-status ${connectionError?'offline':''}`}><span className={`connection ${!connectionError?'online':''}`}/>{connectionError?'Service unavailable':connected?'Live updates':'Periodic updates'}</div></div>
        {status&&authorized&&<div className="session-bar"><div><ClockLabel running={status.running}/><strong>{virtualTime(status.minute)}</strong><span>simulated time</span><span className="session-seed">Seed {status.seed}</span></div><Link href="/simulations">{status.completed?'Session complete':status.running?'Manage playback':'Advance simulation'}</Link></div>}
        {connectionError&&<div className="banner error" role="alert"><div><strong>Cannot reach the monitoring service</strong><p>{status?'Showing the last received data. Changes are temporarily disabled.':'Start the local API, then try reconnecting.'} {connectionError}</p></div><button className="button" onClick={()=>void refresh(true)}>Retry connection</button></div>}
        {error&&<div className="banner error" role="alert"><div><strong>Action not completed</strong><p>{error}</p></div><button className="icon-btn" aria-label="Dismiss error" onClick={()=>setError('')}><X size={18}/></button></div>}
        {notice&&<div className="banner success" role="status"><CheckCircle2 size={19}/><p>{notice}</p><button className="icon-btn" aria-label="Dismiss notification" onClick={()=>setNotice('')}><X size={18}/></button></div>}
        {status?.playback_error&&<div role="alert" className="banner error">{status.playback_error}</div>}
        {authorized&&role==='viewer'&&<div className="viewer-note"><ShieldCheck size={17}/>Viewer access · you can inspect data. Session changes and maintenance actions need an operator token.</div>}
        {loading?<div className="loading-panel" role="status"><span className="loading-mark"/><h2>Connecting to your campus</h2><p>Loading saved devices and maintenance records…</p></div>:!authorized?
          <Panel title="Sign in to your workspace" description="Use the access token provided by your workspace operator." className="sign-in-panel"><form onSubmit={e=>{e.preventDefault();void signIn();}}><label>Access token<input type="password" required value={token} autoComplete="off" onChange={e=>setToken(e.target.value)}/></label><button className="button primary" type="submit">Sign in</button><p className="field-help">The token stays in this tab until sign out or tab closure.</p></form></Panel>:
          !currentPage?<Empty title="This page does not exist" action={<Link className="button primary" href="/dashboard">Back to overview</Link>}>Use the navigation to open your devices, maintenance records, or experiments.</Empty>:<>
            {!status&&page!=='analytics'&&!connectionError&&<section className="welcome panel"><div className="welcome-visual"><Monitor size={42}/><span>+</span><Presentation size={42}/></div><span className="eyebrow">Start your first simulation</span><h2>Meet your virtual campus.</h2><p>Create 10 PCs and 10 touchscreen boards. Watch their health, test fault scenarios, and see how adaptive sampling responds.</p><button className="button primary" disabled={disabled} onClick={()=>action(()=>api('/simulation',{seed:1,assets:20}),'Campus created. Advance time to collect the first readings.')}>{busy?'Calibrating devices…':'Create campus simulation'}</button><div className="welcome-steps"><span><CheckCircle2 size={16}/>24-hour calibration included</span><span><Activity size={16}/>14-day simulation</span><span><ShieldCheck size={16}/>History saved automatically</span></div></section>}
            {status&&page==='dashboard'&&<Overview assets={assets} status={status} alerts={alerts} active={active} focusedId={active?.asset.id||''} setFocusedId={setFocusedId} history={history} historyLoading={historyLoading} historyError={historyError} disabled={disabled} action={action}/>}
            {status&&page==='assets'&&!detail&&<DeviceRegistry assets={assets}/>}
            {status&&detail&&(active?<DeviceDetail key={active.asset.id} twin={active} history={history} historyLoading={historyLoading} historyError={historyError}/>:<Empty title="Device not found in this session" action={<Link href="/assets" className="button">View current devices</Link>}>It may belong to another saved session. Reopen that session from Sessions & settings.</Empty>)}
            {status&&page==='alerts'&&<AlertQueue key={status.session_id} alerts={alerts} assets={assets} disabled={disabled} action={action}/>}
            {status&&page==='simulations'&&<><div className="workflow-guide"><div><strong>Choose a scenario</strong><p>Apply a change to one simulated device.</p></div><div><strong>Advance time</strong><p>Let the sampling policy collect readings.</p></div><div><strong>Inspect the response</strong><p>Review device health and maintenance alerts.</p></div></div><div className="two-col"><PlaybackControls key={status.session_id} status={status} disabled={disabled} action={action}/><FaultPanel key={status.session_id} status={status} assets={assets} disabled={disabled} action={action}/></div><div className="context-banner"><FlaskConical size={20}/><p>These are research scenarios, not device-specific hardware diagnoses. PC and board signals use the same synthetic model.</p><Link href="/assets">Inspect devices</Link></div></>}
            {status&&page==='settings'&&<><NewSession key={status.session_id} status={status} disabled={disabled} action={action}/><SavedSessions activeId={status.session_id} busy={disabled} action={action}/></>}
            {page==='analytics'&&<Experiments onError={setError} readOnly={!canEdit||!!connectionError}/>}
          </>}
        <footer><span><FlaskConical size={14}/>Simulated readings · not hardware measurements</span><span>CampusPulse · Research workspace</span></footer>
      </main>
    </div>
  </div>
  </MotionConfig>;
}
function ClockLabel({running}:{running:boolean}) {return <span className={`playback-label ${running?'playing':''}`}>{running?<Play size={13}/>:<Pause size={13}/>} {running?'Playing':'Paused'}</span>;}

function Overview({assets,status,alerts,active,focusedId,setFocusedId,history,historyLoading,historyError,disabled,action}:{assets:Twin[];status:Status;alerts:Alert[];active?:Twin;focusedId:string;setFocusedId:(id:string)=>void;history:Observation[];historyLoading:boolean;historyError:string;disabled:boolean;action:Action}) {
  const low=assets.filter(a=>a.latest?.state.risk_class==='low').length;
  const high=assets.filter(a=>a.latest?.state.risk_class==='high');
  const medium=assets.filter(a=>a.latest?.state.risk_class==='medium');
  const awaiting=assets.filter(a=>!a.latest).length;
  const priority=[...high,...medium].sort((a,b)=>riskRank(a)-riskRank(b)||(a.latest?.state.health??1)-(b.latest?.state.health??1)).slice(0,4);
  const pcs=assets.filter(a=>a.asset.equipment_type==='pc').length;
  return <>
    <div className="stats"><Stat label="Campus devices" value={String(assets.length)} detail={`${pcs} PCs · ${assets.length-pcs} touchscreen boards`} icon={<Monitor size={20}/>}/><Stat label="Low-risk devices" value={String(low)} detail={awaiting?`${awaiting} awaiting first readings`:`${medium.length} medium risk · ${high.length} high risk`} icon={<ShieldCheck size={20}/>} tone="green"/><Stat label="Active maintenance" value={String(status.unresolved_alerts)} detail="Records awaiting review or resolution" icon={<Bell size={20}/>} tone={status.unresolved_alerts?'amber':''}/><Stat label="Fewer transmissions" value={status.communication_reduction_percent==null?'—':`${status.communication_reduction_percent.toFixed(1)}%`} detail="Compared with one-minute sampling" icon={<Zap size={20}/>}/></div>
    {awaiting===assets.length&&<div className="context-banner"><Activity size={22}/><div><strong>Your devices are calibrated</strong><p>Advance one hour to populate the dashboard with readings.</p></div><button className="button primary" disabled={disabled||status.running||status.completed} onClick={()=>action(()=>api('/simulation/advance',{minutes:60}),'First hour collected. Explore the device readings below.')}>Collect first readings</button></div>}
    <div className="overview-grid"><Panel title="Devices to inspect" description="Current risk, independent of maintenance status." action={<Link className="text-button" href="/assets">All devices</Link>}>
      {priority.length?<div className="attention-list">{priority.map(t=>{const maintenance=alerts.find(a=>a.asset_id===t.asset.id);return <Link href={`/assets/${t.asset.id}`} key={t.asset.id} className="attention-row"><span className={`device-icon ${t.asset.equipment_type}`}><DeviceIcon type={t.asset.equipment_type}/></span><div className="grow"><strong>{t.asset.name}</strong><small>{t.asset.location} · {maintenance?maintenance.status==='resolved'?'Maintenance resolved; condition still flagged':maintenance.status==='open'?'Maintenance needs review':'Maintenance in progress':'No maintenance alert yet'}</small></div><div className="attention-score"><Badge status={t.latest!.state.risk_class}/><strong>{percent(t.latest?.state.health)}</strong></div></Link>;})}</div>:<Empty title={awaiting?'Waiting for device readings':'No elevated risk in the latest readings'}>{awaiting?'Collect observations to see which devices need attention.':'All sampled devices are currently at low risk. Continue monitoring for changes.'}</Empty>}
      <div className="panel-foot"><span>{high.length+medium.length} devices at medium or high risk</span><Link href="/alerts">Open maintenance queue</Link></div>
    </Panel><Panel title="Campus device mix" description="PCs and boards in the active session."><div className="fleet-types"><div><Monitor size={25}/><strong>{pcs}</strong><span>PCs</span></div><div><Presentation size={25}/><strong>{assets.length-pcs}</strong><span>Touchscreen boards</span></div></div><div className="distribution" aria-label={`${low} low risk, ${medium.length} medium risk, ${high.length} high risk, ${awaiting} awaiting readings`}>{[[low,'low'],[medium.length,'medium'],[high.length,'high'],[awaiting,'unknown']].map(([count,risk])=>Number(count)>0&&<span key={risk} className={String(risk)} style={{flex:Number(count)}}/>)}</div><div className="risk-legend">{[[low,'Low risk','low'],[medium.length,'Medium risk','medium'],[high.length,'High risk','high'],[awaiting,'Awaiting readings','unknown']].map(([count,label,risk])=><span key={label}><i className={String(risk)}/>{label}<strong>{count}</strong></span>)}</div></Panel></div>
    <Panel title="Device health trend" description="Select a device to inspect its latest observed health." action={<label className="compact-label"><span className="sr-only">Device for health trend</span><select value={focusedId} onChange={e=>setFocusedId(e.target.value)}>{assets.map(t=><option key={t.asset.id} value={t.asset.id}>{t.asset.name}</option>)}</select></label>}>
      {historyError?<p role="alert" className="inline-error">{historyError}</p>:historyLoading?<div role="status" className="chart-loading">Loading device history…</div>:<Trend history={history} domain={[0,100]} unit="%"/>}<div className="panel-foot"><span>Health score out of 100 · simulated timestamps in UTC</span><Link href={active?`/assets/${active.asset.id}`:'/assets'}>Open device details</Link></div>
    </Panel>
    <div className="quick-links"><Link href="/simulations"><FlaskConical size={22}/><div><strong>Explore a fault scenario</strong><p>See how health and sampling respond.</p></div></Link><Link href="/analytics"><Activity size={22}/><div><strong>Compare monitoring policies</strong><p>Run a reproducible research experiment.</p></div></Link></div>
  </>;
}
