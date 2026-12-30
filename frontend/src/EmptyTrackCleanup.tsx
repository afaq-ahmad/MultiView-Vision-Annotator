import {useState} from 'react';
import {Button} from './components/ui/button';
import {Modal} from './components/AppDialog';
import {useStore} from './store';
import {deleteEmptyTracks,planEmptyTracks,type EmptyTrackPlan} from './multicam-track-controls';

type Camera={videoId:string;name:string};
export function EmptyTrackCleanup({active,cameras=[active],onClose,onDeleted}:{active:Camera;cameras?:Camera[];onClose:()=>void;onDeleted?:(id:string,label:string)=>void}){
 const [all,setAll]=useState(false),[preview,setPreview]=useState<{plan:EmptyTrackPlan;projectId:string;revision:number}|null>(null),[error,setError]=useState('');
 function prepare(allCameras=all){
  const project=useStore.getState().project;
  if(!project)return;
  setError('');setPreview({plan:planEmptyTracks(project.state,allCameras?cameras.map(c=>c.videoId):[active.videoId]),projectId:project.id,revision:project.revision});
 }
 function confirm(){
  if(!preview?.plan.tracks.length)return;
  const s=useStore.getState();
  if(s.project?.id!==preview.projectId||s.project.revision!==preview.revision){setPreview(null);setError('Annotations changed. Preview cleanup again.');return;}
  const label=`Remove ${preview.plan.tracks.length} empty local tracks`;
  if(!s.commit(label,d=>{deleteEmptyTracks(d,preview.plan)})){setError(useStore.getState().notice||'Cleanup failed.');return;}
  const latest=useStore.getState();
  if(preview.plan.tracks.some(t=>t.identityId===latest.activeId&&(t.videoId===null||t.videoId===latest.videoId)))useStore.setState({activeId:''});
  latest.toast(label+'. Ctrl+Z restores the tracks.');
  const operation=latest.history.at(-1);if(operation)onDeleted?.(operation.id,label);
  onClose();
 }
 return <Modal title="Remove zero-frame local IDs" onClose={onClose}>
  <p>Find unused local tracks left after merging or reassigning IDs. Tracks with any frame annotations, explicit invisible intervals, attributes, unresolved identity segments or identity-decision links are protected. Global players are never deleted.</p>
  {cameras.length>1&&<label><input type="checkbox" checked={all} onChange={e=>{setAll(e.target.checked);setPreview(null);setError('')}}/> Clean all cameras in this session (otherwise {active.name} only)</label>}
  <Button variant="outline" onClick={()=>prepare()}>Preview empty IDs</Button>
  {preview&&<div className="grid gap-3">
   <strong>{preview.plan.tracks.length} empty local tracks found</strong>
   {!!preview.plan.tracks.length&&<><div className="pitch-checklist">{preview.plan.tracks.map(t=><div key={(t.videoId||'orphan')+':'+t.identityId}>{t.videoId?cameras.find(c=>c.videoId===t.videoId)?.name||active.name:'Unscoped project orphan'} · L{t.localId??'?'} · 0 frames</div>)}</div><p className="mc-helper">Unscoped orphan IDs have no camera membership or frame annotations anywhere in the project. Empty camera-to-global links are detached automatically; Undo restores them. No annotation boxes are removed.</p></>}
   {!preview.plan.tracks.length&&<p>There are no eligible empty tracks in this scope.</p>}
   <div className="mc-dialog-actions"><Button variant="outline" onClick={onClose}>Cancel</Button><Button variant="destructive" disabled={!preview.plan.tracks.length} onClick={confirm}>Remove {preview.plan.tracks.length} empty IDs</Button></div>
  </div>}
  {error&&<p role="alert" className="mc-error">{error}</p>}
 </Modal>
}
