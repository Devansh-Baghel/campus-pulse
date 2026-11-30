'use client';
import { useCallback, useEffect, useState } from 'react';
import { FolderClock } from 'lucide-react';
import { api } from '../lib/api';
import { Action, Empty, Panel, virtualTime } from './ui';

type SavedSession={id:string;active:boolean;created_at:string;minute:number;seed:number};
export function SavedSessions({activeId,busy,action}:{activeId:string;busy:boolean;action:Action}) {
  const [sessions,setSessions]=useState<SavedSession[]>([]),[error,setError]=useState(''),[loading,setLoading]=useState(true);
  const refresh=useCallback(async()=>{try{setSessions(await api<SavedSession[]>('/sessions'));setError('');}catch(e){setError((e as Error).message);}finally{setLoading(false);}},[]);
  useEffect(()=>{void refresh();},[activeId,refresh]);
  return <Panel title="Saved sessions" description="Reopen a campus with its readings and maintenance records. Playback will start paused.">
    {error?<div className="inline-error" role="alert">{error}<button className="button" onClick={()=>void refresh()}>Retry</button></div>:loading?<div className="empty" role="status">Loading saved sessions…</div>:!sessions.length?<Empty title="No saved sessions">Create a campus session to start collecting readings.</Empty>:<div className="saved-sessions">{sessions.map(s=><article key={s.id} className={`saved-session ${s.id===activeId?'current':''}`}><span className="saved-icon"><FolderClock size={23}/></span><div className="grow"><h3>Seed {s.seed} <span>· {s.id.slice(0,8)}</span></h3><p>{virtualTime(s.minute)} <span>· Created {new Date(s.created_at).toLocaleString()}</span></p></div><button className="button" disabled={busy||s.id===activeId} onClick={()=>action(()=>api(`/sessions/${s.id}/activate`,{}),'Saved session reopened. Playback is paused.')}>{s.id===activeId?'Current session':'Reopen session'}</button></article>)}</div>}
  </Panel>;
}
