import copy
import json
import uuid

import pytest
from fastapi.testclient import TestClient

from backend.app import db
from backend.app.main import app
from backend.app.pitch_format import Dataset, load_dataset
from backend.app.pitch_api import make_import, export_portable
from scripts.convert_sportsflite import convert


def specimen():
    cameras=[]
    for i in range(6):
        rows=[]
        if i<2:
            rows=[dict(frame=4,local_id=1,global_id=10,bbox=[5,10,55,98],occlusion='front',occlusion_fraction=.2),
                  dict(frame=6,local_id=1,global_id=10,bbox=[6,10,56,98])]
        if i==0:
            rows.extend([dict(frame=4,local_id=2,global_id=11,bbox=[12,10,62,98],occlusion='back',occlusion_fraction=.7),
                         dict(frame=8,local_id=None,global_id=None,bbox=[8,10,58,98])])
        cameras.append(dict(camera_id=f'C{i}',video_name=f'cam{i}.mp4',width=640,height=360,fps=20,frame_count=10,skip_frames=4 if i==0 else 0,annotations=rows))
    return dict(name='Synthetic six camera event',people=[dict(global_id=10,color_group='Blue'),dict(global_id=11,color_group='Red')],cameras=cameras)


def setup_db(tmp_path,monkeypatch,doc):
    monkeypatch.setattr(db,'DB',tmp_path/'pitch.sqlite')
    db.init()
    pid=str(uuid.uuid4()); mapping={}
    with db.transaction() as c:
        c.execute('INSERT INTO projects(id,name,created_at) VALUES(?,?,?)',(pid,'Test',db.now()))
        for cam in doc.cameras:
            vid=str(uuid.uuid4());mapping[cam.camera_id]=vid
            v=dict(id=vid,project_id=pid,name=cam.video_name,status='ready',width=cam.width,height=cam.height,frame_count=cam.frame_count,nominal_fps=cam.fps)
            c.execute('INSERT INTO videos VALUES(?,?,?)',(vid,pid,json.dumps(v)))
            for i in range(cam.frame_count):
                c.execute('INSERT INTO frames VALUES(?,?,?)',(vid,i,json.dumps({'frame_index':i,'seconds':i/cam.fps})))
    return pid,mapping


def test_six_camera_roundtrip_and_non_overwrite(tmp_path,monkeypatch):
    doc=Dataset.model_validate(specimen()); pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    out=make_import(pid,doc,mapping,0)
    assert out['boxes']==6 and out['warnings']['provisional_local_tracks']==1
    session=out['session']; assert len(session['cameras'])==6 and len(session['assignments'])==3
    assert session['cameras'][0]['offset_seconds']==pytest.approx(-.2)
    exported=load_dataset(export_portable(session['id']).body)
    assert exported.review_status=='draft' and len(exported.cameras)==6
    assert exported.cameras[0].skip_frames==4
    assert exported.cameras[0].annotations[0].occlusion_fraction==.2
    assert exported.people[0].color_group=='Blue'
    assert exported.cameras[2].annotations==[]
    before=db.snapshot(pid)
    with pytest.raises(ValueError,match='unannotated'):make_import(pid,doc,mapping,before['revision'])
    assert db.snapshot(pid)==before


def test_conflicting_global_claims_are_not_guessed(tmp_path,monkeypatch):
    raw=specimen();raw['cameras'][0]['annotations'][2]['global_id']=10
    doc=Dataset.model_validate(raw);pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    out=make_import(pid,doc,mapping,0)
    assert out['warnings']['ambiguous_global_tracks_left_unassigned']==2
    assert len(out['session']['assignments'])==1


@pytest.mark.parametrize('mutation', ['duplicate','bounds','unknown_global','invalid_skip'])
def test_invalid_manifest(mutation):
    raw=specimen()
    if mutation=='duplicate':raw['cameras'][0]['annotations'].append(copy.deepcopy(raw['cameras'][0]['annotations'][0]))
    if mutation=='bounds':raw['cameras'][0]['annotations'][0]['bbox']=[0,0,800,100]
    if mutation=='unknown_global':raw['cameras'][0]['annotations'][0]['global_id']=123
    if mutation=='invalid_skip':raw['cameras'][0]['skip_frames']=10
    with pytest.raises(ValueError):Dataset.model_validate(raw)


