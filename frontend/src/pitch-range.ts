import {boxKeys,videoIdentityIds,uuid,type Domain} from './types';

/** Move existing observations only. Never draw, interpolate, or overwrite a box. */
export function moveLocalRange(d:Domain,video:string,source:string,start:number,end:number,number:number,frameCount:number):{target:string;moved:number;created:boolean}{
 if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||end<start||end>=frameCount||!Number.isSafeInteger(number)||number<1)throw Error('Choose a positive local ID and valid inclusive source frame range.');
 const ids=videoIdentityIds(d,video),original=d.identities[source];
 if(!original||!ids.has(source))throw Error('Select a track in the active camera.');
 // Attributes belong to whole native tracks; moving timed answers without a
 // review would be misleading. Player occlusion lives directly on observations.
 if(original.object_type_id||Object.keys(original.attributes||{}).length)throw Error('Range reassignment is for the single-box player workflow. Resolve track attributes first.');
 const existing=[...ids].find(id=>d.identities[id].person_id===number);
 if(existing===source)throw Error('Target ID is already the source ID.');
 const rows=Object.values(d.observations).filter(o=>o.video_id===video&&o.identity_uuid===source&&o.frame_index>=start&&o.frame_index<=end&&boxKeys(o).length>0);
 if(!rows.length)throw Error('There are no boxes in that frame range.');
 if(existing){
  const other=d.identities[existing];
  if(other.object_type_id||Object.keys(other.attributes||{}).length)throw Error('Target track has additional attributes; use the native track editor.');
  const frames=new Set(rows.map(r=>r.frame_index));
  if(Object.values(d.observations).some(o=>o.video_id===video&&o.identity_uuid===existing&&frames.has(o.frame_index)))throw Error('Target already has a box on one of these frames. Remove the duplicate or choose a different range.');
  if(Object.values(d.intervals).some(g=>g.video_id===video&&g.identity_uuid===existing&&rows.some(r=>r.frame_index>=g.start&&r.frame_index<=(g.end??Infinity))))throw Error('Target has a hidden range on these frames. Restore or change the range first.');
 }
 const target=existing||uuid(),segment=uuid();
 if(!existing)d.identities[target]={...structuredClone(original),id:target,person_id:number,name:'Track '+number};
 d.segments[segment]={id:segment,video_id:video,identity_uuid:target,start:rows.reduce((a,r)=>Math.min(a,r.frame_index),Infinity),end:rows.reduce((a,r)=>Math.max(a,r.frame_index),-Infinity),status:'verified'};
 for(const row of rows){row.identity_uuid=target;row.segment_id=segment;row.review_state='draft';}
 // Keep source identity/segments for undo, future appearances, and source
 // parent membership. Moved boxes inherit only the target's existing parent.
 return {target,moved:rows.length,created:!existing};
}
