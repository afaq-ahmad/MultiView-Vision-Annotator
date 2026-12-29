"""Packaged offline localhost server for the native Windows tray launcher."""
import argparse
import ctypes
import multiprocessing
import os
from pathlib import Path
import sys
import threading
import time
import traceback

def configure_paths():
    base=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'PitchStudio Annotator'
    for name in ('Data','Workspace','Models','Logs'):
        (base/name).mkdir(parents=True,exist_ok=True)
    os.environ.setdefault('PITCHSTUDIO_DATA',str(base/'Data'))
    os.environ.setdefault('FRAMEINSIGHT_WORKSPACE',str(base/'Workspace'))
    os.environ.setdefault('FRAMEINSIGHT_MODELS',str(base/'Models'))
    return base

def main():
    multiprocessing.freeze_support()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=int,default=0)
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    base=configure_paths()
    if args.self_test:
        import av,uvicorn,websockets
        from backend.app.main import app
        from backend.app.config import DATA,ROOT
        from backend.app import db
        from backend.app.version import APP_VERSION
        assert (ROOT/'frontend'/'dist'/'index.html').is_file()
        db.init()
        print(f'MultiView Vision Annotator {APP_VERSION}: PyAV {av.__version__}, WebSockets {websockets.__version__}, SQLite and frontend OK; data={DATA}')
        return 0
    log=base/'Logs'/'server.log'
    if log.exists() and log.stat().st_size>2*1024*1024:
        log.replace(base/'Logs'/'server.previous.log')
    with log.open('a',encoding='utf-8',buffering=1) as stream:
        sys.stdout=sys.stderr=stream
        try:
            import uvicorn
            from backend.app.main import app
            server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8765,access_log=False,loop='asyncio',http='h11',ws='websockets-sansio',use_colors=False))
            if os.name=='nt' and args.parent:
                kernel=ctypes.WinDLL('kernel32',use_last_error=True)
                kernel.OpenEventW.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p]
                kernel.OpenEventW.restype=ctypes.c_void_p
                kernel.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
                kernel.OpenProcess.restype=ctypes.c_void_p
                kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
                kernel.WaitForSingleObject.restype=ctypes.c_ulong
                kernel.SetEvent.argtypes=kernel.CloseHandle.argtypes=[ctypes.c_void_p]
                ready=kernel.OpenEventW(0x0002,False,'Local\\PitchStudioAnnotator.Ready.v2')
                stop=kernel.OpenEventW(0x100000,False,'Local\\PitchStudioAnnotator.Stop.v2')
                parent=kernel.OpenProcess(0x100000,False,args.parent)
                if not ready or not stop or not parent:
                    raise OSError('Desktop launcher unavailable; open MultiViewVisionAnnotator.exe again.')
                def lifecycle():
                    announced=False
                    while not server.should_exit:
                        if server.started and not announced:
                            kernel.SetEvent(ready);announced=True
                        if kernel.WaitForSingleObject(stop,0)==0 or kernel.WaitForSingleObject(parent,0)==0:
                            server.should_exit=True
                            break
                        time.sleep(.2)
                    for h in (ready,stop,parent): kernel.CloseHandle(h)
                threading.Thread(target=lifecycle,daemon=True).start()
            server.run()
            return 0 if server.started else 1
        except BaseException:
            traceback.print_exc()
            return 1
        finally:
            stream.flush()

if __name__=='__main__':
    sys.exit(main())
