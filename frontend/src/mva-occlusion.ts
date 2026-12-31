import {boxKeys,getBox,type Box,type Domain,type Observation,type Project} from './types';

export type Position='unknown'|'clear'|'front'|'back'|'occluded';
export const positions:Record<Position,string>={unknown:'Unknown',clear:'Clear / isolated',front:'Front',back:'Back',occluded:'Occluded · depth unclear'};
export const position=(o:Observation):Position=>o.occlusion_position??'unknown';
const area=(b:Box)=>(b[2]-b[0])*(b[3]-b[1]);
/** Prefer full extent, then Player, then largest remaining positive geometry. */
export function occlusionBox(o:Observation):Box|null{
 const full=o.person_ext??o.boxes?.['class:Player'];
 if(full&&area(full)>0)return full;
 return boxKeys(o).map(k=>getBox(o,k)!).filter(b=>area(b)>0).sort((a,b)=>area(b)-area(a))[0]??null;
}
export function overlap(a:Box,b:Box){
 const intersection=Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
 const aa=area(a),bb=area(b);
 return {iou:intersection>0?intersection/(aa+bb-intersection):0,coverage:intersection>0?intersection/Math.min(aa,bb):0};
}
export type OverlapFrame={frame:number;iou:number;coverage:number;a:Position;b:Position};
export type Crossing={id:string;a:string;b:string;start:number;end:number;frames:OverlapFrame[];meanIou:number;maxIou:number;meanCoverage:number;missing:number;unclear:number};
export function validateThreshold(value:number){if(!Number.isFinite(value)||value<0||value>1)throw Error('IoU threshold must be between 0 and 1.');}
/** Sweep sorted horizontal bounds per source frame; never compare across cameras. */
export function scanCrossings(d:Domain,video:string,threshold:number):Crossing[]{
 validateThreshold(threshold);
 const frames=new Map<number,{o:Observation;box:Box}[]>();
 for(const o of Object.values(d.observations)){if(o.video_id!==video)continue;const box=occlusionBox(o);if(!box)continue;const rows=frames.get(o.frame_index)??[];rows.push({o,box});frames.set(o.frame_index,rows);}
 const runs:Crossing[]=[],last=new Map<string,Crossing>();
 for(const [frame,rows] of [...frames].sort((a,b)=>a[0]-b[0])){
  rows.sort((a,b)=>a.box[0]-b.box[0]);
  for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length&&rows[j].box[0]<rows[i].box[2];j++){
   const x=rows[i],y=rows[j];if(x.o.identity_uuid===y.o.identity_uuid)continue;
   const {iou,coverage}=overlap(x.box,y.box);if(iou<=0||iou<threshold)continue;
   const [a,b]=x.o.identity_uuid<y.o.identity_uuid?[x.o,y.o]:[y.o,x.o];
   const key=JSON.stringify([a.identity_uuid,b.identity_uuid]);let run=last.get(key);
   if(!run||run.end!==frame-1){run={id:key+':'+frame,a:a.identity_uuid,b:b.identity_uuid,start:frame,end:frame,frames:[],meanIou:0,maxIou:0,meanCoverage:0,missing:0,unclear:0};runs.push(run);last.set(key,run);}
   const pa=position(a),pb=position(b);
   run.end=frame;run.frames.push({frame,iou,coverage,a:pa,b:pb});run.meanIou+=iou;run.meanCoverage+=coverage;run.maxIou=Math.max(run.maxIou,iou);
   if(pa==='unknown'||pb==='unknown')run.missing++;
   else if(!((pa==='front'&&pb==='back')||(pa==='back'&&pb==='front')))run.unclear++;
  }
 }
 for(const r of runs){r.meanIou/=r.frames.length;r.meanCoverage/=r.frames.length;}
 return runs.sort((a,b)=>b.missing-a.missing||b.unclear-a.unclear||a.start-b.start||a.id.localeCompare(b.id));
}
export type Assignment={identity:string;position:Position};
export type RangeRequest={video:string;start:number;end:number;assignments:Assignment[];onlyMissing:boolean;overlapThreshold?:number};
export type OcclusionPlan={projectId:string;revision:number;request:RangeRequest;entries:{id:string;before:Observation;position:Position}[];frames:number;skipped:number;unchanged:number};
export function planOcclusion(project:Project,request:RangeRequest):OcclusionPlan{
 const {video,start,end,assignments,onlyMissing,overlapThreshold}=request,v=project.videos[video];
 if(!v||!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||end<start||end>=v.frame_count)throw Error('Enter a valid inclusive source-frame range.');
 if(!assignments.length||new Set(assignments.map(a=>a.identity)).size!==assignments.length||assignments.some(a=>!project.state.identities[a.identity]||!Object.hasOwn(positions,a.position)))throw Error('Select distinct valid local tracks and positions.');
 if(overlapThreshold!==undefined){validateThreshold(overlapThreshold);if(assignments.length!==2)throw Error('Overlap-only edits require exactly two tracks.');}
 const byFrame=new Map<number,Map<string,Observation>>(),target=new Map(assignments.map(a=>[a.identity,a.position]));
 for(const o of Object.values(project.state.observations)){if(o.video_id!==video||o.frame_index<start||o.frame_index>end||!target.has(o.identity_uuid)||!occlusionBox(o))continue;const rows=byFrame.get(o.frame_index)??new Map();rows.set(o.identity_uuid,o);byFrame.set(o.frame_index,rows);}
 const entries:OcclusionPlan['entries']=[];let frames=0,skipped=0,unchanged=0;
 for(const [,rows] of byFrame){
  if(overlapThreshold!==undefined){const a=rows.get(assignments[0].identity),b=rows.get(assignments[1].identity);if(!a||!b)continue;const {iou}=overlap(occlusionBox(a)!,occlusionBox(b)!);if(iou<=0||iou<overlapThreshold)continue;}
  // For simultaneous pair assignment, preserve a conflicting existing label by skipping the entire frame.
  const blocked=(o:Observation)=>onlyMissing&&position(o)!=='unknown'&&position(o)!==target.get(o.identity_uuid);
  if(overlapThreshold!==undefined&&[...rows.values()].some(blocked)){skipped+=rows.size;continue;}
  let changed=false;
  for(const o of rows.values()){
   const p=target.get(o.identity_uuid)!;
   if(blocked(o)){skipped++;continue;}
   const flag=p==='unknown'?null:p==='back'||p==='occluded';
   if(position(o)===p&&o.occluded===flag){unchanged++;continue;}
   entries.push({id:o.id,before:structuredClone(o),position:p});changed=true;
  }
  if(changed)frames++;
 }
 if(entries.length>25000)throw Error('Too many observations for one edit. Use a smaller frame range.');
 return {projectId:project.id,revision:project.revision,request:structuredClone(request),entries,frames,skipped,unchanged};
}
export function applyOcclusionPlan(project:Project,d:Domain,plan:OcclusionPlan){
 if(project.id!==plan.projectId||project.revision!==plan.revision)throw Error('Annotations changed. Preview again.');
 // Validate each exact snapshot before writing any changes.
 for(const e of plan.entries){if(JSON.stringify(d.observations[e.id])!==JSON.stringify(e.before))throw Error('Annotations changed. Preview again.');}
 for(const e of plan.entries){const o=d.observations[e.id],p=e.position;
  if(p==='unknown'){delete o.occlusion_position;o.occluded=null;}else{o.occlusion_position=p;o.occluded=p==='back'||p==='occluded';}
  if(o.occluded!==false&&o.geometry_link==='equal')o.geometry_link='independent';
  o.review_state='draft';
 }
}
