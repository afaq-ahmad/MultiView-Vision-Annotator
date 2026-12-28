import type {CameraSession,ResumePoint} from './multicam';
export function validResumePoint(session:CameraSession,value:unknown):ResumePoint|null{
 if(!value||typeof value!=='object')return null;
 const point=value as Partial<ResumePoint>;
 if(typeof point.camera_id!=='string'||typeof point.time_seconds!=='number'||!Number.isFinite(point.time_seconds)||point.time_seconds<0||!session.cameras.some(c=>c.name===point.camera_id))return null;
 return {camera_id:point.camera_id,time_seconds:point.time_seconds};
}
export function initialCheckpoint(session:CameraSession):ResumePoint|null{
 try{const cached=localStorage.getItem('pitchstudio:resume:'+session.id);if(cached){const value=validResumePoint(session,JSON.parse(cached));if(value)return value;}}catch{/* blocked storage: imported checkpoint remains usable */}
 return validResumePoint(session,session.checkpoint);
}
export function rememberCheckpoint(session:CameraSession,point:ResumePoint){
 if(!validResumePoint(session,point))return;
 try{localStorage.setItem('pitchstudio:resume:'+session.id,JSON.stringify(point));}catch{/* storage is optional; portable export is durable */}
}
