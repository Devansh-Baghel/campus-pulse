'use client';
import Link from 'next/link';
import { useState } from 'react';
import { Search, SlidersHorizontal, LayoutGrid, List, Activity } from 'lucide-react';
import type { Feature, Observation, Twin } from '../lib/types';
import { Badge, DeviceIcon, Empty, Panel, equipmentLabel, percent, timestamp } from './ui';
import { Trend } from './charts';

export const features:{key:Feature;name:string;unit:string;color:string}[] = [
  {key:'temperature_c',name:'Temperature',unit:' °C',color:'#c3792d'},
  {key:'current_a',name:'Current',unit:' A',color:'#4578c6'},
  {key:'voltage_v',name:'Voltage',unit:' V',color:'#8d69b0'},
  {key:'vibration_mm_s',name:'Vibration',unit:' mm/s',color:'#138878'},
  {key:'power_w',name:'Power',unit:' W',color:'#567c96'},
];
export const riskRank = (t:Twin) => ({high:0,medium:1,low:2}[t.latest?.state.risk_class || 'low']) + (!t.latest ? 1 : 0);

export function DeviceRegistry({assets}:{assets:Twin[]}) {
  const [search,setSearch]=useState(''), [risk,setRisk]=useState('all'), [type,setType]=useState('all');
  const [location,setLocation]=useState('all'), [sort,setSort]=useState('risk'), [view,setView]=useState('list');
  const visible=assets.filter(t => `${t.asset.name} ${t.asset.id} ${t.asset.location}`.toLowerCase().includes(search.toLowerCase()) &&
    (risk==='all'||(t.latest?.state.risk_class||'unknown')===risk) && (type==='all'||t.asset.equipment_type===type) && (location==='all'||t.asset.location===location))
    .sort((a,b)=>sort==='risk' ? riskRank(a)-riskRank(b)||a.asset.name.localeCompare(b.asset.name) : a.asset.name.localeCompare(b.asset.name));
  const filtered=search||risk!=='all'||type!=='all'||location!=='all';
  const clear=()=>{setSearch('');setRisk('all');setType('all');setLocation('all');};
  return <Panel title="Device directory" description="Find a device, check its condition, and open its health history."
    action={<div className="segmented" aria-label="Directory layout"><button aria-label="List view" aria-pressed={view==='list'} onClick={()=>setView('list')}><List size={18}/></button><button aria-label="Card view" aria-pressed={view==='cards'} onClick={()=>setView('cards')}><LayoutGrid size={18}/></button></div>}>
    <div className="directory-toolbar"><label className="search-field"><Search size={18}/><span className="sr-only">Search devices</span><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search by device or location"/></label>
      <div className="device-tabs" role="group" aria-label="Device type">{[['all','All devices'],['pc','PCs'],['touchscreen_board','Boards']].map(([value,label])=><button key={value} aria-pressed={type===value} onClick={()=>setType(value)}>{label}<span>{assets.filter(a=>value==='all'||a.asset.equipment_type===value).length}</span></button>)}</div>
    </div>
    <div className="filter-row"><SlidersHorizontal size={16}/><label>Risk<select value={risk} onChange={e=>setRisk(e.target.value)}>{[['all','All risk levels'],['high','High risk'],['medium','Medium risk'],['low','Low risk'],['unknown','Awaiting readings']].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
      <label>Location<select value={location} onChange={e=>setLocation(e.target.value)}><option value="all">All locations</option>{[...new Set(assets.map(a=>a.asset.location))].sort().map(l=><option key={l}>{l}</option>)}</select></label>
      <label>Sort<select value={sort} onChange={e=>setSort(e.target.value)}><option value="risk">Highest risk first</option><option value="name">Device name</option></select></label>
      {filtered&&<button className="text-button" onClick={clear}>Clear filters</button>}<span className="result-count" role="status">{visible.length} of {assets.length} devices</span>
    </div>
    {!visible.length ? <Empty title="No devices match your filters" action={<button className="button" onClick={clear}>Reset filters</button>}>Try a different name, device type, or location.</Empty> : view==='cards' ? <div className="device-grid">{visible.map(t=><Link href={`/assets/${t.asset.id}`} className="device-card" key={t.asset.id}><div className="device-card-top"><span className={`device-icon ${t.asset.equipment_type}`}><DeviceIcon type={t.asset.equipment_type}/></span><Badge status={t.latest?.state.risk_class||'unknown'}/></div><h3>{t.asset.name}</h3><p>{t.asset.location} · {equipmentLabel(t.asset.equipment_type)}</p><div className="device-card-score"><span>Health score</span><strong>{percent(t.latest?.state.health)}</strong></div><HealthBar value={t.latest?.state.health} risk={t.latest?.state.risk_class}/><small>{t.latest?`Sampling every ${t.latest.state.interval_minutes} min`:'Calibrated · waiting for a reading'}</small></Link>)}</div> :
      <div className="table-scroll"><table className="device-table"><caption className="sr-only">Devices matching the selected filters</caption><thead><tr><th>Device</th><th>Location</th><th>Health</th><th>Risk</th><th>Sampling</th><th>Last reading</th></tr></thead><tbody>{visible.map(t=><tr key={t.asset.id}>
        <td><Link className="device-link" href={`/assets/${t.asset.id}`}><span className={`device-icon ${t.asset.equipment_type}`}><DeviceIcon type={t.asset.equipment_type}/></span><span><strong>{t.asset.name}</strong><small>{equipmentLabel(t.asset.equipment_type)}</small></span></Link></td>
        <td data-label="Location">{t.asset.location}</td><td data-label="Health"><div className="health-cell"><strong>{percent(t.latest?.state.health)}</strong><HealthBar value={t.latest?.state.health} risk={t.latest?.state.risk_class}/></div></td>
        <td data-label="Risk"><Badge status={t.latest?.state.risk_class||'unknown'}/></td><td data-label="Sampling">{t.latest?`${t.latest.state.interval_minutes} min`:'—'}</td><td data-label="Last reading" className="muted">{t.latest?timestamp(t.latest.telemetry.timestamp):'Awaiting first reading'}</td>
      </tr>)}</tbody></table></div>}
  </Panel>;
}
function HealthBar({value,risk}:{value?:number;risk?:string}) {return <span className={`health-track ${risk||''}`}><i style={{width:`${(value||0)*100}%`}}/></span>;}

export function DeviceDetail({twin,history,historyLoading,historyError}:{twin:Twin;history:Observation[];historyLoading:boolean;historyError:string}) {
  const o=twin.latest;
  const [range,setRange]=useState('all');
  const newest=history.at(-1)?.telemetry.timestamp;
  const shown=range==='all'||!newest?history:history.filter(h=>Date.parse(h.telemetry.timestamp)>=Date.parse(newest)-Number(range)*60000);
  return <>
    <div className="detail-navigation"><Link href="/assets">All devices</Link><span>/</span><span>{twin.asset.name}</span></div>
    <section className="device-summary"><div className="device-title"><span className={`device-icon large ${twin.asset.equipment_type}`}><DeviceIcon type={twin.asset.equipment_type} size={30}/></span><div><h2>{twin.asset.name}</h2><p>{twin.asset.location} · {equipmentLabel(twin.asset.equipment_type)}</p><small>{twin.asset.id}</small></div></div>
      <div><span className="field-caption">Health score</span><strong className="big-number">{percent(o?.state.health)}</strong></div><div><span className="field-caption">Current condition</span><Badge status={o?.state.risk_class||'unknown'}/></div><div><span className="field-caption">Sampling interval</span><strong className="big-number">{o?.state.interval_minutes??'—'}<small> min</small></strong></div>
    </section>
    <div className="detail-context"><Activity size={18}/><p>{!o?'Calibration is complete. Advance time in the Simulation lab to collect the first reading.':o.state.risk_class==='high'?'This device is at high simulated risk. Review its readings and maintenance record before deciding what to do.':'Health compares the latest observation with this device’s calibration baseline.'}</p><Link href={twin.alert_active?'/alerts':'/simulations'} className="text-button">{twin.alert_active?'View maintenance':'Open simulation'}</Link></div>
    <div className="sensor-stats">{features.map(f=><div key={f.key}><span>{f.name}</span><strong>{o?.telemetry.readings[f.key].toFixed(f.key==='power_w'?0:2)??'—'}<small>{f.unit}</small></strong></div>)}</div>
    <div className="two-col"><Panel title="Health over time" description="Higher is healthier. Readings are spaced by adaptive sampling." action={<label className="compact-label"><span className="sr-only">History window</span><select value={range} onChange={e=>setRange(e.target.value)}><option value="all">Latest 500 readings</option><option value="60">Last simulated hour</option><option value="1440">Last simulated day</option></select></label>}>
      {historyError?<p className="inline-error" role="alert">{historyError}</p>:historyLoading?<div className="chart-loading" role="status">Loading device history…</div>:<Trend history={shown} domain={[0,100]} unit="%"/>}<div className="panel-foot">{shown.length} readings shown · timestamps in UTC</div>
    </Panel><Panel title="What is affecting health?" description="Each contribution reduces the health score from 100%."><div className="contributions">{features.map(f=><div key={f.key}><span>{f.name}</span><div><i style={{width:`${(o?.state.contributions[f.key]||0)*100/.3}%`,background:f.color}}/></div><strong>{((o?.state.contributions[f.key]||0)*100).toFixed(1)} pts</strong></div>)}</div><div className="explanation-grid"><div><small>Anomaly detector</small><strong>{!o?'Awaiting reading':o.state.isolation_anomaly?'Unusual reading':'Normal reading'}</strong></div><div><small>Consecutive flags</small><strong>{o?.state.flagged_streak??'—'}</strong></div></div><p className="section-note">Contributions come from the weighted health model. They are not feature importance from the anomaly detector.</p></Panel></div>
    <Panel title="Sensor history" description="Synthetic channels from the research model; device-specific hardware calibration is pending."><div className="sensor-chart-grid">{features.map(f=><section key={f.key}><h3>{f.name} <span>{f.unit.trim()}</span></h3><Trend history={historyError||historyLoading?[]:shown} field={f.key} color={f.color} unit={f.unit}/></section>)}<section><h3>Sampling interval <span>min</span></h3><Trend history={historyError||historyLoading?[]:shown} field="interval" color="#557a96" unit=" min" domain={[1,15]}/></section></div></Panel>
    <details className="panel disclosure"><summary>Calibration baseline and model context</summary><p className="section-note">The first simulated day establishes normal behavior. Occupancy is context and does not affect the five-channel health model.</p><div className="table-scroll"><table><thead><tr><th>Channel</th><th>Mean</th><th>Standard deviation</th><th>Unit</th></tr></thead><tbody>{features.map(f=><tr key={f.key}><td>{f.name}</td><td>{twin.calibration[f.key].mean.toFixed(3)}</td><td>{twin.calibration[f.key].sd.toFixed(3)}</td><td>{f.unit}</td></tr>)}</tbody></table></div><div className="panel-foot">{twin.retained_observations.toLocaleString()} readings stored · Occupancy: {o?.telemetry.readings.occupied==null?'unknown':o.telemetry.readings.occupied?'occupied':'unoccupied'}</div></details>
  </>;
}
