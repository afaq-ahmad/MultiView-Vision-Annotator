import {describe,it,expect} from 'vitest';
import {applyStatisticsTrackDelete,planStatisticsTrackDelete,identityConflicts,localAppearanceRuns,sessionStatistics,statisticsCsv} from './mva-stats';
import {planMerge,applyMerge} from './mva-merge';
import {emptyObservation,validateDomain,type Domain,type Project,type Video} from './types';
import type {CameraSession} from './multicam';
function fixture(){
 const d:Domain={identities:{a:{id:'a',person_id:5,name:'5'},b:{id:'b',person_id:7,name:'7'}},segments:{a:{id:'a',video_id:'v',identity_uuid:'a',start:0,end:5,status:'verified'},b:{id:'b',video_id:'v',identity_uuid:'b',start:2,end:9,status:'verified'}},observations:{},intervals:{},links:{},reviews:{},object_types:{},proposal_reviews:{}};
 for(const [id,frames] of [['a',[0,2,5]],['b',[2,8,9]]] as const)for(const f of frames){const o=emptyObservation('v',f,id,id);o.person_visible=[10,10,40,80];o.occlusion_fraction=.2;d.observations[o.id]=o}
 const project={id:"p",name:"project",revision:0,state:d,videos:{v:{id:'v',name:'cam.mp4',width:100,height:100,frame_count:10} as Video}} as Project;
 const session={id:'session',project_id:project.id,revision:0,cameras:[{id:'c',name:'C130',video_id:'v',offset_seconds:-.2}],people:[{id:'g',person_id:10,color:'#fff',name:'G10'}],assignments:[{video_id:'v',identity_uuid:'a',person_uuid:'g'}]} as CameraSession;
 return {d,project,session}
}
describe('MVA coverage and fragment correction',()=>{
 it('includes unassigned tracks and distinct original frame coverage',()=>{const {d,project,session}=fixture();const stats=sessionStatistics(project,session);expect(stats.boxes).toBe(6);expect(stats.unassignedBoxes).toBe(3);expect(stats.tracks[0]).toMatchObject({local:5,annotated:3,missing:3,spanCoverage:.5});expect(localAppearanceRuns(d,'v','b')).toEqual([{start:2,end:2},{start:8,end:9}]);expect(statisticsCsv(stats)).toContain('"C130","7",""')});
 it('finds global collision only within a camera frame',()=>{const {d,session}=fixture();session.assignments.push({video_id:'v',identity_uuid:'b',person_uuid:'g'});expect(identityConflicts(d,session)).toMatchObject([{frame:2,kind:'global',id:10}])});
 it('requires explicit choice and preserves chosen box, occlusion and gaps',()=>{const {d,project}=fixture();const plan=planMerge(d,'v',[7],5,0,9,10);expect(plan.conflicts).toHaveLength(1);expect(()=>applyMerge(d,plan,{})).toThrow('Choose a box');const chosen=plan.conflicts[0].rows.find(r=>r.local===7)!;expect(applyMerge(d,plan,{2:chosen.id})).toBe('a');expect(Object.keys(d.identities)).toEqual(['a']);expect(d.observations[chosen.id]).toMatchObject({identity_uuid:'a',occlusion_fraction:.2});expect(localAppearanceRuns(d,'v','a')).toEqual([{start:0,end:0},{start:2,end:2},{start:5,end:5},{start:8,end:9}]);validateDomain(d,project.videos)});
});


describe('statistics row deletion',()=>{
 function rows(){
  const {project,session,d}=fixture();
  d.identities.empty={id:'empty',person_id:41,name:'Track 41'};
  d.segments.empty={id:'empty',video_id:'v',identity_uuid:'empty',start:0,end:null,status:'verified'};
  session.assignments.push({video_id:'v',identity_uuid:'empty',person_uuid:'g'});
  project.videos.other={...project.videos.v,id:'other',name:'other.mp4'};
  session.cameras.push({id:'other-camera',video_id:'other',name:'C132',offset_seconds:0});
  d.identities.sameNumber={id:'sameNumber',person_id:41,name:'Track 41'};
  d.segments.other={id:'other',video_id:'other',identity_uuid:'sameNumber',start:0,end:null,status:'verified'};
  const o=emptyObservation('other',0,'sameNumber','other');o.person_visible=[1,2,20,30];d.observations[o.id]=o;
  session.assignments.push({video_id:'other',identity_uuid:'sameNumber',person_uuid:'g'});
  return {project,session,d};
 }
 it('removes only the selected linked empty row and keeps existing global identity and same numeric ID in another camera',()=>{
  const {project,session,d}=rows();
  const before=structuredClone(d.observations),people=structuredClone(session.people);
  const plan=planStatisticsTrackDelete(project,session,'v','empty');
  expect(plan).toMatchObject({camera:'C130',local:41,global:10,boxes:0,frames:0,records:0});
  applyStatisticsTrackDelete(project,session,plan);
  expect(d.identities.empty).toBeUndefined();expect(d.observations).toEqual(before);expect(session.people).toEqual(people);
  expect(sessionStatistics(project,session).tracks.map(t=>t.identity)).not.toContain('empty');
  expect(sessionStatistics(project,session).tracks.find(t=>t.identity==='sameNumber')).toMatchObject({local:41,global:10,boxes:1});
  expect(sessionStatistics(project,session).tracks.find(t=>t.identity==='a')).toMatchObject({global:10,boxes:3});
 });
 it('shows exact box and frame impact before deleting a nonempty track, without touching a different track',()=>{
  const {project,session,d}=rows();
  const plan=planStatisticsTrackDelete(project,session,'v','b');
  expect(plan).toMatchObject({local:7,global:null,boxes:3,frames:3,records:3});
  applyStatisticsTrackDelete(project,session,plan);
  expect(sessionStatistics(project,session).boxes).toBe(4);
  expect(d.identities.a).toBeDefined();expect(d.identities.sameNumber).toBeDefined();
 });
 it('rejects stale project or session revisions, missing row and wrong camera',()=>{
  const {project,session,d}=rows(),plan=planStatisticsTrackDelete(project,session,'v','empty');
  const before=structuredClone(d);project.revision++;
  expect(()=>applyStatisticsTrackDelete(project,session,plan)).toThrow('changed');
  project.revision--;session.revision++;
  expect(()=>applyStatisticsTrackDelete(project,session,plan)).toThrow('changed');
  expect(()=>planStatisticsTrackDelete(project,session,'other','empty')).toThrow('no longer available');
  expect(()=>planStatisticsTrackDelete(project,session,'v','unknown')).toThrow('no longer available');
  expect(d).toEqual(before);
 });
 it('counts metadata-only frame records and hidden intervals separately',()=>{
  const {project,session,d}=rows();
  const row=emptyObservation('v',2,'empty','empty');row.evidence_note='Manual note';d.observations[row.id]=row;
  d.intervals.gap={id:'gap',video_id:'v',identity_uuid:'empty',start:4,end:5,reason:'occlusion',evidence_note:'hidden'};
  expect(planStatisticsTrackDelete(project,session,'v','empty')).toMatchObject({boxes:0,frames:0,records:1,intervals:1});
 });
});
