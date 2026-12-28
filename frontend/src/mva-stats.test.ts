import {describe,it,expect} from 'vitest';
import {identityConflicts,localAppearanceRuns,sessionStatistics,statisticsCsv} from './mva-stats';
import {planMerge,applyMerge} from './mva-merge';
import {emptyObservation,validateDomain,type Domain,type Project,type Video} from './types';
import type {CameraSession} from './multicam';
function fixture(){
 const d:Domain={identities:{a:{id:'a',person_id:5,name:'5'},b:{id:'b',person_id:7,name:'7'}},segments:{a:{id:'a',video_id:'v',identity_uuid:'a',start:0,end:5,status:'verified'},b:{id:'b',video_id:'v',identity_uuid:'b',start:2,end:9,status:'verified'}},observations:{},intervals:{},links:{},reviews:{},object_types:{},proposal_reviews:{}};
 for(const [id,frames] of [['a',[0,2,5]],['b',[2,8,9]]] as const)for(const f of frames){const o=emptyObservation('v',f,id,id);o.person_visible=[10,10,40,80];o.occlusion_fraction=.2;d.observations[o.id]=o}
 const project={id:"p",name:"project",revision:0,state:d,videos:{v:{id:'v',name:'cam.mp4',width:100,height:100,frame_count:10} as Video}} as Project;
 const session={cameras:[{id:'c',name:'C130',video_id:'v',offset_seconds:-.2}],people:[{id:'g',person_id:10,color:'#fff',name:'G10'}],assignments:[{video_id:'v',identity_uuid:'a',person_uuid:'g'}]} as CameraSession;
 return {d,project,session}
}
describe('MVA coverage and fragment correction',()=>{
 it('includes unassigned tracks and distinct original frame coverage',()=>{const {d,project,session}=fixture();const stats=sessionStatistics(project,session);expect(stats.boxes).toBe(6);expect(stats.unassignedBoxes).toBe(3);expect(stats.tracks[0]).toMatchObject({local:5,annotated:3,missing:3,spanCoverage:.5});expect(localAppearanceRuns(d,'v','b')).toEqual([{start:2,end:2},{start:8,end:9}]);expect(statisticsCsv(stats)).toContain('"C130","7",""')});
 it('finds global collision only within a camera frame',()=>{const {d,session}=fixture();session.assignments.push({video_id:'v',identity_uuid:'b',person_uuid:'g'});expect(identityConflicts(d,session)).toMatchObject([{frame:2,kind:'global',id:10}])});
 it('requires explicit choice and preserves chosen box, occlusion and gaps',()=>{const {d,project}=fixture();const plan=planMerge(d,'v',[7],5,0,9,10);expect(plan.conflicts).toHaveLength(1);expect(()=>applyMerge(d,plan,{})).toThrow('Choose a box');const chosen=plan.conflicts[0].rows.find(r=>r.local===7)!;expect(applyMerge(d,plan,{2:chosen.id})).toBe('a');expect(Object.keys(d.identities)).toEqual(['a']);expect(d.observations[chosen.id]).toMatchObject({identity_uuid:'a',occlusion_fraction:.2});expect(localAppearanceRuns(d,'v','a')).toEqual([{start:0,end:0},{start:2,end:2},{start:5,end:5},{start:8,end:9}]);validateDomain(d,project.videos)});
});
