"""Opt-in shutdown for the local desktop application, never a generic server."""
import secrets
import json
from collections.abc import Callable
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel
from . import db

router = APIRouter()
ORIGINS = frozenset(('http://localhost:8765','http://127.0.0.1:8765',
                     'http://localhost:5173','http://127.0.0.1:5173'))

def enable_desktop_exit(app, shutdown: Callable[[], None]):
    """The launcher owns its process; shutdown must request graceful exit."""
    app.state.desktop_exit = shutdown
    app.state.desktop_exit_token = secrets.token_urlsafe(32)
    app.state.desktop_exiting = False

class ExitRequest(BaseModel):
    token: str

@router.get('/api/application/exit')
def exit_capability(request: Request, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    state = request.app.state
    return {'available': callable(getattr(state,'desktop_exit',None)),
            'token': getattr(state,'desktop_exit_token',None)}

@router.post('/api/application/exit')
async def exit_application(body: ExitRequest, request: Request):
    # A browser cross-origin HTML form cannot read the nonce or send JSON with
    # the correct origin. No unauthenticated GET or OS process-kill endpoint.
    if request.headers.get('origin') not in ORIGINS:
        raise HTTPException(403,'Exit requires the local application origin.')
    state = request.app.state
    shutdown = getattr(state,'desktop_exit',None)
    if not callable(shutdown):
        raise HTTPException(409,'This server is not managed by the desktop launcher.')
    if not secrets.compare_digest(body.token.encode('utf-8'),getattr(state,'desktop_exit_token','').encode('utf-8')):
        raise HTTPException(403,'Invalid exit token. Reload the application.')
    if getattr(state,'desktop_exiting',False):
        return {'exiting':True}
    with db.connect() as c:
        running = any(json.loads(row['data']).get('status') in ('queued','running')
                      for row in c.execute('SELECT data FROM jobs'))
        indexing = any(json.loads(row['data']).get('status')=='indexing'
                       for row in c.execute('SELECT data FROM videos'))
    if running or indexing:
        raise HTTPException(409,'Wait for indexing, exports or other background jobs to finish (or cancel them) before exiting.')
    state.desktop_exiting = True
    try:
        shutdown()
    except Exception as exc:
        state.desktop_exiting = False
        raise HTTPException(503,'The desktop launcher could not close safely. Try again.') from exc
    return {'exiting':True}
