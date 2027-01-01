"""Prepare verified, relocatable Windows x64 runtime and application payload."""
import base64,csv,hashlib,io,json,os,re,shutil,subprocess,zipfile
from pathlib import Path,PurePosixPath
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2]
PACK=Path(__file__).resolve().parent
BUILD=ROOT/'.pitchstudio-build/windows'
PAYLOAD=BUILD/'payload'
VERSION='3.13.17'
SHA='9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def parts(name):
    p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:raise ValueError('Unsafe package path '+name)
    return p.parts
def extract(z,root):
    for info in z.infolist():
        if info.is_dir():continue
        dest=root.joinpath(*parts(info.filename));dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(z.read(info))
def normalized(s):return re.sub(r'[-_.]+','-',s).lower()
archive=BUILD/f'python-{VERSION}-embed-amd64.zip'
assert sha(archive)==SHA,'CPython published checksum mismatch'
expected={normalized(n):v for n,v in (line.split('==') for line in (PACK/'requirements-runtime.txt').read_text().splitlines() if line.strip() and not line.startswith('#'))}
wheels=sorted((BUILD/'wheels').glob('*.whl'))
seen={}
for wheel in wheels:
    n,v,*rest=wheel.stem.split('-');n=normalized(n)
    if n in seen or expected.get(n)!=v or rest[-1] not in ('win_amd64','any'):raise ValueError('Unexpected wheel '+wheel.name)
    seen[n]=v
    if n=='av':assert sha(wheel)=='2f93f859e0705abe2958889ef08699db44a3ff11964e1bbe2a6beb95a680e248','PyAV published wheel SHA mismatch'
assert seen==expected,(seen,expected)
if PAYLOAD.exists():shutil.rmtree(PAYLOAD)
runtime=PAYLOAD/'runtime'
runtime.mkdir(parents=True)
with zipfile.ZipFile(archive) as z:extract(z,runtime)
site=runtime/'Lib'/'site-packages';site.mkdir(parents=True)
for wheel in wheels:
    with zipfile.ZipFile(wheel) as z:
        records=[x for x in z.namelist() if x.endswith('.dist-info/RECORD')]
        assert len(records)==1,wheel.name
        for name,digest,size in csv.reader(io.StringIO(z.read(records[0]).decode())):
            if not digest:continue
            data=z.read(name);algo,encoded=digest.split('=',1)
            assert algo=='sha256' and len(data)==int(size),name
            assert base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')==encoded,name
        for info in z.infolist():
            if info.is_dir():continue
            p=parts(info.filename)
            if p[0].endswith('.data'):
                if p[1] not in ('purelib','platlib'):continue
                p=p[2:]
            dest=site.joinpath(*p)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists() and dest.read_bytes()!=z.read(info):raise ValueError('Wheel collision '+str(dest))
            dest.write_bytes(z.read(info))
(runtime/'python313._pth').write_text('python313.zip\n.\nLib/site-packages\n../app\nimport site\n',encoding='ascii')
app=PAYLOAD/'app';app.mkdir()
shutil.copy(ROOT/'README.md',app/'README.md')
for name in ('LICENSE','CHANGELOG.md','SECURITY.md','SUPPORT.md','ACCESSIBILITY.md','CODE_OF_CONDUCT.md','CONTRIBUTING.md'):
    shutil.copy(ROOT/name,app/name)
