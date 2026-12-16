"""Build and smoke-test the current platform."""
from pathlib import Path
import os
import platform
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
os.chdir(root)
mac = sys.platform=='darwin'
arch = platform.machine()
suffix = ('macOS-AppleSilicon' if arch=='arm64' else 'macOS-Intel') if mac else 'Windows'
if sys.platform not in ('darwin','win32') or (sys.argv[1:] and sys.argv[1]!=suffix):
    raise SystemExit('Run on the matching platform and architecture')
out = root/'dist'/suffix
upload = root/'dist/upload'
upload.mkdir(exist_ok=True,parents=True)
os.environ.setdefault('PYINSTALLER_CONFIG_DIR',str(root/'build/cache'/suffix))
args = ['--noconfirm','--windowed','--name','RetroHubby','--paths',str(root),
        '--distpath',str(out),'--workpath',str(root/'build'/suffix),
        '--add-data',str(root/'retrohubby/web')+os.pathsep+'retrohubby/web',
        '--add-data',str(root/'retrohubby/content/*.json')+os.pathsep+'retrohubby/content']
if mac:
    args += ['--icon','packaging/icon.icns','--osx-bundle-identifier','pl.smileyy.retrohubby','--target-arch',arch]
else:
    args += ['--icon','packaging/icon.ico','--onefile']
from PyInstaller.__main__ import run
run(args+['packaging/entry.py'])
if mac:
    app = out/'RetroHubby.app'
    exe = app/'Contents/MacOS/RetroHubby'
    subprocess.run(['lipo',exe,'-verify_arch',arch],check=True)
    subprocess.run([exe,'--self-test'],check=True,timeout=30)
    subprocess.run(['ditto','-c','-k','--keepParent',app,upload/f'RetroHubby-{suffix}.zip'],check=True)
else:
    exe = out/'RetroHubby.exe'
    subprocess.run([exe,'--self-test'],check=True,timeout=45)
    shutil.copy2(exe,upload/'RetroHubby-Windows.exe')