def test_duplicate_json_keys():
    with pytest.raises(ValueError,match='Duplicate JSON key'):load_dataset(b'{"name":"a","name":"b"}')


def test_updater_routes_not_exposed():
    paths={r.path for r in app.routes if hasattr(r,'path')}
    assert not any(p.startswith('/api/updates') for p in paths)


def test_converter_observed_only():
    raw={'coordinate_system':'original_video_pixels','frame_index_base':0,'players':[{'global_player_id':1,'color_group':2}],
         'videos':[{'video_name':f'event-C{i}.mp4','camera_id':i,'video_width':640,'video_height':360,'total_video_frames':10,'frame_sync_start_frame':2,'video_fps':20,'frames':[{'frame_no':3,'tracking_frame_no':1,'players':[{'kind':'detection','observed':True,'local_track_id':1,'global_player_id':1,'bbox_xyxy_px':[5,10,55,98],'occlusion_state':'Front'},{'kind':'prediction','observed':False}]}]} for i in range(2)]}
    doc,stats=convert(raw)
    assert stats['imported_observed']==stats['skipped_prediction_only']==2
    assert Dataset.model_validate(doc).cameras[0].annotations[0].frame==3


def test_checkpoint_exact_sync_and_resume_roundtrip(tmp_path,monkeypatch):
    doc=Dataset.model_validate(specimen()); pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    out=make_import(pid,doc,mapping,0)
    session=out['session']
    # Make this an actual edited sync (fractional offset: covering frame 3,
    # not nearest frame 4) and record an explicitly reviewed empty frame.
    session['cameras'][0]['offset_seconds']=-.19
    with db.transaction() as c:
        c.execute('UPDATE camera_sessions SET data=? WHERE id=?',(json.dumps(session),session['id']))
        r={'id':str(uuid.uuid4()),'video_id':mapping['C0'],'frame_index':9,'complete':True,'checked_all_people':True,'note':'reviewed'}
        c.execute('INSERT INTO entities VALUES(?,?,?,?)',(pid,'reviews',r['id'],json.dumps(r)))
        v=db.get_state(c,pid)['videos'][mapping['C0']];v['source_hash']='a'*64
        c.execute('UPDATE videos SET data=? WHERE id=?',(json.dumps(v),mapping['C0']))
    checkpoint=load_dataset(export_portable(session['id'],'C1',.27).body)
    assert checkpoint.checkpoint.camera_id=='C1'
    assert checkpoint.checkpoint.time_seconds==pytest.approx(.27)
    assert checkpoint.cameras[0].offset_seconds==pytest.approx(-.19)
    assert checkpoint.cameras[0].skip_frames==3
    assert checkpoint.cameras[0].source_sha256=='a'*64
    assert checkpoint.cameras[0].reviewed_frames==[9]
    # A fresh workstation imports the identical format. Verify hash and exact
    # offset, progress, identities, boxes, occlusion and optional cursor.
    second=tmp_path/'second';second.mkdir()
    newpid,newmap=setup_db(second,monkeypatch,checkpoint)
    with pytest.raises(ValueError, match='SHA-256 mismatch'):
        make_import(newpid,checkpoint,newmap,0,True)
    with db.transaction() as c:
        v=db.get_state(c,newpid)['videos'][newmap['C0']];v['source_hash']='a'*64
        c.execute('UPDATE videos SET data=? WHERE id=?',(json.dumps(v),newmap['C0']))
    result=make_import(newpid,checkpoint,newmap,0,True)
    assert result['session']['checkpoint']==checkpoint.checkpoint.model_dump()
    restored=load_dataset(export_portable(result['session']['id']).body)
    assert restored.model_dump()==checkpoint.model_dump()


