import {useState} from 'react';
import {api} from './api';
import {Button} from './components/ui/button';
import {Input} from './components/ui/input';
import {NativeSelect} from './components/ui/native-select';
import type {Project,Video} from './types';
import type {CameraSession} from './multicam';
type Preview={checkpoint?:{camera_id:string;time_seconds:number}|null;name:string;boxes:number;people:number;missing_local_ids:number;cameras:{camera_id:string;video_name:string;width:number;height:number;frame_count:number;fps:number;skip_frames:number;offset_seconds:number|null;source_sha256:string|null;reviewed_frames:number;boxes:number}[]};
export function PitchImport({projectId,videos,disabled,onCreated,onBusy}:{projectId:string;videos:Video[];disabled:boolean;onCreated:(s:CameraSession)=>Promise<void>;onBusy:(b:boolean)=>void}){
 const [file,setFile]=useState<File|null>(null),[preview,setPreview]=useState<Preview|null>(null),[mapping,setMapping]=useState<Record<string,string>>({}),[error,setError]=useState(''),[busy,setBusy]=useState(false),[confirmed,setConfirmed]=useState(false),[restoreProgress,setRestoreProgress]=useState(false);
 const compatible=(v:Video,c:Preview['cameras'][number])=>v.status==='ready'&&v.width===c.width&&v.height===c.height&&v.frame_count===c.frame_count&&Math.abs(v.nominal_fps-c.fps)<=.02&&(!c.source_sha256||v.source_hash?.toLowerCase()===c.source_sha256.toLowerCase());
 async function run(fn:()=>Promise<void>){setError('');setBusy(true);onBusy(true);try{await fn()}catch(e){setError(String(e))}finally{setBusy(false);onBusy(false)}}
 const valid=preview&&preview.cameras.every(c=>videos.some(v=>v.id===mapping[c.camera_id]&&compatible(v,c)))&&new Set(Object.values(mapping)).size===preview.cameras.length;
 return <details className="border-t border-border pt-3" open><summary className="font-semibold cursor-pointer">Import portable PitchStudio JSON</summary><div className="grid gap-3 pt-3">
 <p className="text-sm text-muted-foreground">Upload and index the original videos above, then choose an annotation manifest. Import keeps the original source frame numbers and only accepts unannotated target recordings.</p>
 <Input type="file" accept=".json,application/json" aria-label="PitchStudio annotation JSON" disabled={disabled||busy} onChange={e=>{setFile(e.target.files?.[0]||null);setPreview(null);setMapping({});setConfirmed(false);setRestoreProgress(false)}}/>
 <Button variant="outline" disabled={!file||disabled||busy} onClick={()=>void run(async()=>{const body=new FormData();body.append('file',file!);const p=await api<Preview>(`/projects/${projectId}/pitch-import/preview`,{method:'POST',body});setPreview(p);setMapping(Object.fromEntries(p.cameras.flatMap(c=>{const matches=videos.filter(v=>v.name===c.video_name&&compatible(v,c));return matches.length===1?[[c.camera_id,matches[0].id]]:[]})));setConfirmed(false);setRestoreProgress(false)})}>Read and validate manifest</Button>
 {preview&&<><p className="text-sm"><strong>{preview.name}</strong> · {preview.boxes.toLocaleString()} editable boxes · {preview.people} parent identities</p>
 {preview.missing_local_ids>0&&<p className="text-sm text-muted-foreground">{preview.missing_local_ids.toLocaleString()} boxes lack a local ID. Separate provisional tracks will be created; conflicting global links stay unassigned.</p>}
 {preview.cameras.map(c=><label key={c.camera_id} className="text-sm">{c.camera_id} · {c.video_name}<small className="block text-muted-foreground">{c.width} × {c.height} · {c.frame_count} frames · {c.fps} fps · skip {c.skip_frames} {c.offset_seconds!=null&&' · offset '+c.offset_seconds+' s'} · {c.boxes} boxes</small>
 <NativeSelect value={mapping[c.camera_id]||''} disabled={disabled||busy} onChange={e=>{setMapping(m=>({...m,[c.camera_id]:e.target.value}));setConfirmed(false)}}><option value="">Choose exact source recording</option>{videos.map(v=><option key={v.id} disabled={!compatible(v,c)} value={v.id}>{v.name} · {v.id.slice(0,6)}</option>)}</NativeSelect></label>)}
 <label className="flex gap-2 items-start text-sm"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>I have verified the video mappings; imported identities and boxes are suggestions, not verified ground truth.</label>
 {preview.checkpoint&&<p className="text-sm">Resume position: {preview.checkpoint.camera_id} · {preview.checkpoint.time_seconds.toFixed(3)} s. Camera synchronization will be restored automatically.</p>}
 {(preview.checkpoint||preview.cameras.some(c=>c.reviewed_frames>0))&&<label className="flex gap-2 items-start text-sm"><input type="checkbox" checked={restoreProgress} disabled={disabled||busy} onChange={e=>setRestoreProgress(e.target.checked)}/>This is my previously exported checkpoint. Restore checked-frame progress and saved identity links ({preview.cameras.reduce((n,c)=>n+c.reviewed_frames,0)} reviewed frames).</label>}
 <Button disabled={!valid||!confirmed||disabled||busy} onClick={()=>void run(async()=>{const project=await api<Project>(`/projects/${projectId}`);const body=new FormData();body.append('file',file!);body.append('video_mapping',JSON.stringify(mapping));body.append('project_revision',String(project.revision));body.append('restore_progress',String(restoreProgress));const result=await api<{session:CameraSession;warnings:Record<string,number>}>(`/projects/${projectId}/pitch-import`,{method:'POST',body});await onCreated(result.session)})}>Import editable annotations</Button></>}
 {error&&<p className="error" role="alert">{error}</p>}
 </div></details>
}
