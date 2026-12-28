import type {View} from './geometry';
export type CameraViewport={zoom:number;cx:number;cy:number};
const saved=new Map<string,CameraViewport>();
export const defaultViewport:CameraViewport={zoom:1,cx:.5,cy:.5};
export const cameraViewport=(video:string)=>saved.get(video)||defaultViewport;
export function saveCameraViewport(video:string,v:CameraViewport){saved.set(video,v);}
export function resetCameraViewport(video:string){saved.delete(video);}
export function fitScale(w:number,h:number,width:number,height:number,padding=48){return Math.min(Math.max(1,w-padding)/width,Math.max(1,h-padding)/height);}
export function viewFromViewport(v:CameraViewport,w:number,h:number,width:number,height:number,padding=48):View{
 const scale=fitScale(w,h,width,height,padding)*v.zoom;
 return {scale,x:w/2-v.cx*width*scale,y:h/2-v.cy*height*scale};
}
export function viewportFromView(view:View,w:number,h:number,width:number,height:number,padding=48):CameraViewport{
 return {zoom:view.scale/fitScale(w,h,width,height,padding),cx:(w/2-view.x)/(view.scale*width),cy:(h/2-view.y)/(view.scale*height)};
}
