import {boxKeys,identityVideoScopes,type Domain,type Project} from './types';
import {deleteCameraTrack} from './multicam-track-controls';
import type {CameraSession,AppearanceRun,CameraTiming} from './multicam';
export function runsOf(frames:Iterable<number>):AppearanceRun[]{
 const runs:AppearanceRun[]=[];for(const f of [...new Set(frames)].sort((a,b)=>a-b)){const last=runs.at(-1);if(last&&f===last.end+1)last.end=f;else runs.push({start:f,end:f});}return runs;
}
export function localAppearanceRuns(state:Domain|undefined,video:string,identity:string):AppearanceRun[]{
 return runsOf(Object.values(state?.observations||{}).filter(o=>o.video_id===video&&o.identity_uuid===identity&&boxKeys(o).length>0).map(o=>o.frame_index));
}
export type IdentityConflict={camera:string;video:string;frame:number;kind:'local'|'global';id:number|null;tracks:string[]};
export function identityConflicts(state:Domain,session:Pick<CameraSession,'cameras'|'people'|'assignments'>):IdentityConflict[]{
 const cameras=new Map(session.cameras.map(c=>[c.video_id,c.name])),people=new Map(session.people.map(p=>[p.id,p.person_id]));
 const links=new Map(session.assignments.map(a=>[a.video_id+':'+a.identity_uuid,people.get(a.person_uuid)])),seen=new Map<string,IdentityConflict>(),conflicts:IdentityConflict[]=[];
 for(const o of Object.values(state.observations)){
  const camera=cameras.get(o.video_id),boxes=boxKeys(o).length;if(!camera||!boxes)continue;
  const local=state.identities[o.identity_uuid]?.person_id??null,global=links.get(o.video_id+':'+o.identity_uuid);
  if(boxes>1)conflicts.push({camera,video:o.video_id,frame:o.frame_index,kind:'local',id:local,tracks:[o.identity_uuid]});
  if(global!==undefined){const key=o.video_id+':'+o.frame_index+':'+global;const old=seen.get(key);
   if(old){if(old.tracks.length===1)conflicts.push(old);old.tracks.push(o.identity_uuid)}
   else seen.set(key,{camera,video:o.video_id,frame:o.frame_index,kind:'global',id:global,tracks:[o.identity_uuid]});
  }
 }
 return conflicts.sort((a,b)=>a.camera.localeCompare(b.camera)||a.frame-b.frame);
}
export function sessionStatistics(project:Project,session:CameraSession,timings:Record<string,CameraTiming>={}){
 const cameras=new Map(session.cameras.map(c=>[c.video_id,c])),people=new Map(session.people.map(p=>[p.id,p]));
 const linked=new Map(session.assignments.map(a=>[a.video_id+':'+a.identity_uuid,people.get(a.person_uuid)]));
 const data=new Map<string,{video:string;identity:string;frames:Set<number>;boxes:number}>();
 for(const seg of Object.values(project.state.segments))if(cameras.has(seg.video_id))data.set(seg.video_id+':'+seg.identity_uuid,{video:seg.video_id,identity:seg.identity_uuid,frames:new Set(),boxes:0});
 for(const o of Object.values(project.state.observations)){const n=boxKeys(o).length;if(!n||!cameras.has(o.video_id))continue;
  const key=o.video_id+':'+o.identity_uuid;let t=data.get(key);if(!t){t={video:o.video_id,identity:o.identity_uuid,frames:new Set(),boxes:0};data.set(key,t)}t.frames.add(o.frame_index);t.boxes+=n;
 }
 const tracks=[...data.values()].map(t=>{
  const runs=runsOf(t.frames),first=runs[0]?.start??null,last=runs.at(-1)?.end??null,span=first===null||last===null?0:last-first+1;
  const person=linked.get(t.video+':'+t.identity),total=project.videos[t.video]?.frame_count||0;
  const offset=cameras.get(t.video)!.offset_seconds,timing=timings[t.video];
  return {offsetSeconds:offset,firstSessionSeconds:first!==null&&timing?.seconds[first]!==undefined?timing.seconds[first]+offset:null,lastSessionSeconds:last!==null&&timing?.seconds[last]!==undefined?timing.seconds[last]+offset:null,video:t.video,camera:cameras.get(t.video)!.name,identity:t.identity,local:project.state.identities[t.identity]?.person_id??null,global:person?.person_id??null,group:person?.color_group??null,boxes:t.boxes,annotated:t.frames.size,total,first,last,fullCoverage:total?t.frames.size/total:0,spanCoverage:span?t.frames.size/span:0,gaps:runs.slice(1).map((r,i)=>({start:runs[i].end+1,end:r.start-1})),missing:span-t.frames.size,runs};
 }).sort((a,b)=>(a.global??Infinity)-(b.global??Infinity)||a.camera.localeCompare(b.camera)||(a.local??0)-(b.local??0));
 return {cameras:session.cameras.length,globalIds:session.people.length,localIds:tracks.length,boxes:tracks.reduce((n,t)=>n+t.boxes,0),unassignedBoxes:tracks.filter(t=>t.global===null).reduce((n,t)=>n+t.boxes,0),tracks,conflicts:identityConflicts(project.state,session)};
}
export type SessionStats=ReturnType<typeof sessionStatistics>;
export function statisticsCsv(stats:SessionStats){
 const quote=(v:unknown)=>{let s=String(v??'');if(/^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 return [['camera','local_id','global_id','colour_group','boxes','annotated_frames','total_frames','first_frame','last_frame','offset_seconds','first_session_seconds','last_session_seconds','full_coverage','span_coverage','missing_frames','gap_ranges'].map(quote).join(','),...stats.tracks.map(t=>[t.camera,t.local,t.global,t.group,t.boxes,t.annotated,t.total,t.first,t.last,t.offsetSeconds,t.firstSessionSeconds,t.lastSessionSeconds,t.fullCoverage,t.spanCoverage,t.missing,t.gaps.map(g=>g.start+'-'+g.end).join(';')].map(quote).join(','))].join('\r\n');
}


/** Preview one exact statistics row, including non-box frame records. */
export function planStatisticsTrackDelete(project:Project,session:CameraSession,video:string,identity:string){
 const camera=session.cameras.find(c=>c.video_id===video),track=project.state.identities[identity];
 if(!camera||!project.videos[video]||!track||session.project_id!==project.id||!identityVideoScopes(project.state).get(identity)?.has(video))throw Error('This camera track is no longer available. Refresh the statistics.');
 const rows=Object.values(project.state.observations).filter(o=>o.video_id===video&&o.identity_uuid===identity);
 const boxes=rows.reduce((n,o)=>n+boxKeys(o).length,0),frames=new Set(rows.filter(o=>boxKeys(o).length).map(o=>o.frame_index)).size;
 const assignment=session.assignments.find(a=>a.video_id===video&&a.identity_uuid===identity);
 const global=session.people.find(p=>p.id===assignment?.person_uuid)?.person_id??null;
 const intervals=Object.values(project.state.intervals).filter(i=>i.video_id===video&&i.identity_uuid===identity).length;
 return {projectId:project.id,revision:project.revision,sessionId:session.id,sessionRevision:session.revision,video,identity,camera:camera.name,local:track.person_id,global,boxes,frames,records:rows.length,intervals};
}
export type StatisticsDeletePlan=ReturnType<typeof planStatisticsTrackDelete>;
/** The preview must still describe the same exact camera-local track. */
export function applyStatisticsTrackDelete(project:Project,session:CameraSession,plan:StatisticsDeletePlan){
 const fresh=planStatisticsTrackDelete(project,session,plan.video,plan.identity);
 if(JSON.stringify(fresh)!==JSON.stringify(plan))throw Error('Annotations or session links changed. Preview the deletion again.');
 return deleteCameraTrack(project.state,plan.video,plan.identity);
}