def test_review_progress_is_explicit_and_fresh_predictions_not_trusted(tmp_path,monkeypatch):
    raw=specimen();raw['cameras'][0]['reviewed_frames']=[4,9]
    doc=Dataset.model_validate(raw);pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    result=make_import(pid,doc,mapping,0)
    assert load_dataset(export_portable(result['session']['id']).body).cameras[0].reviewed_frames==[]
    second=tmp_path/'second';second.mkdir()
    pid,mapping=setup_db(second,monkeypatch,doc)
    result=make_import(pid,doc,mapping,0,True)
    assert load_dataset(export_portable(result['session']['id']).body).cameras[0].reviewed_frames==[4,9]


def test_checkpoint_preserves_explicit_conflicting_parent_links(tmp_path,monkeypatch):
    raw=specimen();raw['cameras'][0]['annotations'][2]['global_id']=10
    raw['checkpoint']={'camera_id':'C0','time_seconds':0}
    doc=Dataset.model_validate(raw);pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    result=make_import(pid,doc,mapping,0,True)
    assert len(result['session']['assignments'])==3
    restored=load_dataset(export_portable(result['session']['id']).body)
    assert [r.global_id for r in restored.cameras[0].annotations if r.frame==4]==[10,10]


def test_bulk_delete_persistence_and_undo_keeps_other_cameras_and_global_links(tmp_path,monkeypatch):
    from backend.app.schema import Operation
    doc=Dataset.model_validate(specimen());pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    session=make_import(pid,doc,mapping,0)['session']
    before=db.snapshot(pid)
    state=before['state'];v=mapping['C0']
    ids={o['identity_uuid'] for o in state['observations'].values() if o['video_id']==v and state['identities'][o['identity_uuid']]['person_id'] in (1,2)}
    changes=[]
    for col in ('observations','segments','intervals','identities'):
        for key,r in state[col].items():
            if (col=='identities' and key in ids) or (col!='identities' and r['video_id']==v and r['identity_uuid'] in ids):
                changes.append({'collection':col,'id':key,'before':r,'after':None})
    op=Operation(id=str(uuid.uuid4()),label='Delete 2 local tracks',base_revision=before['revision'],video_id=v,changes=changes)
    db.apply(pid,op)
    after=db.snapshot(pid);saved=load_dataset(export_portable(session['id']).body)
    assert len(saved.cameras[0].annotations)==1
    assert len(saved.cameras[1].annotations)==2
    assert len(saved.people)==2
    assert all(a.local_id not in (1,2) for a in saved.cameras[0].annotations)
    inverse=[dict(collection=c.collection,id=c.id,before=c.after,after=c.before) for c in op.changes]
    db.apply(pid,Operation(id=str(uuid.uuid4()),label='Undo bulk delete',base_revision=after['revision'],video_id=v,compensates=op.id,changes=inverse))
    restored=load_dataset(export_portable(session['id']).body)
    assert sum(len(c.annotations) for c in restored.cameras)==6
    assert len([o for o in restored.cameras[0].annotations if o.global_id is not None])==3


def test_replace_and_clear_same_session_with_stale_preview_and_shared_guard(tmp_path,monkeypatch):
    from backend.app.pitch_api import replacement_impact, clear_portable
    from backend.app.multicam import create_session, get_session
    doc=Dataset.model_validate(specimen());pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    session=make_import(pid,doc,mapping,0)['session'];sid=session['id']
    modified=specimen();modified['cameras'][0]['annotations'][:]=modified['cameras'][0]['annotations'][:1]
    modified['cameras'][0]['skip_frames']=0;new=Dataset.model_validate(modified)
    with db.connect() as c: impact=replacement_impact(c,db.get_state(c,pid),mapping,new,sid,True,False)
    snapshot=db.snapshot(pid)
    with pytest.raises(ValueError,match='preview changed'):
        make_import(pid,new,mapping,snapshot['revision'],replace=True,session_id=sid,replacement_token='wrong')
    assert db.snapshot(pid)==snapshot
    out=make_import(pid,new,mapping,snapshot['revision'],replace=True,session_id=sid,replacement_token=impact['replacement_token'])
    assert out['session']['id']==sid and out['session']['cameras']==session['cameras']
    assert out['boxes']==3
    assert len(load_dataset(export_portable(sid).body).cameras[0].annotations)==1
    assert get_session(sid)['strict_ids']
    clear=clear_portable(sid,'');cleared=clear_portable(sid,clear['replacement_token'])['session']
    assert cleared['id']==sid and cleared['cameras']==session['cameras'] and not cleared['people']
    assert not db.snapshot(pid)['state']['observations']
    create_session(pid,{'name':'Other session','cameras':session['cameras'][:2]})
    with pytest.raises(ValueError,match='shared with session'):
        clear_portable(sid,'')


