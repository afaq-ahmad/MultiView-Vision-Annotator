import {describe,it,expect} from 'vitest';
import {validResumePoint,initialCheckpoint} from './pitch-checkpoint';
import type {CameraSession} from './multicam';
const session={id:'checkpoint',cameras:[{id:'a',name:'C130',video_id:'v',offset_seconds:-.2}],checkpoint:{camera_id:'C130',time_seconds:.4}} as CameraSession;
describe('resume point',()=>{
 it('uses imported checkpoint when browser storage is unavailable',()=>expect(initialCheckpoint(session)).toEqual(session.checkpoint));
 it('rejects missing camera and invalid timestamps',()=>{
  expect(validResumePoint(session,{camera_id:'C131',time_seconds:1})).toBeNull();
  expect(validResumePoint(session,{camera_id:'C130',time_seconds:-1})).toBeNull();
  expect(validResumePoint(session,{camera_id:'C130',time_seconds:Infinity})).toBeNull();
 });
});
