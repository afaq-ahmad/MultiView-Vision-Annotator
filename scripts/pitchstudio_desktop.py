"""Local-only desktop launcher, usable as source or a PyInstaller frozen build."""
import argparse
import multiprocessing
import os
from pathlib import Path
import sys
import threading
import time
import webbrowser

def configure_paths():
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
    if getattr(sys,'frozen',False):
        base = Path(os.environ.get('LOCALAPPDATA',str(Path.home()))) / 'PitchStudio Annotator'
        os.environ.setdefault('PITCHSTUDIO_DATA',str(base/'Data'))
        os.environ.setdefault('FRAMEINSIGHT_WORKSPACE',str(base/'Workspace'))
        os.environ.setdefault('FRAMEINSIGHT_MODELS',str(base/'Models'))
    else:
        sys.path.insert(0,str(root))
    return root

def main():
    multiprocessing.freeze_support()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--self-test',action='store_true',help='Check packaged imports, frontend assets and local database without starting a server.')
    args=parser.parse_args()
    root=configure_paths()
    if not (root/'frontend'/'dist'/'index.html').is_file():
        print('Frontend missing. Build with npm run build or restore the complete application directory.',file=sys.stderr)
        return 1
    import uvicorn
    from backend.app.main import app
    from backend.app import db
    from backend.app.config import DATA
    from backend.app.version import APP_VERSION
    if args.self_test:
        import av
        import websockets
        db.init()
        print(f'MultiView Vision Annotator {APP_VERSION}: frontend, PyAV {av.__version__}, WebSockets {websockets.__version__}, SQLite OK')
        print(f'Data directory: {DATA}')
        return 0
    # Standard loopback port is also used by the backend Host/Origin allowlist.
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8765,loop='asyncio',http='h11',ws='websockets-sansio',access_log=False,use_colors=False))
    from backend.app.desktop_exit import enable_desktop_exit
    enable_desktop_exit(app,lambda: setattr(server,'should_exit',True))
    def open_when_ready():
        for _ in range(300):
            if server.started:
                webbrowser.open('http://127.0.0.1:8765')
                return
            if server.should_exit:return
            time.sleep(.1)
    print(f'MultiView Vision Annotator {APP_VERSION}\nData: {DATA}\nOpen http://127.0.0.1:8765\nKeep this console open while annotating. Export/save before pressing Ctrl+C.')
    if not args.no_browser:threading.Thread(target=open_when_ready,daemon=True).start()
    server.run()
    return 0 if server.started else 1

if __name__=='__main__':
    raise SystemExit(main())
