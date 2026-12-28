"""Sports annotation import/export using FrameInsight's validated local database."""
from collections import defaultdict, Counter
import json
import hashlib
import math
import uuid

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from . import db
from .multicam import get_session, insert_session, list_sessions, _replace_session, validate_session_snapshot, identity_conflicts
from .pitch_format import Dataset, load_dataset, MAX_BYTES
from .schema import MODELS, Operation, validate_state, identity_video_scopes
from .geometry import box_items
from .native_annotations import replacement_changes

router=APIRouter()
def uid():return str(uuid.uuid4())
def ledger(c,vid):
    return [json.loads(r['data']) for r in c.execute('SELECT data FROM frames WHERE video_id=? ORDER BY frame_index',(vid,))]

def elapsed(rows,frame):
    if not rows or frame>=len(rows) or rows[0]['seconds'] is None or rows[frame]['seconds'] is None:
        raise ValueError('Decoded source timestamps are missing')
    return rows[frame]['seconds']-rows[0]['seconds']

def replacement_impact(c, project, mapping, doc=None, sid=None, retain_sync=True, restore_progress=False):
    """Bind a destructive preview to the exact file, mapping and both revisions."""
    if not isinstance(mapping, dict) or not mapping or len(set(mapping.values())) != len(mapping):
        raise ValueError('Choose distinct target recordings')
    vids = set(mapping.values())
    if not vids <= set(project['videos']):
        raise ValueError('Target recordings must belong to this project')
    session = get_session(sid, c) if sid else None
    if session and (session['project_id'] != project['id'] or vids != {cam['video_id'] for cam in session['cameras']}):
        raise ValueError('Replace the complete existing session, using its exact recordings')
    for other in list_sessions(project['id'], c):
        if other['id'] != sid and vids & {cam['video_id'] for cam in other['cameras']}:
            raise ValueError(f"Recording is shared with session {other['name']}; replacement would also change that session. Back up and unlink it first.")
    if doc:
        if set(mapping) != {cam.camera_id for cam in doc.cameras}:
            raise ValueError('Map every input camera')
        for cam in doc.cameras:
            v = project['videos'][mapping[cam.camera_id]]
            if v['status']!='ready' or (v['width'],v['height'],v['frame_count'])!=(cam.width,cam.height,cam.frame_count) or abs(v['nominal_fps']-cam.fps)>0.02:
                raise ValueError(f'{cam.camera_id}: dimensions, frame count, FPS or readiness mismatch')
            if cam.source_sha256 and (v.get('source_hash') or '').lower()!=cam.source_sha256.lower():
                raise ValueError(f'{cam.camera_id}: source SHA-256 mismatch')
    scopes = identity_video_scopes(project['state'])
    counts = Counter()
    for row in project['state']['observations'].values():
        counts[row['video_id']] += len(list(box_items(row)))
    incoming = {mapping[cam.camera_id]:cam for cam in doc.cameras} if doc else {}
    rows = [{'video_id':vid, 'video_name':project['videos'][vid]['name'],
             'existing_tracks':sum(vid in scope for scope in scopes.values()), 'existing_boxes':counts[vid],
             'imported_boxes':len(incoming[vid].annotations) if vid in incoming else 0,
             'imported_tracks':(len({r.local_id for r in incoming[vid].annotations if r.local_id is not None})+sum(r.local_id is None for r in incoming[vid].annotations)) if vid in incoming else 0}
            for vid in sorted(vids)]
    impact = {'project_revision':project['revision'],'session_revision':session['revision'] if session else None,'cameras':rows,
              'mapping':mapping,'session_id':sid,'retain_sync':retain_sync,'restore_progress':restore_progress,
              'document_hash':hashlib.sha256(doc.model_dump_json().encode()).hexdigest() if doc else None}
    impact['replacement_token']=hashlib.sha256(json.dumps(impact,sort_keys=True).encode()).hexdigest()
    return impact


def remove_mapped(project, mapping):
    changes=[]
    for vid in mapping.values():
        removals=replacement_changes(project,vid)
        for change in removals:
            project['state'][change['collection']].pop(change['id'],None)
        changes.extend(removals)
    return changes


def persist_changes(c,pid,revision,changes,label):
    from .benchmarks.storage import check_references
    for offset in range(0,max(len(changes),1),49000):
        batch=changes[offset:offset+49000]
        op=Operation(id=uid(),base_revision=revision,label=label,changes=batch)
        check_references(c,pid,op.changes)
        for change in batch:
            if change['after'] is None:
                c.execute('DELETE FROM entities WHERE project_id=? AND collection=? AND id=?',(pid,change['collection'],change['id']))
            else:
                c.execute('INSERT INTO entities VALUES(?,?,?,?)',(pid,change['collection'],change['id'],json.dumps(change['after'],allow_nan=False)))
        revision+=1
        c.execute('INSERT INTO operations VALUES(?,?,?,?,?)',(op.id,pid,revision,op.model_dump_json(),db.now()))
    return revision