shutil.copytree(ROOT/'backend',app/'backend',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
shutil.copytree(ROOT/'frontend/dist',app/'frontend/dist',ignore=shutil.ignore_patterns('*.map'))
shutil.copy(ROOT/'packaging/mva-windows/windows_server.py',app/'windows_server.py')
(app/'scripts').mkdir();shutil.copy(ROOT/'scripts/convert_sportsflite.py',app/'scripts')
(app/'docs').mkdir()
for name in ('PITCH_FORMAT.md','PITCH_WINDOWS.md','PITCH_TESTING.md','SECURITY_REVIEW.md','MVA_WORKFLOW.md','pitchstudio.schema.json','example-six-camera.json'):
    if (ROOT/'docs'/name).is_file():shutil.copy(ROOT/'docs'/name,app/'docs'/name)
shutil.copytree(ROOT/'docs/images',app/'docs/images')
(app/'docs/releases').mkdir();shutil.copy(ROOT/'docs/releases/mva-v0.4.0.md',app/'docs/releases')
shutil.copytree(ROOT/'assets',app/'assets')
# complete source of this application and exact recipes (no local data files)
source=app/'source';source.mkdir()
source_commit=os.environ['MVA_SOURCE_COMMIT']
assert re.fullmatch(r'[a-f0-9]{40}|[a-f0-9]{64}', source_commit), 'Invalid source revision'
source_tree=json.loads(Path(os.environ['MVA_SOURCE_TREE']).read_text())
files={Path(row['path']) for row in source_tree}
for row in source_tree:
    p=ROOT/row['path'];data=p.read_bytes()
    assert hashlib.sha256(f"blob {len(data)}\0".encode()+data).hexdigest()==row['sha'],row['path']
files.update(p.relative_to(ROOT) for p in PACK.iterdir() if p.is_file())
shutil.copy(Path(os.environ['MVA_SOURCE_TREE']), source/'source-tree.json')
files.update(Path('docs')/name for name in ('pitchstudio.schema.json','example-six-camera.json') if (ROOT/'docs'/name).is_file())
for f in sorted(files):
    if not (ROOT/f).is_file() or (ROOT/f).is_symlink():continue
    if any(p in {'.git','.venv','node_modules','.pitchstudio','.pitchstudio-build','__pycache__','.pytest_cache','deliverables'} for p in f.parts):raise ValueError(f)
    target=source/f;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy(ROOT/f,target)
licenses=PAYLOAD/'licenses';licenses.mkdir()
shutil.copy(ROOT/'LICENSE',licenses/'FrameInsight-MIT.txt')
shutil.copy(runtime/'LICENSE.txt',licenses/'Python-LICENSE.txt')
for info in site.glob('*.dist-info'):
    for file in info.rglob('*'):
        if file.is_file() and ('license' in str(file.relative_to(info)).lower() or file.name.lower().startswith(('copying','notice','metadata'))):
            dest=licenses/'python'/info.name/file.relative_to(info);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy(file,dest)
for name in ('THIRD-PARTY.txt','START-HERE.txt'):
    shutil.copy(PACK/name,licenses/name if name=='THIRD-PARTY.txt' else PAYLOAD/name)
shutil.copy(ROOT/'packaging/third-party/GPL-3.txt',licenses/'FFmpeg-GPL-3.txt')
shutil.copy(PACK/'video-library-sources.json',licenses/'video-library-sources.json')
for name in ('av-18.1.1.tar.gz','pyav-ffmpeg-8.1.3-1.tar.gz'):
    src=BUILD/name
    if src.is_file():
        entries=json.loads((PACK/'video-library-sources.json').read_text())['packages']
        assert sha(src)==next(p['sha256'] for p in entries if p['filename']==name)
        shutil.copy(src,licenses/name)
shutil.copy(ROOT/'frontend/src/components/ui/LICENSE',licenses/'shadcn-ui-LICENSE.txt')
shutil.copy(ROOT/'frontend/src/vendor/SHADCN-LICENSE.md',licenses/'shadcn-tailwind-LICENSE.md')
lock=json.loads((ROOT/'frontend/package-lock.json').read_text())
for rel,meta in lock['packages'].items():
    if not rel.startswith('node_modules/') or meta.get('dev') and rel!='node_modules/tailwindcss':continue
    path=ROOT/'frontend'/rel
    if not path.is_dir():continue
    for file in path.iterdir():
        if file.is_file() and file.name.lower().startswith(('license','copying','notice')):
            dest=licenses/'frontend'/rel.removeprefix('node_modules/')/file.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy(file,dest)
manifest={'app':'MultiView Vision Annotator','app_version':'0.4.0','target':'Windows 10/11 x64','python_version':VERSION,'python_sha256':SHA,'wheels':{f.name:sha(f) for f in wheels},'source_commit':source_commit,'source_requirements_av':'18.1.1','packaged_runtime_av':'18.1.1','upstream_base':'0614a5ef36469025cc5b5df4953a93935f351986','build':'cross-built on Linux; no native Windows execution test','media_included':False,'packaging_recipe':'packaging/mva-offline-windows-v0.4.0'}
# SHA-256 of every staged file, run verification after extracting installer.
manifest['files']={str(f.relative_to(PAYLOAD)).replace('\\','/'):sha(f) for f in sorted(PAYLOAD.rglob('*')) if f.is_file()}
(PAYLOAD/'build-manifest.json').write_text(json.dumps(manifest,indent=2))
shutil.copy(ROOT/'assets/mva.ico',BUILD/'mva.ico')
(BUILD/'launcher.rc').write_text('1 ICON "mva.ico"\n1 VERSIONINFO\n FILEVERSION 0,4,0,0\n PRODUCTVERSION 0,4,0,0\n FILEOS 4\n FILETYPE 1\nBEGIN\n BLOCK "StringFileInfo"\n BEGIN\n  BLOCK "040904b0"\n  BEGIN\n   VALUE "CompanyName", "MultiView Vision Annotator project"\n   VALUE "FileDescription", "MultiView Vision Annotator desktop launcher"\n   VALUE "FileVersion", "0.4.0"\n   VALUE "ProductName", "MultiView Vision Annotator"\n   VALUE "ProductVersion", "0.4.0"\n  END\n END\n BLOCK "VarFileInfo"\n BEGIN\n  VALUE "Translation", 0x409, 1200\n END\nEND\n')
for name in ('launcher.c','installer.nsi'):shutil.copy(PACK/name,BUILD/name)
(BUILD/'output').mkdir(exist_ok=True)
print(f'Prepared {sum(f.stat().st_size for f in PAYLOAD.rglob("*") if f.is_file())/1024**2:.1f} MiB, {len(wheels)} verified Windows wheels')
