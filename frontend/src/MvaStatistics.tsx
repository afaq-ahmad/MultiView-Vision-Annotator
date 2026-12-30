import {Fragment,useMemo,useState} from 'react';
import {Trash2,Undo2} from 'lucide-react';
import {planStatisticsTrackDelete,sessionStatistics,statisticsCsv,type StatisticsDeletePlan} from './mva-stats';
import type {Project} from './types';
import type {CameraSession,CameraTiming} from './multicam';
import {Button} from './components/ui/button';
import {Input} from './components/ui/input';
import {NativeSelect} from './components/ui/native-select';

type Props={project:Project;session:CameraSession;timings:Record<string,CameraTiming>;
 onJump:(video:string,frame:number,identity?:string)=>void;onDelete:(plan:StatisticsDeletePlan)=>void;
 onUndo:()=>void;undoLabel?:string;editBlocked?:string;saveError?:string;onRetry:()=>void};
export function MvaStatistics({project,session,timings,onJump,onDelete,onUndo,undoLabel,editBlocked,saveError,onRetry}:Props){
 const stats=useMemo(()=>sessionStatistics(project,session,timings),[project.state,project.videos,session,timings]);
 const [camera,setCamera]=useState(''),[query,setQuery]=useState(''),[sort,setSort]=useState('global'),[unassigned,setUnassigned]=useState(false),[zeroOnly,setZeroOnly]=useState(false);
 const filtered=stats.tracks.filter(t=>(!camera||t.video===camera)&&(!unassigned||t.global===null)&&(!query||[t.local,t.global,t.group].some(x=>String(x??'').toLowerCase()===query.trim().toLowerCase())));
 const tracks=filtered.filter(t=>!zeroOnly||t.boxes===0).sort((a,b)=>sort==='gaps'?b.missing-a.missing:sort==='count'?b.annotated-a.annotated:sort==='coverage'?a.spanCoverage-b.spanCoverage:0);
 const zeroCount=filtered.filter(t=>t.boxes===0).length;
 const [limit,setLimit]=useState(100),[conflictIndex,setConflictIndex]=useState(0);
 const [preview,setPreview]=useState<StatisticsDeletePlan|null>(null),[deleteError,setDeleteError]=useState('');
 const resetPreview=()=>{setPreview(null);setDeleteError('');};
 function prepare(video:string,identity:string){
  resetPreview();
  try{setPreview(planStatisticsTrackDelete(project,session,video,identity));}catch(e){setDeleteError(String(e));}
 }
 function confirm(){
  if(!preview||editBlocked)return;
  try{onDelete(preview);resetPreview();}catch(e){setDeleteError(String(e));setPreview(null);}
 }
 function download(format:'csv'|'json'){const blob=new Blob([format==='csv'?statisticsCsv(stats):JSON.stringify(stats,null,2)],{type:format==='csv'?'text/csv':'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='mva-session-statistics.'+format;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 return <div className="grid gap-3"><div className="grid grid-cols-3 gap-3">{Object.entries({Cameras:stats.cameras,'Global IDs':stats.globalIds,'Local IDs':stats.localIds,Boxes:stats.boxes,Unassigned:stats.unassignedBoxes,Conflicts:stats.conflicts.length}).map(([name,value])=><div className="rounded-lg border p-2" key={name}><small>{name}</small><strong className="block text-xl">{value.toLocaleString()}</strong></div>)}</div>
 <div className="flex flex-wrap gap-2"><Button size="sm" onClick={()=>download('csv')}>Download CSV</Button><Button size="sm" onClick={()=>download('json')}>Download JSON</Button>{stats.conflicts.length>0&&<Button variant="destructive" onClick={()=>{const c=stats.conflicts[conflictIndex%stats.conflicts.length];setConflictIndex(i=>i+1);onJump(c.video,c.frame,c.tracks[0])}}>Find next conflict ({stats.conflicts.length})</Button>}</div>
 {stats.conflicts.length>0&&<div className="max-h-36 overflow-auto text-sm text-red-400">{stats.conflicts.slice(0,100).map((c,i)=><button className="block text-left underline" key={i} onClick={()=>onJump(c.video,c.frame,c.tracks[0])}>{c.camera}, frame {c.frame}: duplicate {c.kind} ID {c.id}</button>)}</div>}
 <div className="flex flex-wrap gap-2"><NativeSelect aria-label="Filter camera" value={camera} onChange={e=>{setCamera(e.target.value);resetPreview();setLimit(100)}}><option value="">All cameras</option>{session.cameras.map(c=><option key={c.video_id} value={c.video_id}>{c.name}</option>)}</NativeSelect><Input className="w-40" placeholder="Exact ID or group" value={query} onChange={e=>{setQuery(e.target.value);resetPreview();setLimit(100)}}/><NativeSelect aria-label="Sort tracks" value={sort} onChange={e=>{setSort(e.target.value);resetPreview();setLimit(100)}}><option value="global">Global ID</option><option value="gaps">Most missing</option><option value="count">Most annotated</option><option value="coverage">Lowest span coverage</option></NativeSelect><label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={unassigned} onChange={e=>{setUnassigned(e.target.checked);resetPreview();setLimit(100)}}/>Unassigned only</label><label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={zeroOnly} onChange={e=>{setZeroOnly(e.target.checked);resetPreview();setLimit(100)}}/>Zero boxes only ({zeroCount})</label></div>
 <p className="text-xs text-muted-foreground">Coverage uses unique original video frames. Internal gaps may reflect genuine absence or occlusion; review them visually. Delete removes the entire selected camera-local track, not the global player. Filter zero boxes to find empty IDs, including those linked to a global player.</p>
 {editBlocked&&<p className="text-xs text-muted-foreground" role="status">{editBlocked}</p>}
 {saveError&&<div role="alert" className="mc-error">{saveError} <Button size="sm" variant="outline" onClick={onRetry}>Retry annotation save</Button></div>}
 {deleteError&&<p role="alert" className="mc-error">{deleteError}</p>}
 {undoLabel&&<div className="flex flex-wrap items-center gap-2" role="status"><span>{undoLabel}</span><Button size="sm" variant="outline" disabled={!!editBlocked} onClick={()=>{resetPreview();onUndo()}}><Undo2/>Undo delete</Button></div>}
 <div className="overflow-auto max-h-[55vh]"><table className="min-w-[740px] w-full text-xs"><thead><tr><th>Camera / local / global</th><th>Boxes</th><th>Frames / total</th><th>First–last</th><th>Session time (s)</th><th>Full / span</th><th>Missing ranges</th><th>Action</th></tr></thead><tbody>
 {tracks.slice(0,limit).map(t=>{const selected=preview?.video===t.video&&preview.identity===t.identity;const rowLabel=`${t.camera} · L${t.local??'?'} · G${t.global??'—'}`;return <Fragment key={t.video+':'+t.identity}><tr className="border-t"><td className="py-2"><button className="underline text-left" onClick={()=>onJump(t.video,t.first??0,t.identity)}>{rowLabel}{t.group?' · '+t.group:''}</button><div className="relative h-2 bg-muted rounded overflow-hidden">{t.gaps.map(g=><span key={'gap'+g.start} style={{position:'absolute',left:100*g.start/Math.max(1,t.total)+'%',width:100*(g.end-g.start+1)/Math.max(1,t.total)+'%',background:'#ef4444',height:'100%'}}/>)}{t.runs.map(r=><span key={r.start} style={{position:'absolute',left:100*r.start/Math.max(1,t.total)+'%',width:100*(r.end-r.start+1)/Math.max(1,t.total)+'%',background:'#22c55e',height:'100%'}}/>)}</div></td><td>{t.boxes}</td><td>{t.annotated}/{t.total}</td><td>{t.first??'—'}–{t.last??'—'}</td><td>{t.firstSessionSeconds?.toFixed(2)??'—'}–{t.lastSessionSeconds?.toFixed(2)??'—'}</td><td>{(t.fullCoverage*100).toFixed(1)}% / {(t.spanCoverage*100).toFixed(1)}%</td><td>{t.missing} {t.gaps.slice(0,10).map(g=><button key={g.start} className="underline text-red-400 mr-1" onClick={()=>onJump(t.video,g.start,t.identity)}>{g.start}–{g.end}</button>)}{t.gaps.length>10?'…':''}</td><td><Button size="sm" variant="ghost" className="text-destructive" aria-label={`Delete ${rowLabel}`} aria-expanded={selected} disabled={!!editBlocked} onClick={()=>selected?resetPreview():prepare(t.video,t.identity)}><Trash2/>Delete</Button></td></tr>
 {selected&&preview&&<tr className="border-t"><td colSpan={8} className="p-2"><div className="grid gap-2 rounded border border-destructive/50 p-3" role="group" aria-label={`Confirm delete ${rowLabel}`}>
 <strong>Delete {rowLabel}?</strong><p>Remove {preview.boxes} boxes on {preview.frames} frames, {preview.records-preview.frames} additional frame records and {preview.intervals} invisible intervals from this camera. Associated local-track metadata may also be removed.</p>
 <p>The global player, other local IDs and all other cameras remain unchanged. This recording’s annotations are shared by any other sessions that use it. This is one undoable edit.</p><div className="flex justify-end gap-2"><Button size="sm" variant="outline" onClick={resetPreview}>Cancel</Button><Button size="sm" variant="destructive" disabled={!!editBlocked} onClick={confirm}>Confirm delete local ID</Button></div></div></td></tr>}
 </Fragment>})}
 {!tracks.length&&<tr><td colSpan={8} className="p-4 text-center text-muted-foreground">No tracks match these filters.</td></tr>}
 </tbody></table>{tracks.length>limit&&<Button onClick={()=>setLimit(n=>n+100)}>Show more ({tracks.length-limit})</Button>}</div></div>
}
