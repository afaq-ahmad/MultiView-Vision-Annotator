import {useState} from 'react';
import {Button} from './components/ui/button';
import {Input} from './components/ui/input';
import {Modal} from './components/AppDialog';
import {useStore} from './store';
import {parseLocalIds,planBulkDelete,deleteCameraTracks,type BulkDeletePlan} from './multicam-track-controls';

export function PitchBulkDelete({videoId,cameraName,onClose,onDeleted}:{videoId:string;cameraName:string;onClose:()=>void;onDeleted:(id:string,label:string)=>void}){
 const [input,setInput]=useState(''),[error,setError]=useState(''),[preview,setPreview]=useState<{plan:BulkDeletePlan;revision:number}|null>(null);
 function prepare(){
  setError('');setPreview(null);
  try{const project=useStore.getState().project;if(!project)throw Error('Project not loaded.');setPreview({plan:planBulkDelete(project.state,videoId,parseLocalIds(input)),revision:project.revision});}
  catch(e){setError(String(e));}
 }
 function confirm(){
  if(!preview)return;
  const s=useStore.getState();
  if(s.project?.revision!==preview.revision){setError('Annotations changed since preview. Review the deletion again.');setPreview(null);return;}
  const label=`Delete ${preview.plan.tracks.length} local tracks from ${cameraName}`;
  if(!s.commit(label,d=>{deleteCameraTracks(d,preview.plan);})){setError(useStore.getState().notice||'Nothing was deleted.');return;}
  const latest=useStore.getState();
  if(latest.videoId===videoId&&preview.plan.tracks.some(t=>t.identityId===latest.activeId))useStore.setState({activeId:''});
  onDeleted(latest.history.at(-1)!.id,label);onClose();
 }
 return <Modal title={`Bulk delete local IDs · ${cameraName}`} onClose={onClose}>
  <p className="mc-helper">Remove unwanted tracks from this camera across every source frame. Other cameras and the global player records remain intact. IDs are camera-local.</p>
  <label className="grid gap-2">Local IDs or ranges<Input autoFocus aria-label="Local IDs to delete" placeholder="5, 12, 30-35" value={input} onChange={e=>{setInput(e.target.value);setPreview(null);setError('')}}/></label>
  <Button variant="outline" onClick={prepare} disabled={!input.trim()}>Preview deletion</Button>
  {preview&&<div className="grid gap-3 rounded-lg border border-destructive/50 p-3">
   <strong>Remove {preview.plan.tracks.length} tracks and {preview.plan.observations.toLocaleString()} frame annotations from {cameraName}?</strong>
   <div className="pitch-checklist">{preview.plan.tracks.map(t=><div key={t.identityId}>Local ID {t.localId} · {t.observations} annotations</div>)}</div>
   <p className="text-sm text-muted-foreground">This also removes matching camera-to-global links. The action is one undoable edit. After export, deleted boxes are not included in the JSON.</p>
   <div className="mc-dialog-actions"><Button variant="outline" onClick={onClose}>Cancel</Button><Button variant="destructive" onClick={confirm}>Confirm delete {preview.plan.tracks.length} tracks</Button></div>
  </div>}
  {error&&<p className="mc-error" role="alert">{error}</p>}
 </Modal>
}
