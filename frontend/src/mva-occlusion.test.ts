import {describe,it,expect} from 'vitest';
import {applyOcclusionPlan,occlusionBox,overlap,planOcclusion,scanCrossings,type RangeRequest} from './mva-occlusion';
import {emptyObservation,validateDomain,type Domain,type Project,type Video,type Box} from './types';
function fixture(){
 const d:Domain={identities:{a:{id:'a',person_id:10,name:'A'},b:{id:'b',person_id:11,name:'B'},c:{id:'c',person_id:12,name:'C'}},segments:{},observations:{},intervals:{},links:{},reviews:{},object_types:{},proposal_reviews:{}};
 const vids=Object.fromEntries(['v','other'].map(id=>[id,{id,name:id,width:100,height:100,frame_count:12} as Video]));
 const project:Project={id:'p',name:'test',revision:3,state:d,videos:vids};
 function add(id:string,f:number,box:Box|null,video='v'){
  const seg=video+id;d.segments[seg]={id:seg,video_id:video,identity_uuid:id,start:0,end:null,status:'verified'};
  const o=emptyObservation(video,f,id,seg);o.person_visible=box;d.observations[o.id]=o;return o;
 }
 for(const f of [0,1,2,4,5]){add('a',f,[0,0,20,20]);add('b',f,[10,0,30,20]);}
 add('a',3,[0,0,20,20]);add('b',3,[20,0,40,20]);add('c',1,null);add('c',2,[60,60,80,80]);add('a',0,[0,0,20,20],'other');add('b',0,[10,0,30,20],'other');
 return {d,project,add};
}
const request:RangeRequest={video:'v',start:0,end:5,assignments:[{identity:'a',position:'front'},{identity:'b',position:'back'}],onlyMissing:true,overlapThreshold:.05};
describe('camera occlusion crossing review',()=>{
 it('computes exact IoU and smaller-box coverage, including containment and edge contact',()=>{
  expect(overlap([0,0,20,20],[10,0,30,20])).toEqual({iou:1/3,coverage:.5});
  expect(overlap([0,0,20,20],[5,5,10,10])).toEqual({iou:.0625,coverage:1});
  expect(overlap([0,0,20,20],[20,0,30,20]).iou).toBe(0);
 });
 it('uses full extent then Player box then largest positive geometry',()=>{const {add}=fixture();const o=add('c',7,[0,0,20,20]);o.boxes={'class:Player':[0,0,10,10],'class:Other':[0,0,30,30]};expect(occlusionBox(o)).toEqual([0,0,10,10]);o.person_ext=[0,0,40,40];expect(occlusionBox(o)).toEqual(o.person_ext);delete o.boxes['class:Player'];o.person_ext=null;expect(occlusionBox(o)).toEqual([0,0,30,30]);});
 it('groups contiguous pair frames, excludes another camera, nonoverlap, metadata-only and filters by threshold',()=>{
  const {d}=fixture();const runs=scanCrossings(d,'v',.1);expect(runs.map(r=>[r.a,r.b,r.start,r.end,r.missing])).toEqual([['a','b',0,2,3],['a','b',4,5,2]]);
  expect(runs[0].meanIou).toBeCloseTo(1/3);expect(runs[0].maxIou).toBeCloseTo(1/3);expect(runs[0].meanCoverage).toBe(.5);expect(scanCrossings(d,'v',.4)).toEqual([]);expect(scanCrossings(d,'other',.1)).toHaveLength(1);
  expect(()=>scanCrossings(d,'v',NaN)).toThrow('threshold');
 });
 it('edits both tracks only when overlapping, preserves fractions, boxes, metadata and another camera',()=>{
  const {d,project}=fixture();const a=Object.values(d.observations).find(o=>o.video_id==='v'&&o.identity_uuid==='a'&&o.frame_index===0)!;a.occlusion_fraction=.2;a.evidence_note='keep';a.review_state='approved';
  const before=structuredClone(d),plan=planOcclusion(project,request);expect(plan.entries).toHaveLength(10);expect(plan.frames).toBe(5);
  applyOcclusionPlan(project,d,plan);validateDomain(d,project.videos);
  expect(d.observations[a.id]).toMatchObject({occlusion_position:'front',occluded:false,occlusion_fraction:.2,evidence_note:'keep',review_state:'draft',person_visible:a.person_visible});
  for(const o of Object.values(d.observations)){if(o.video_id!=='v'||o.frame_index===3||o.identity_uuid==='c')expect(o).toEqual(before.observations[o.id]);else expect(o.occlusion_position).toBe(o.identity_uuid==='a'?'front':'back');}
  expect(scanCrossings(d,'v',.05).every(r=>r.missing===0&&r.unclear===0)).toBe(true);
 });
 it('preserves conflicting explicit positions atomically for pair frames and permits conscious overwrite',()=>{
  const {d,project}=fixture();const a=Object.values(d.observations).find(o=>o.video_id==='v'&&o.identity_uuid==='a'&&o.frame_index===0)!;a.occlusion_position='back';a.occluded=true;
  const p=planOcclusion(project,request);expect(p.skipped).toBe(2);expect(p.entries).toHaveLength(8);applyOcclusionPlan(project,d,p);
  expect(scanCrossings(d,'v',.05)[0].missing).toBe(1);
  const force=planOcclusion(project,{...request,onlyMissing:false});expect(force.entries).toHaveLength(2);applyOcclusionPlan(project,d,force);expect(a.occlusion_position).toBe('front');
 });
 it('supports a manual range for one track, ignores absent boxes, includes non-overlap and clears explicit position only on request',()=>{
  const {d,project}=fixture();const p=planOcclusion(project,{video:'v',start:2,end:6,assignments:[{identity:'a',position:'occluded'}],onlyMissing:true});
  expect(p.frames).toBe(4);applyOcclusionPlan(project,d,p);
  const clear=planOcclusion(project,{video:'v',start:3,end:3,assignments:[{identity:'a',position:'unknown'}],onlyMissing:false});applyOcclusionPlan(project,d,clear);
  expect(d.observations[clear.entries[0].id].occlusion_position).toBeUndefined();expect(d.observations[clear.entries[0].id].occluded).toBeNull();
 });
 it('rejects stale revision or observation and invalid ranges/duplicate tracks without partial edits',()=>{
  const {d,project}=fixture();const p=planOcclusion(project,request);project.revision++;expect(()=>applyOcclusionPlan(project,d,p)).toThrow('changed');project.revision--;
  d.observations[p.entries.at(-1)!.id].evidence_note='edited';const before=structuredClone(d);expect(()=>applyOcclusionPlan(project,d,p)).toThrow('changed');expect(d).toEqual(before);
  expect(()=>planOcclusion(project,{...request,end:12})).toThrow('range');expect(()=>planOcclusion(project,{...request,assignments:[request.assignments[0],request.assignments[0]]})).toThrow('distinct');
 });
});
