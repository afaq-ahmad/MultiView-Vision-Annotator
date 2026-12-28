import {useEffect,useState} from 'react';
import {useShallow} from 'zustand/react/shallow';
import {useStore} from './store';
import {currentObservation} from './types';
import {moveLocalRange} from './pitch-range';
import {Button} from './components/ui/button';
import {Input} from './components/ui/input';
import {NativeSelect} from './components/ui/native-select';

export function PitchTrackTools({videoId,frame,frameCount,activeId,onDone}:{videoId:string;frame:number;frameCount:number;activeId:string;onDone:(id:string)=>void}){
 const {project,notice}=useStore(useShallow(s=>({project:s.project,notice:s.notice})));
 const selected=project?.state.identities[activeId];
 const observation=currentObservation(project,videoId,frame,activeId);
 const [start,setStart]=useState(String(frame)),[end,setEnd]=useState(String(frameCount-1)),[number,setNumber]=useState(''),[fraction,setFraction]=useState(''),[error,setError]=useState('');
 useEffect(()=>{setStart(String(frame));setEnd(String(frameCount-1));setError('');},[videoId,activeId,frameCount]);
 useEffect(()=>{setFraction(observation?.occlusion_fraction===undefined?'':String(observation.occlusion_fraction));},[observation?.id,observation?.occlusion_fraction]);
 if(!selected)return null;
 return <section className="pitch-track-tools">
  <details><summary>Reassign local ID · frame range</summary><div className="pitch-fields">
   <p>Move existing boxes from L{selected.person_id} without altering their geometry. They take the target track’s global parent (or remain unlinked if new).</p>
   <div className="pitch-range-fields"><label>From<Input type="number" min={0} max={frameCount-1} value={start} onChange={e=>setStart(e.target.value)}/></label><label>To<Input type="number" min={0} max={frameCount-1} value={end} onChange={e=>setEnd(e.target.value)}/></label></div>
   <label>Target local ID<Input type="number" min={1} step={1} value={number} onChange={e=>setNumber(e.target.value)} placeholder="e.g. 10"/></label>
   <Button size="sm" disabled={!number||start===''||end===''} onClick={()=>{setError('');let result:ReturnType<typeof moveLocalRange>|undefined;const s=useStore.getState();if(s.videoId!==videoId||s.activeId!==activeId){setError('Select this camera and track first.');return;}const ok=s.commit('Reassign local ID in frame range',d=>{result=moveLocalRange(d,videoId,activeId,Number(start),Number(end),Number(number),frameCount)});if(ok&&result){s.selectPerson(result.target);s.toast(`${result.moved} boxes moved; original geometry retained.`);onDone(result.target);}else{setError(useStore.getState().notice||'Range could not be reassigned.');}}}>Move boxes to ID</Button>
   {error&&<p role="alert" className="text-red-400">{error}</p>}
  </div></details>
  {observation&&<details open><summary>Occlusion · frame {frame}</summary><div className="pitch-fields">
   <label>Position<NativeSelect value={observation.occlusion_position||'unknown'} onChange={e=>{const value=e.target.value;useStore.getState().commit('Set occlusion position',d=>{const o=d.observations[observation.id];if(value==='unknown'){delete o.occlusion_position;o.occluded=null;}else{o.occlusion_position=value as 'clear'|'front'|'back'|'occluded';o.occluded=value==='back'||value==='occluded';}o.review_state='draft';})}}>
   <option value="unknown">Unknown</option><option value="clear">Clear / isolated</option><option value="front">In front of another player</option><option value="back">Behind another player</option><option value="occluded">Occluded, depth unclear</option></NativeSelect></label>
   <label>Occluded fraction (optional)<Input type="number" min={0} max={1} step=".05" placeholder="0–1" value={fraction} onChange={e=>setFraction(e.target.value)}/></label>
   <Button size="sm" variant="outline" disabled={fraction!==''&&(!Number.isFinite(Number(fraction))||Number(fraction)<0||Number(fraction)>1)} onClick={()=>useStore.getState().commit('Set occluded fraction',d=>{const o=d.observations[observation.id];if(fraction==='')delete o.occlusion_fraction;else o.occlusion_fraction=Number(fraction);o.review_state='draft';})}>Save fraction</Button>
   {observation.evidence_note&&<p className="text-muted-foreground">{observation.evidence_note}</p>}
  </div></details>}
  {notice&&<p className="pitch-notice" role="status">{notice}</p>}
 </section>
}
