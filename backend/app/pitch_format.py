"""Portable PitchStudio annotation manifest. No dependency on tracker internals."""
from __future__ import annotations

import json
import math
from pathlib import PurePath
from collections import defaultdict
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
from typing import Literal

FORMAT = 'pitchstudio.annotations'
MAX_BYTES = 64 * 1024 * 1024

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Person(Strict):
    global_id: int = Field(gt=0, strict=True)
    color_group: str | None = Field(default=None, max_length=60)
    name: str = Field(default='', max_length=100)

class Box(Strict):
    frame: int = Field(ge=0, strict=True)
    local_id: int | None = Field(default=None, gt=0, strict=True)
    global_id: int | None = Field(default=None, gt=0, strict=True)
    bbox: tuple[float, float, float, float]
    occlusion: Literal['unknown', 'clear', 'front', 'back', 'occluded'] = 'unknown'
    occlusion_fraction: float | None = Field(default=None, ge=0, le=1)
    truncated: bool | None = None
    source_id: str | None = Field(default=None, max_length=200)
    note: str = Field(default='', max_length=500)

class ResumePoint(Strict):
    camera_id: str = Field(min_length=1, max_length=100)
    time_seconds: float = Field(ge=0, le=315576000)

class Camera(Strict):
    camera_id: str = Field(min_length=1, max_length=100)
    video_name: str = Field(min_length=1, max_length=255)
    width: int = Field(gt=0, le=32768, strict=True)
    height: int = Field(gt=0, le=32768, strict=True)
    fps: float = Field(gt=0, le=1000)
    frame_count: int = Field(gt=0, le=10000000, strict=True)
    source_sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    skip_frames: int = Field(default=0, ge=0, strict=True)
    offset_seconds: float | None = Field(default=None, ge=-315576000, le=315576000)
    reviewed_frames: list[int] = Field(default_factory=list, max_length=1000000)
    annotations: list[Box] = Field(default_factory=list, max_length=200000)

    @model_validator(mode='after')
    def check(self):
        if self.skip_frames >= self.frame_count:
            raise ValueError('skip_frames must be inside the source video')
        if '/' in self.video_name or '\\' in self.video_name or self.video_name in ('.', '..'):
            raise ValueError('video_name must be a filename, not a path')
        if len(self.reviewed_frames)!=len(set(self.reviewed_frames)) or any(f<0 or f>=self.frame_count for f in self.reviewed_frames):
            raise ValueError('Invalid reviewed source frames')
        seen = set()
        for row in self.annotations:
            a,b,c,d=row.bbox
            if row.frame >= self.frame_count or not (0 <= a < c <= self.width and 0 <= b < d <= self.height):
                raise ValueError(f'{self.camera_id}: invalid source frame or bounding box at frame {row.frame}')
            if row.local_id is not None:
                k=(row.frame,row.local_id)
                if k in seen: raise ValueError(f'{self.camera_id}: duplicate local ID on frame {row.frame}')
                seen.add(k)
        return self

class Dataset(Strict):
    format: Literal['pitchstudio.annotations'] = FORMAT
    version: Literal[1] = 1
    name: str = Field(min_length=1, max_length=150)
    coordinate_system: Literal['original_video_pixels'] = 'original_video_pixels'
    frame_index_base: Literal[0] = 0
    people: list[Person] = Field(default_factory=list, max_length=10000)
    cameras: list[Camera] = Field(min_length=2,max_length=64)
    review_status: Literal['draft','human_reviewed'] = 'draft'
    checkpoint: ResumePoint | None = None

    @model_validator(mode='after')
    def check(self):
        ids={p.global_id for p in self.people}
        if len(ids)!=len(self.people): raise ValueError('Duplicate global IDs')
        cams=[c.camera_id.casefold() for c in self.cameras]
        if len(cams)!=len(set(cams)): raise ValueError('Duplicate camera IDs')
        if self.checkpoint and self.checkpoint.camera_id not in {c.camera_id for c in self.cameras}:
            raise ValueError('Checkpoint camera not in manifest')
        if sum(len(c.annotations) for c in self.cameras)>250000: raise ValueError('Dataset exceeds 250,000 boxes; split the event')
        for c in self.cameras:
            for row in c.annotations:
                if row.global_id is not None and row.global_id not in ids:
                    raise ValueError(f'{c.camera_id}: unknown global ID {row.global_id}')
        return self

def load_dataset(raw: bytes) -> Dataset:
    if len(raw)>MAX_BYTES: raise ValueError('Annotation JSON exceeds 64 MiB')
    def unique(pairs):
        obj={}
        for key,value in pairs:
            if key in obj: raise ValueError('Duplicate JSON key: '+key)
            obj[key]=value
        return obj
    try:
        return Dataset.model_validate(json.loads(raw, object_pairs_hook=unique))
    except (UnicodeError, RecursionError) as e:
        raise ValueError('Invalid annotation JSON') from e