def make_import(pid, doc:Dataset, mapping, revision, restore_progress=False, *, replace=False, session_id=None, retain_sync=True, replacement_token=''):

    if not isinstance(mapping,dict) or set(mapping)!={cam.camera_id for cam in doc.cameras} or not all(isinstance(v,str) for v in mapping.values()) or len(set(mapping.values()))!=len(mapping):
        raise ValueError('Choose a distinct target video for every source camera')
    with db.transaction() as c:
        project=db.get_state(c,pid)
        if project['revision']!=revision:raise db.Conflict(project['revision'])
        state=project['state']; scopes=identity_video_scopes(state)
        previous=None;removed=[]
        if replace:
            impact=replacement_impact(c,project,mapping,doc,session_id,retain_sync,restore_progress)
            if replacement_token!=impact['replacement_token']: raise ValueError('Replacement preview changed. Preview and confirm again.')
            previous=get_session(session_id,c) if session_id else None
            removed=remove_mapped(project,mapping)
        elif session_id:
            raise ValueError('Existing session requires confirmed replacement')
        elif any(set(mapping.values())&v for v in scopes.values()) or any(r['video_id'] in mapping.values() for key in ('reviews','proposal_reviews') for r in state[key].values()):
            raise ValueError('Portable import requires unannotated target videos. Use a fresh project/video copy; existing work is never replaced.')
        if any(not vids for vids in scopes.values()):raise ValueError('Resolve existing unattached tracks before importing')
        people=[{'id':uid(),'person_id':p.global_id,'name':p.name or f'Player {p.global_id}','color':'#22d3ee','color_group':p.color_group} for p in doc.people]
        person_ids={p['person_id']:p['id'] for p in people}
        cameras=[]; assignments=[]; added=[]; warnings=Counter()
        def add(collection,row):
            value=MODELS[collection].model_validate(row).model_dump(mode='json',exclude_unset=collection=='identities')
            state[collection][value['id']]=value
            added.append({'collection':collection,'id':value['id'],'before':None,'after':value})
            return value['id']
        for cam in doc.cameras:
            vid=mapping[cam.camera_id];v=project['videos'].get(vid)
            if not v or v['status']!='ready': raise ValueError(f'{cam.camera_id}: choose an indexed video in this project')
            if (v['width'],v['height'],v['frame_count'])!=(cam.width,cam.height,cam.frame_count) or abs(v['nominal_fps']-cam.fps)>0.02:
                raise ValueError(f'{cam.camera_id}: dimensions, source frame count or FPS mismatch')
            if cam.source_sha256 and (v.get('source_hash') or '').lower()!=cam.source_sha256.lower():
                raise ValueError(f'{cam.camera_id}: source SHA-256 mismatch; select the original recording')
            timestamps=ledger(c,vid)
            if len(timestamps)!=cam.frame_count:raise ValueError('Incomplete decoded frame ledger')
            offset=cam.offset_seconds if cam.offset_seconds is not None else -elapsed(timestamps,cam.skip_frames)
            old=next((item for item in previous['cameras'] if item['video_id']==vid),None) if previous else None
            cameras.append({**(old or {'id':uid(),'name':cam.camera_id,'video_id':vid}), 'offset_seconds':old['offset_seconds'] if old and retain_sync else offset})
            # Never infer a missing local identity from a global ID or proximity.
            # Every missing local ID gets its own provisional track.
            groups=defaultdict(list)
            next_id=max((row.local_id or 0 for row in cam.annotations),default=0)+1
            for row in cam.annotations:
                local=row.local_id
                if local is None:local=next_id;next_id+=1
                groups[local].append(row)
            # A shared identity must not link two boxes in the same camera/frame.
            reviewed=set(cam.reviewed_frames) if restore_progress else set()
            claims=Counter((r.frame,r.global_id) for r in cam.annotations if r.global_id is not None)
            for local,rows in groups.items():
                sorted_rows=sorted(rows,key=lambda x:x.frame); ident=uid(); seg=uid()
                provisional=all(r.local_id is None for r in rows)
                add('identities',{'id':ident,'person_id':local,'name':f'{"Provisional" if provisional else "Track"} {local}','class_name':'Player','color':'#22d3ee','box_styles':{'class:Player':{'class_name':'Player','color':'#22d3ee'}}})
                add('segments',{'id':seg,'video_id':vid,'identity_uuid':ident,'start':sorted_rows[0].frame,'end':sorted_rows[-1].frame,'status':'verified'})
                gids={r.global_id for r in rows if r.global_id is not None}
                conflict=len(gids)>1 or (not (restore_progress and doc.checkpoint) and any(claims[r.frame,r.global_id]>1 for r in rows if r.global_id is not None))
                # A local track with missing global rows but one consistent suggestion can be linked.
                if len(gids)==1 and not conflict:
                    assignments.append({'video_id':vid,'identity_uuid':ident,'person_uuid':person_ids[next(iter(gids))]})
                elif conflict:warnings['ambiguous_global_tracks_left_unassigned']+=1
                if provisional:warnings['provisional_local_tracks']+=1
                for row in sorted_rows:
                    note=row.note
                    if row.global_id is not None and conflict:note=(note+'; ' if note else '')+f'Suggested global ID {row.global_id} (unlinked conflict)'
                    obj={'id':uid(),'video_id':vid,'frame_index':row.frame,'identity_uuid':ident,'segment_id':seg,
                         'boxes':{'class:Player':row.bbox},'occluded':None if row.occlusion=='unknown' else row.occlusion in ('back','occluded'),'truncated':row.truncated,
                         'review_state':'draft','evidence_note':note[:500],'provenance':{'class:Player':{'origin':'model','proposal_id':row.source_id,'human_corrected':False}}}
                    if row.occlusion!='unknown':obj['occlusion_position']=row.occlusion
                    if row.occlusion_fraction is not None:obj['occlusion_fraction']=row.occlusion_fraction
                    add('observations',obj)
            # Restore only explicit whole-frame completion, never infer it from boxes.
            # The user must affirm that this is their own export; geometry remains draft.
            for frame in sorted(reviewed):
                add('reviews',{'id':f'{vid}:{frame}','video_id':vid,'frame_index':frame,'complete':True,'checked_all_people':True,'note':'Restored from checked annotation checkpoint'})
        validate_state(state,project['videos'],visible_only=True)
        classes=list(dict.fromkeys(project['classes']+['Player']))
        if len(classes)>100:raise ValueError('Project class limit exceeded')
        palette={**project['class_colors'],'Player':project['class_colors'].get('Player','#22d3ee')}
        revision=persist_changes(c,pid,revision,removed+added,'Replace portable annotations' if replace else 'Import portable annotations')
        c.execute('UPDATE projects SET revision=?,classes=?,class_colors=? WHERE id=?',(revision,json.dumps(classes),json.dumps(palette),pid))
        checkpoint=doc.checkpoint.model_dump() if doc.checkpoint else None
        if previous and checkpoint:
            checkpoint['camera_id']=next(c['name'] for c in cameras if c['video_id']==mapping[checkpoint['camera_id']])
        body={'name':previous['name'] if previous else doc.name,'cameras':cameras,'people':people,'assignments':assignments,'checkpoint':checkpoint}
        # Legacy checkpoint conflicts can be restored for explicit correction only.
        strict=previous.get('strict_ids',False) if previous else not (restore_progress and doc.checkpoint and identity_conflicts(state,{**body,'strict_ids':True}))
        body['strict_ids']=strict
        if previous:
            value=validate_session_snapshot({**previous,**body},project)
            c.execute('DELETE FROM camera_session_detached_assignments WHERE session_id=?',(previous['id'],))
            session=_replace_session(c,previous,value,'replace portable annotations')
        else:
            session=insert_session(c,pid,body)
        return {'session':session,'warnings':dict(warnings),'boxes':sum(len(cam.annotations) for cam in doc.cameras)}

