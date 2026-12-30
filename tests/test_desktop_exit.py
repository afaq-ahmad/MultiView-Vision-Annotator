import json
import uuid
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.app import db
from backend.app.desktop_exit import enable_desktop_exit, router

ORIGIN={'Origin':'http://127.0.0.1:8765'}

@pytest.fixture(autouse=True)
def isolated_database(monkeypatch,tmp_path):
    monkeypatch.setattr(db,'DB',tmp_path/'exit.sqlite3')

def make_client(shutdown=None):
    db.init()
    app=FastAPI()
    app.include_router(router)
    if shutdown is not None:
        enable_desktop_exit(app,shutdown)
    return TestClient(app)

def test_exit_requires_desktop_mode_origin_and_nonce():
    called=[]
    client=make_client()
    assert client.get('/api/application/exit').json()['available'] is False
    assert client.post('/api/application/exit',headers=ORIGIN,json={'token':'none'}).status_code==409
    client=make_client(lambda:called.append(True))
    capability=client.get('/api/application/exit')
    assert capability.headers['Cache-Control']=='no-store'
    token=capability.json()['token']
    body={'token':token}
    assert client.post('/api/application/exit',json=body).status_code==403
    assert client.post('/api/application/exit',headers={'Origin':'https://example.org'},json=body).status_code==403
    assert client.post('/api/application/exit',headers=ORIGIN,json={'token':'wrong'}).status_code==403
    assert client.post('/api/application/exit',headers=ORIGIN,json={'token':'☃'}).status_code==403
    assert not called

def test_exit_calls_graceful_launcher_once_and_blocks_running_jobs():
    called=[]
    client=make_client(lambda:called.append(True))
    token=client.get('/api/application/exit').json()['token']
    p,j=str(uuid.uuid4()),str(uuid.uuid4())
    try:
        with db.transaction() as c:
            c.execute('INSERT INTO projects(id,name,created_at) VALUES(?,?,?)',(p,'exit test',db.now()))
            c.execute('INSERT INTO jobs VALUES(?,?,?)',(j,p,json.dumps({'status':'running'})))
        assert client.post('/api/application/exit',headers=ORIGIN,json={'token':token}).status_code==409
        assert not called
        with db.transaction() as c:
            c.execute('DELETE FROM jobs WHERE id=?',(j,))
        assert client.post('/api/application/exit',headers=ORIGIN,json={'token':token}).json()=={'exiting':True}
        assert client.post('/api/application/exit',headers=ORIGIN,json={'token':token}).json()=={'exiting':True}
        assert called==[True]
    finally:
        with db.transaction() as c:
            c.execute('DELETE FROM jobs WHERE id=?',(j,))
            c.execute('DELETE FROM projects WHERE id=?',(p,))

def test_exit_failure_is_reported_and_can_be_retried():
    called=[]
    def shutdown():
        called.append(True)
        if len(called)==1: raise OSError('launcher absent')
    client=make_client(shutdown)
    body={'token':client.get('/api/application/exit').json()['token']}
    assert client.post('/api/application/exit',headers=ORIGIN,json=body).status_code==503
    assert client.post('/api/application/exit',headers=ORIGIN,json=body).json()=={'exiting':True}