def test_replacement_after_deleted_session(tmp_path,monkeypatch):
    from backend.app.pitch_api import replacement_impact
    doc=Dataset.model_validate(specimen());pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    old=make_import(pid,doc,mapping,0)['session']
    # Delete only session metadata; the source recordings and labels still exist.
    from backend.app.multicam import delete_camera_session
    delete_camera_session(old['id'],old['revision'],True)
    with db.connect() as c:impact=replacement_impact(c,db.get_state(c,pid),mapping,doc)
    result=make_import(pid,doc,mapping,impact['project_revision'],replace=True,replacement_token=impact['replacement_token'])
    assert result['session']['id']!=old['id']
    assert len(db.snapshot(pid)['state']['observations'])==6


def test_strict_global_assignment_rejects_same_camera_overlap(tmp_path,monkeypatch):
    from backend.app.multicam import update_session
    doc=Dataset.model_validate(specimen());pid,mapping=setup_db(tmp_path,monkeypatch,doc)
    session=make_import(pid,doc,mapping,0)['session']
    body={k:copy.deepcopy(session[k]) for k in ('name','cameras','people','assignments','revision','strict_ids')}
    local=[a for a in body['assignments'] if a['video_id']==mapping['C0']]
    local[1]['person_uuid']=local[0]['person_uuid']
    with pytest.raises(ValueError,match='duplicate global ID'):
        update_session(session['id'],body)


def test_occlusion_range_operation_persists_export_and_undo(tmp_path, monkeypatch):
    from backend.app.schema import Operation
    doc = Dataset.model_validate(specimen())
    pid, mapping = setup_db(tmp_path, monkeypatch, doc)
    session = make_import(pid, doc, mapping, 0)['session']
    before = db.snapshot(pid)
    original = load_dataset(export_portable(session['id']).body)
    changes = []
    for key, row in before['state']['observations'].items():
        if row['video_id'] == mapping['C0'] and row['frame_index'] == 4:
            local = before['state']['identities'][row['identity_uuid']]['person_id']
            updated = dict(row, occlusion_position='back' if local == 1 else 'front',
                           occluded=local == 1, review_state='draft')
            changes.append(dict(collection='observations', id=key, before=row, after=updated))
    op = Operation(id=str(uuid.uuid4()), label='Set camera occlusion · frame range',
                   base_revision=before['revision'], video_id=mapping['C0'], changes=changes)
    db.apply(pid, op)
    exported = load_dataset(export_portable(session['id']).body)
    labels = {r.local_id: r for r in exported.cameras[0].annotations if r.frame == 4}
    assert labels[1].occlusion == 'back' and labels[1].occlusion_fraction == .2
    assert labels[2].occlusion == 'front' and labels[2].occlusion_fraction == .7
    assert exported.cameras[1:] == original.cameras[1:]
    assert exported.people == original.people
    assert [r.bbox for r in exported.cameras[0].annotations] == [r.bbox for r in original.cameras[0].annotations]
    after = db.snapshot(pid)
    inverse = [dict(collection=c.collection, id=c.id, before=c.after, after=c.before) for c in op.changes]
    db.apply(pid, Operation(id=str(uuid.uuid4()), label='Undo occlusion range',
                            base_revision=after['revision'], video_id=mapping['C0'], compensates=op.id, changes=inverse))
    restored = load_dataset(export_portable(session['id']).body)
    assert restored.cameras == original.cameras