def read_file(file):
    return load_dataset(file.file.read(MAX_BYTES+1))

@router.post('/api/projects/{pid}/pitch-import/preview')
def preview(pid:str, file:UploadFile=File(...),video_mapping:str=Form(''),session_id:str=Form(''),retain_sync:bool=Form(True),restore_progress:bool=Form(False)):
    db.snapshot(pid)
    doc=read_file(file)
    result={'name':doc.name,'cameras':[{'camera_id':cam.camera_id,'video_name':cam.video_name,'width':cam.width,'height':cam.height,'frame_count':cam.frame_count,'fps':cam.fps,'skip_frames':cam.skip_frames,'offset_seconds':cam.offset_seconds,'source_sha256':cam.source_sha256,'reviewed_frames':len(cam.reviewed_frames),'boxes':len(cam.annotations)} for cam in doc.cameras],
            'checkpoint':doc.checkpoint.model_dump() if doc.checkpoint else None,'people':len(doc.people),'boxes':sum(len(cam.annotations) for cam in doc.cameras),'missing_local_ids':sum(r.local_id is None for cam in doc.cameras for r in cam.annotations)}
    if video_mapping:
        with db.connect() as c:
            result['impact']=replacement_impact(c,db.get_state(c,pid),json.loads(video_mapping),doc,session_id or None,retain_sync,restore_progress)
    return result

