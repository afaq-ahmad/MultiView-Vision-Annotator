import {boxKeys,videoIdentityIds,type Domain} from './types';
import {moveLocalRange} from './pitch-range';
import {deleteCameraTrack} from './multicam-track-controls';
export function planMerge(d:Domain,video:string,sourceNumbers:number[],targetNumber:number,start:number,end:number,frameCount:number){
 if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||end<start||end>=frameCount||!Number.isSafeInteger(targetNumber)||targetNumber<1)throw Error('Select a positive target ID and valid inclusive source frame range.');
 const tracks=[...videoIdentityIds(d,video)].map(id=>d.identities[id]);
 const sources=sourceNumbers.map(n=>tracks.find(t=>t.person_id===n)?.id);
 if(sources.some(id=>!id)||sourceNumbers.includes(targetNumber))throw Error('Choose existing source IDs different from the target.');
 const target=tracks.find(t=>t.person_id===targetNumber)?.id;
 const selected=new Set(sources as string[]),byFrame=new Map<number,{id:string;local:number|null;identity:string}[]>();
 let count=0;
 for(const o of Object.values(d.observations)){
  if(o.video_id!==video||o.frame_index<start||o.frame_index>end||(!selected.has(o.identity_uuid)&&o.identity_uuid!==target)||!boxKeys(o).length)continue;
  if(selected.has(o.identity_uuid))count++;
  const list=byFrame.get(o.frame_index)||[];list.push({id:o.id,local:d.identities[o.identity_uuid].person_id,identity:o.identity_uuid});byFrame.set(o.frame_index,list)
 }
 if(!count)throw Error('No source boxes in the selected range.');
 return {video,sourceNumbers,targetNumber,start,end,frameCount,count,sources:sources as string[],target,conflicts:[...byFrame].filter(([,rows])=>rows.length>1&&rows.some(r=>selected.has(r.identity))).map(([frame,rows])=>({frame,rows})).sort((a,b)=>a.frame-b.frame)};
}
export type MergePlan=ReturnType<typeof planMerge>;
export function applyMerge(d:Domain,plan:MergePlan,choices:Record<number,string>){
 const fresh=planMerge(d,plan.video,plan.sourceNumbers,plan.targetNumber,plan.start,plan.end,plan.frameCount);
 if(JSON.stringify(fresh)!==JSON.stringify(plan))throw Error('Tracks changed. Preview again.');
 for(const conflict of plan.conflicts){const keep=choices[conflict.frame];if(!conflict.rows.some(r=>r.id===keep))throw Error('Choose a box to retain at every conflicting frame.');}
 // The caller applies the entire operation to a cloned state. Deletions are explicit
 // and the native undo log restores every discarded box and source track.
 for(const conflict of plan.conflicts)for(const row of conflict.rows)if(row.id!==choices[conflict.frame])delete d.observations[row.id];
 let target=plan.target;
 for(const source of plan.sources){
  if(Object.values(d.observations).some(o=>o.video_id===plan.video&&o.identity_uuid===source&&o.frame_index>=plan.start&&o.frame_index<=plan.end&&boxKeys(o).length))target=moveLocalRange(d,plan.video,source,plan.start,plan.end,plan.targetNumber,plan.frameCount).target;
  if(plan.start===0&&plan.end===plan.frameCount-1&&!Object.values(d.observations).some(o=>o.video_id===plan.video&&o.identity_uuid===source))deleteCameraTrack(d,plan.video,source);
 }
 if(!target)throw Error('No target boxes remain.');
 return target;
}
