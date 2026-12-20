from pathlib import Path
import json, tomllib, subprocess, shutil
r=Path(__file__).resolve().parents[1]
with (r/'shared/starship.toml').open('rb') as f: tomllib.load(f)
for p in r.rglob('*.json'): json.loads(p.read_text(encoding='utf-8'))
if shutil.which('git'): subprocess.run(['git','config','--file',str(r/'shared/delta.gitconfig'),'--list'],check=True,capture_output=True)
if shutil.which('bash'):
    for p in r.rglob('*.sh'): subprocess.run(['bash','-n',str(p)],check=True)
for p in r.rglob('*.py'): compile(p.read_text(encoding='utf-8'),str(p),'exec')
for p in [r/'ubuntu/aliases.sh',r/'windows/aliases.ps1']:
    s=p.read_text(encoding='utf-8'); assert 'workspace' not in s and 'masterschool' not in s.lower()
print('PASS: available static checks')
