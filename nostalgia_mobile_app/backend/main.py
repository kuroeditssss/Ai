from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import json

ROOT = Path(__file__).parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
app = FastAPI(title='Nostalgia Cartoon Studio API', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])

class ProjectIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    topic: str = ''
    format: str = '9:16'
    duration_seconds: int = Field(default=57, ge=5, le=3600)
    script: str = ''
    voice_mode: str = 'upload'

@app.get('/health')
def health():
    return {'ok': True, 'app': 'Nostalgia Cartoon Studio', 'version': '0.1.0'}

@app.get('/engines')
def engines():
    names = ['vector_rig_v8.py','vector_rig_v7.py','vector_rig_v6.py','vector_rig_v5.py','cutout_engine.py','sprite_animator.py','dialogue_sync.py','paper_transitions.py','helper.js']
    return {'preserved': [{'file': n, 'exists': (ROOT/'engines'/n).exists()} for n in names]}

@app.post('/projects')
def create_project(p: ProjectIn):
    pid = str(uuid4())
    obj = {'id':pid, **p.model_dump(), 'status':'draft'}
    (DATA/f'{pid}.json').write_text(json.dumps(obj, ensure_ascii=False, indent=2))
    return obj

@app.get('/projects')
def list_projects():
    return [json.loads(p.read_text()) for p in sorted(DATA.glob('*.json'), key=lambda x:x.stat().st_mtime, reverse=True)]

@app.get('/projects/{pid}')
def get_project(pid: str):
    f = DATA/f'{pid}.json'
    if not f.exists(): raise HTTPException(404, 'Project not found')
    return json.loads(f.read_text())

@app.put('/projects/{pid}')
def update_project(pid: str, p: ProjectIn):
    f = DATA/f'{pid}.json'
    if not f.exists(): raise HTTPException(404, 'Project not found')
    obj = {'id':pid, **p.model_dump(), 'status':'draft'}
    f.write_text(json.dumps(obj, ensure_ascii=False, indent=2))
    return obj

@app.post('/projects/{pid}/render')
def render_project(pid: str):
    f = DATA/f'{pid}.json'
    if not f.exists(): raise HTTPException(404, 'Project not found')
    # The original ZIP contains reusable drawing/animation primitives, but no end-to-end
    # scene orchestration function. Do not pretend a render exists until that adapter is built.
    raise HTTPException(501, 'Render adapter is not connected yet. Original engines are preserved; scene orchestration and FFmpeg export are the next implementation milestone.')
