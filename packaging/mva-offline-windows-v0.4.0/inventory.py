"""Emit a SHA-256 inventory of the exact clean tracked source checkout."""
import hashlib, json, subprocess
from pathlib import Path
root=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip())
if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=root).strip():
    raise SystemExit("Refuse modified tracked source")
rows=[]
for name in subprocess.check_output(["git","ls-files","-z"],cwd=root).decode().split("\0"):
    if not name: continue
    p=root/name
    if p.is_symlink() or not p.is_file(): raise ValueError(name)
    b=p.read_bytes()
    rows.append({"path":name,"sha":hashlib.sha256(f"blob {len(b)}\0".encode()+b).hexdigest()})
print(json.dumps(rows,indent=2))
