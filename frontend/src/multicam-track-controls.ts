import {identityVideoScopes,type Domain} from './types';

/** Delete one camera's local track without touching a shared legacy identity elsewhere. */
export function deleteCameraTrack(domain:Domain,videoId:string,identityId:string){
 if(!domain.identities[identityId])throw new Error('This track no longer exists.');
 const scopes=identityVideoScopes(domain).get(identityId)!;
 if(scopes.size&&!scopes.has(videoId))throw new Error('This track is not in this camera.');
 let observations=0;
 for(const collection of ['observations','segments','intervals'] as const){
  for(const row of Object.values(domain[collection])){
   if(row.video_id!==videoId||row.identity_uuid!==identityId)continue;
   if(collection==='observations')observations++;
   delete domain[collection][row.id];
  }
 }
 if(!identityVideoScopes(domain).get(identityId)?.size){
  for(const link of Object.values(domain.links))if(link.source===identityId||link.target===identityId)delete domain.links[link.id];
  delete domain.identities[identityId];
 }
 return observations;
}

/** Parse explicit camera-local numeric IDs without expanding unbounded ranges. */
export function parseLocalIds(input:string):number[]{
 const normalized=input.trim().replace(/[–—]/g,'-').replace(/\s*-\s*/g,'-');
 if(!normalized)throw Error('Enter at least one local ID.');
 const ids=new Set<number>();
 for(const token of normalized.split(/[\s,;]+/).filter(Boolean)){
  const m=/^(\d+)(?:-(\d+))?$/.exec(token);
  if(!m)throw Error('Use positive local IDs, e.g. 5, 12, 30-35.');
  const a=Number(m[1]),b=m[2]?Number(m[2]):a;
  if(!Number.isSafeInteger(a)||!Number.isSafeInteger(b)||a<1||b<a||b-a>10000)throw Error('Use valid positive IDs and ranges of at most 10,001 IDs.');
  for(let n=a;n<=b;n++){ids.add(n);if(ids.size>10000)throw Error('Select at most 10,000 IDs in one action.');}
 }
 return [...ids].sort((a,b)=>a-b);
}
export type BulkDeletePlan={videoId:string;tracks:{identityId:string;localId:number;observations:number}[];observations:number};
export function planBulkDelete(domain:Domain,videoId:string,localIds:number[]):BulkDeletePlan{
 const scopes=identityVideoScopes(domain),requested=new Set(localIds);
 if(!requested.size)throw Error('Choose at least one local ID.');
 const matches=new Map<number,string>();
 for(const row of Object.values(domain.identities)){
  const n=row.person_id;
  if(n!=null&&requested.has(n)&&scopes.get(row.id)?.has(videoId)){
   if(matches.has(n))throw Error('Ambiguous local ID '+n+' in this camera.');
   matches.set(n,row.id);
  }
 }
 const missing=[...requested].filter(n=>!matches.has(n));
 if(missing.length)throw Error('Local IDs not found in this camera: '+missing.slice(0,20).join(', ')+(missing.length>20?'…':''));
 const counts=new Map<string,number>();
 for(const row of Object.values(domain.observations))if(row.video_id===videoId)counts.set(row.identity_uuid,(counts.get(row.identity_uuid)||0)+1);
 const tracks=[...matches].sort((a,b)=>a[0]-b[0]).map(([localId,identityId])=>({localId,identityId,observations:counts.get(identityId)||0}));
 return {videoId,tracks,observations:tracks.reduce((n,t)=>n+t.observations,0)};
}
/** One camera-scoped edit; all requested tracks must still match the preview. */
export function deleteCameraTracks(domain:Domain,plan:BulkDeletePlan):number{
 const fresh=planBulkDelete(domain,plan.videoId,plan.tracks.map(t=>t.localId));
 if(JSON.stringify(fresh)!==JSON.stringify(plan))throw Error('Tracks changed. Preview the deletion again.');
 const ids=new Set(plan.tracks.map(t=>t.identityId));
 for(const collection of ['observations','segments','intervals'] as const){
  for(const row of Object.values(domain[collection]))if(row.video_id===plan.videoId&&ids.has(row.identity_uuid))delete domain[collection][row.id];
 }
 const scopes=identityVideoScopes(domain);
 const removed=new Set([...ids].filter(id=>!scopes.get(id)?.size));
 for(const link of Object.values(domain.links))if(removed.has(link.source)||removed.has(link.target))delete domain.links[link.id];
 for(const id of removed)delete domain.identities[id];
 return plan.observations;
}
