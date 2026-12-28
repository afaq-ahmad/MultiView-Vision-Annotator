import {describe,it,expect} from 'vitest';
import {moveLocalRange} from './pitch-range';
import {cameraViewport,saveCameraViewport,resetCameraViewport,viewFromViewport,viewportFromView} from './pitch-viewport';
import {emptyObservation,validateDomain,type Domain,type Video} from './types';
function fixture(){
 const d:Domain={identities:{p:{id:'p',person_id:7,name:'Track 7'},q:{id:'q',person_id:10,name:'Track 10'}},segments:{s:{id:'s',identity_uuid:'p',video_id:'v',start:0,end:8,status:'verified'},t:{id:'t',identity_uuid:'q',video_id:'v',start:9,end:9,status:'verified'}},observations:{},intervals:{},links:{},reviews:{},object_types:{},proposal_reviews:{}};
 for(const f of [0,3,7]){const o=emptyObservation('v',f,'p','s');o.person_visible=[10+f,20,100,200];o.occlusion_fraction=.4;d.observations[o.id]=o;}
 const o=emptyObservation('v',9,'q','t');o.person_visible=[300,20,400,200];d.observations[o.id]=o;
 return d;
}
describe('portable pitch editing',()=>{
 it('moves only the selected range to an existing ID and preserves geometry and occlusion',()=>{
  const d=fixture();const result=moveLocalRange(d,'v','p',3,7,10,10);
  expect(result).toEqual({target:'q',moved:2,created:false});
  expect(Object.values(d.observations).filter(o=>o.identity_uuid==='q').map(o=>o.frame_index).sort()).toEqual([3,7,9]);
  expect(Object.values(d.observations).find(o=>o.frame_index===3)).toMatchObject({person_visible:[13,20,100,200],occlusion_fraction:.4});
  validateDomain(d,{v:{id:'v',width:640,height:360,frame_count:10} as Video});
 });
 it('rejects a collision without changing the domain',()=>{
  const d=fixture();const row=Object.values(d.observations).find(o=>o.identity_uuid==='q')!;row.frame_index=3;
  const before=structuredClone(d);expect(()=>moveLocalRange(d,'v','p',3,7,10,10)).toThrow('already has a box');expect(d).toEqual(before);
 });
 it('creates a new local track without synthesizing observations',()=>{
  const d=fixture();const count=Object.keys(d.observations).length;const result=moveLocalRange(d,'v','p',3,7,16,10);
  expect(d.identities[result.target].person_id).toBe(16);expect(Object.keys(d.observations)).toHaveLength(count);
 });
 it('keeps normalized source center and zoom across pane resize and independent cameras',()=>{
  const v={zoom:3,cx:.2,cy:.7};saveCameraViewport('a',v);
  const view=viewFromViewport(cameraViewport('a'),800,600,3840,2160);
  const roundtrip=viewportFromView(view,800,600,3840,2160);
  expect(roundtrip.cx).toBeCloseTo(v.cx);expect(roundtrip.cy).toBeCloseTo(v.cy);expect(roundtrip.zoom).toBeCloseTo(v.zoom);
  const resized=viewFromViewport(cameraViewport('a'),400,300,3840,2160);
  expect(viewportFromView(resized,400,300,3840,2160).cx).toBeCloseTo(v.cx);
  expect(cameraViewport('b').zoom).toBe(1);resetCameraViewport('a');expect(cameraViewport('a').zoom).toBe(1);
 });
});