@router.post('/api/projects/{pid}/pitch-import')
def import_portable(pid:str,file:UploadFile=File(...),video_mapping:str=Form(...),project_revision:int=Form(...),restore_progress:bool=Form(False),replace:bool=Form(False),session_id:str=Form(''),retain_sync:bool=Form(True),replacement_token:str=Form('')):
    return make_import(pid,read_file(file),json.loads(video_mapping),project_revision,restore_progress,replace=replace,session_id=session_id or None,retain_sync=retain_sync,replacement_token=replacement_token)


@router.post('/api/camera-sessions/{sid}/pitch-clear')
def clear_portable(sid:str, replacement_token:str=Form('')):
    with db.transaction() as c:
        previous=get_session(sid,c)
        pid=previous['project_id'];project=db.get_state(c,pid)
        mapping={cam['name']:cam['video_id'] for cam in previous['cameras']}
        impact=replacement_impact(c,project,mapping,sid=sid)
        if not replacement_token:return impact
        if replacement_token!=impact['replacement_token']:raise ValueError('Clear preview changed. Preview and confirm again.')
        removed=remove_mapped(project,mapping)
        validate_state(project['state'],project['videos'],visible_only=True)
        revision=persist_changes(c,pid,project['revision'],removed,'Clear session annotations')
        c.execute('UPDATE projects SET revision=? WHERE id=?',(revision,pid))
        c.execute('DELETE FROM camera_session_detached_assignments WHERE session_id=?',(sid,))
        value=validate_session_snapshot({**previous,'people':[],'assignments':[]},project)
        return {'session':_replace_session(c,previous,value,'clear annotations')}

@router.get('/api/camera-sessions/{sid}/pitch-export')
def export_portable(sid:str,resume_camera:str|None=None,resume_time:float|None=None):
    with db.connect() as c:
        c.execute('BEGIN')
        session=get_session(sid,c);project=db.get_state(c,session['project_id']);state=project['state']
        people={p['id']:p for p in session['people']}
        links={(a['video_id'],a['identity_uuid']):people[a['person_uuid']]['person_id'] for a in session['assignments']}
        cameras=[]
        for cam in session['cameras']:
            vid=cam['video_id'];v=project['videos'][vid];frames=ledger(c,vid)
            # The source frame covering session time zero (clamp if the camera has not started).
            skip=max((i for i in range(len(frames)) if elapsed(frames,i)+cam['offset_seconds']<=1e-8),default=0)
            annotations=[]
            for o in state['observations'].values():
                if o['video_id']!=vid:continue
                items=list(box_items(o))
                if not items:continue
                if len(items)!=1:raise ValueError('Portable format supports exactly one full-player box per observation; remove extra geometry classes first')
                key,box=items[0];ident=state['identities'][o['identity_uuid']]
                annotations.append({'frame':o['frame_index'],'local_id':ident.get('person_id'),'global_id':links.get((vid,ident['id'])),'bbox':box,
                    'occlusion':o.get('occlusion_position') or ('occluded' if o.get('occluded') else 'unknown' if o.get('occluded') is None else 'clear'),
                    'occlusion_fraction':o.get('occlusion_fraction'),'truncated':o.get('truncated'),'source_id':o.get('provenance',{}).get(key,{}).get('proposal_id'),'note':o.get('evidence_note','')[:500]})
            cameras.append({'camera_id':cam['name'],'video_name':v['name'],'width':v['width'],'height':v['height'],'fps':v['nominal_fps'],'frame_count':v['frame_count'],'skip_frames':skip,'offset_seconds':cam['offset_seconds'],'source_sha256':v.get('source_hash'),'reviewed_frames':sorted({r['frame_index'] for r in state['reviews'].values() if r['video_id']==vid and r.get('complete') and r.get('checked_all_people')}),'annotations':sorted(annotations,key=lambda o:(o['frame'],o['local_id'] or 0))})
        point=session.get('checkpoint')
        if resume_camera is not None or resume_time is not None:
            if resume_camera not in {c['camera_id'] for c in cameras} or resume_time is None or not math.isfinite(resume_time) or resume_time<0:
                raise ValueError('Invalid annotation resume position')
            point={'camera_id':resume_camera,'time_seconds':resume_time}
        if point is None or point['camera_id'] not in {c['camera_id'] for c in cameras}:
            point={'camera_id':cameras[0]['camera_id'],'time_seconds':0} if cameras else None
        payload=Dataset.model_validate({'name':session['name'],'checkpoint':point,'people':[{'global_id':p['person_id'],'color_group':p.get('color_group'),'name':p['name']} for p in people.values()],'cameras':cameras})
        return JSONResponse(payload.model_dump(mode='json'),headers={'Content-Disposition':'attachment; filename="pitchstudio-annotations.json"','Cache-Control':'no-store'})
