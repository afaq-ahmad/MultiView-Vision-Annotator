#!/usr/bin/env python3
"""Convert SportsFlite debug visualization JSON into portable PitchStudio JSON.

No input file is modified. No video, model, or network access is needed.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def convert(data, name='Imported event', only_forwarded=False, exclude_outside_pitch=False):
    if data.get('coordinate_system') != 'original_video_pixels' or data.get('frame_index_base') != 0:
        raise ValueError('Expected zero-based original_video_pixels visualization data')
    videos=data['videos']; stats=Counter()
    if exclude_outside_pitch:
        stats['skipped_outside_pitch'] = 0
    globals_set={p['global_player_id'] for p in data.get('players',[]) if p.get('global_player_id') is not None}
    globals_set|={r['global_player_id'] for v in videos for f in v['frames'] for r in f['players'] if r.get('global_player_id') is not None and r.get('observed')}
    if any(type(x) is not int or x<0 for x in globals_set): raise ValueError('Invalid global ID')
    # Upstream track IDs are positive; relocate only zero, keep all other IDs.
    gidmap={g:g if g else max(globals_set,default=0)+1 for g in globals_set}
    people_data={p['global_player_id']:p for p in data.get('players',[]) if p.get('global_player_id') is not None}
    people=[{'global_id':gidmap[g],'color_group':None if people_data.get(g,{}).get('color_group') is None else str(people_data[g]['color_group']),'name':f'Player {gidmap[g]}'} for g in sorted(globals_set)]
    cameras=[]
    for v in videos:
        w,h=v['video_width'],v['video_height']; count=v['total_video_frames']; skip=v['frame_sync_start_frame']
        local_set={r['local_track_id'] for f in v['frames'] for r in f['players'] if r.get('local_track_id') is not None and r.get('observed')}
        if any(type(x) is not int or x<0 for x in local_set): raise ValueError('Invalid local ID')
        lidmap={l:l if l else max(local_set,default=0)+1 for l in local_set}
        rows=[]; seen=set()
        camera_id=(re.search(r'-(C\d+)\.',v['video_name'],re.I) or [None,v.get('camera_name',str(v['camera_id']))])[1]
        for f in v['frames']:
            frame=f['frame_no']
            if frame != skip+f['tracking_frame_no']: raise ValueError(f'{camera_id}: inconsistent frame mapping')
            for r in f['players']:
                if not r.get('observed') or r.get('kind')!='detection':
                    stats['skipped_prediction_only']+=1;continue
                # SportsFlite already classifies detections rejected by its pitch filter.
                # Keep all other stages, including unknown/unclassified detections.
                # Filter per observation, never delete a whole player/track identity.
                if exclude_outside_pitch and r.get('pipeline_stage') == 'excluded_outside_pitch':
                    stats['skipped_outside_pitch'] += 1
                    continue
                if only_forwarded and r.get('pipeline_stage')!='forwarded_to_3d':
                    stats['skipped_non_forwarded']+=1;continue
                box=r.get('bbox_xyxy_px')
                if not isinstance(box,list) or len(box)!=4 or not all(type(x) in (int,float) and math.isfinite(x) for x in box) or not (0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):
                    stats['skipped_invalid_box']+=1;continue
                local=lidmap.get(r.get('local_track_id')); global_id=gidmap.get(r.get('global_player_id'))
                notes=[]
                if local is None: stats['missing_local_id']+=1
                if local is not None and (frame,local) in seen:
                    notes.append(f'Duplicate predicted local ID {local}');local=None;stats['duplicate_local_id']+=1
                if local is not None: seen.add((frame,local))
                if r.get('local_track_id')==0: notes.append('Source local ID 0 remapped')
                if r.get('global_player_id')==0: notes.append('Source global ID 0 remapped')
                if r.get('pipeline_stage')!='forwarded_to_3d':notes.append(str(r.get('pipeline_stage','unclassified')))
                state=str(r.get('occlusion_state') or '').lower()
                # A pipeline "Front" is a suggestion, not a measured fraction.
                occlusion={'individual':'clear','front':'front','background':'back','back':'back','occluded':'occluded'}.get(state,'unknown')
                rows.append({'frame':frame,'local_id':local,'global_id':global_id,'bbox':box,'occlusion':occlusion,'occlusion_fraction':None,'source_id':r.get('entry_id'),'note':'; '.join(notes)})
                stats['imported_observed']+=1
        cameras.append({'camera_id':camera_id,'video_name':v['video_name'],'width':w,'height':h,'fps':v['video_fps'],'frame_count':count,'skip_frames':skip,'annotations':rows})
    return {'format':'pitchstudio.annotations','version':1,'name':name,'coordinate_system':'original_video_pixels','frame_index_base':0,'people':people,'cameras':cameras,'review_status':'draft'},dict(stats)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--name')
    p.add_argument('--only-forwarded', action='store_true',
                   help='Import only detections forwarded to 3D tracking.')
    p.add_argument('--exclude-outside-pitch', action='store_true',
                   help='Skip detections marked excluded_outside_pitch by SportsFlite. '
                        'Other detections are retained, including those with unknown pitch status.')
    a=p.parse_args()
    if a.input.resolve()==a.output.resolve() or a.output.exists():p.error('Choose a new output path; existing files are never overwritten.')
    data=json.loads(a.input.read_text(encoding='utf-8'))
    doc,stats=convert(data,a.name or a.input.stem.replace('-player-visualization','')[:150],only_forwarded=a.only_forwarded, exclude_outside_pitch=a.exclude_outside_pitch)
    # The portable converter works with the standard library alone. The full
    # validator is used if application dependencies are installed.
    try:
        from backend.app.pitch_format import Dataset
    except ModuleNotFoundError:
        Dataset=None
    if Dataset: Dataset.model_validate(doc)
    with a.output.open('x',encoding='utf-8') as f:json.dump(doc,f,separators=(',',':'),allow_nan=False)
    print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
