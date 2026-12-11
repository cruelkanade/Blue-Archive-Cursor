#!/usr/bin/env python3
"""Optional data-only content provider for Firefox/Chromium Snap."""
from pathlib import Path
import argparse, shutil, subprocess, sys, tempfile
from theme_store import Store, safe_name
from cursor_formats import read_xcursor, safe_read
PACKAGE='kurocursor-local-themes'
MARKER='kurocursor-content-provider-v1'
MOUNT=Path('/snap')/PACKAGE/'current'


def run(*args, capture=False, check=True):
    p=subprocess.run(args,text=True,capture_output=capture)
    if check and p.returncode: raise RuntimeError('Command failed: '+' '.join(args[:3])+': '+((p.stderr or p.stdout or '').strip() if capture else 'see above'))
    return p


def current_theme(store):
    name,size=store.current(); root=store.dest/name
    if not safe_name(name) or not name.startswith('KuroCursor-') or not (root/'.kurocursor-generated').is_file(): raise RuntimeError('Save and apply a KuroCursor scheme first.')
    if (root/'.kurocursor-generated').read_text().strip()!='3': raise RuntimeError('Reapply the scheme in the current KuroCursor version before synchronizing.')
    if {f.size for f in read_xcursor(safe_read(root/'cursors'/'left_ptr'))}!={size}: raise RuntimeError('Theme and GNOME size differ. Save and apply again.')
    return name,size,root


def stage_theme(name,size,root,stage):
    if not safe_name(name) or not name.startswith('KuroCursor-'): raise ValueError('Unsafe theme name')
    dst=stage/'share'/'icons'/name; (dst/'cursors').mkdir(parents=True)
    src=(root/'cursors').resolve(); seen={}
    for path in sorted(src.iterdir()):
        real=path.resolve()
        if not safe_name(path.name) or not real.is_file() or real.parent!=src: raise ValueError('Unexpected cursor path: '+str(path))
        if real in seen:
            (dst/'cursors'/path.name).symlink_to(seen[real]); continue
        data=safe_read(real); frames=read_xcursor(data)
        if any(f.size!=size or max(f.image.size)!=size for f in frames): raise ValueError('Incorrect cursor size: '+path.name)
        (dst/'cursors'/path.name).write_bytes(data); seen[real]=path.name
    (dst/'index.theme').write_text('[Icon Theme]\nName='+name+'\nInherits=Adwaita\n',encoding='utf-8')
    meta=stage/'meta'; meta.mkdir()
    (meta/'snap.yaml').write_text('name: '+PACKAGE+'\nversion: "0.3-'+name.rsplit('-',1)[-1]+'"\nsummary: Local KuroCursor cursor theme\ndescription: Locally generated cursor images only; no executable apps or hooks.\nbase: core22\nconfinement: strict\ngrade: stable\nslots:\n  icon-themes:\n    interface: content\n    content: icon-themes\n    source:\n      read:\n        - $SNAP/share/icons/'+name+'\n',encoding='utf-8')
    (meta/MARKER).write_text(name+'\n',encoding='utf-8'); return dst


def browser_plugs():
    if not shutil.which('snap'):return []
    out=[]
    for b in ('firefox','chromium'):
        if run('snap','list',b,capture=True,check=False).returncode:continue
        p=run('snap','connections',b,capture=True,check=False)
        if not p.returncode and any(len(r)>=3 and r[0].split('[',1)[0]=='content' and r[1]==b+':icon-themes' for r in map(str.split,p.stdout.splitlines())):out.append(b+':icon-themes')
    return out


def installed():return not run('snap','list',PACKAGE,capture=True,check=False).returncode

def owned():return (MOUNT/'meta'/MARKER).is_file()

def synced(name):return owned() and (MOUNT/'share'/'icons'/name/'cursors'/'left_ptr').is_file()

def connected(plug):
    p=run('snap','connections',plug.split(':')[0],capture=True,check=False)
    return any(len(r)>=3 and r[1]==plug and r[2]==PACKAGE+':icon-themes' for r in map(str.split,p.stdout.splitlines()))


def status(store):
    name,size,_=current_theme(store); print(f'Active theme: {name} ({size} px)')
    plugs=browser_plugs(); print('Snap browser plugs:',', '.join(plugs) or 'none detected')
    if plugs:
        print('Current theme in provider:', 'yes' if synced(name) else 'no')
        for p in plugs:print(p, 'connected' if connected(p) else 'not connected')


def sync(store):
    name,size,root=current_theme(store); plugs=browser_plugs()
    if not plugs:print('No supported Firefox/Chromium Snap icon-themes plug detected; no changes made.');return
    if installed() and not owned():raise RuntimeError('Existing snap name is not owned by KuroCursor. Refusing to replace it.')
    print(f'Current theme: {name} ({size} px)\nBrowser connections: '+', '.join(plugs))
    print('A local unsigned, strictly confined content snap will be installed/updated using sudo. It contains cursor images only. No browser data, existing theme connections, or sandbox security settings are changed.')
    print('Close Firefox/Chromium before continuing. After changing your scheme/size, run sync again.')
    if input('Continue? [y/N] ').strip().lower() not in ('y','yes'):print('Cancelled.');return
    if not synced(name):
        with tempfile.TemporaryDirectory(prefix='kurocursor-snap-') as td:
            tmp=Path(td); stage=tmp/'stage'; stage.mkdir(); out=tmp/'out'; out.mkdir()
            stage_theme(name,size,root,stage)
            run('snap','pack',str(stage),str(out))
            files=list(out.glob('*.snap'))
            if len(files)!=1:raise RuntimeError('snap pack did not produce exactly one file')
            run('sudo','snap','install','--dangerous',str(files[0]))
    if not synced(name):raise RuntimeError('Provider installation could not be verified')
    for p in plugs:
        if not connected(p):run('sudo','snap','connect',p,PACKAGE+':icon-themes')
        if not connected(p):raise RuntimeError('Connection not verified: '+p)
    print('Provider and browser connections verified. Reopen browser; actual display must be checked on your desktop.')


def remove():
    if not shutil.which('snap') or not installed():print('No local provider installed.');return
    if not owned():raise RuntimeError('Refusing to remove an unmanaged snap.')
    if input('Remove only the local KuroCursor theme provider? [y/N] ').strip().lower() in ('y','yes'):run('sudo','snap','remove',PACKAGE)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('action',choices=['check','sync','remove']); args=parser.parse_args()
    try:
        if args.action=='remove':remove()
        elif args.action=='check':status(Store())
        else:sync(Store())
    except (OSError,ValueError,RuntimeError,KeyboardInterrupt,EOFError) as e:
        print('KuroCursor:',e,file=sys.stderr);sys.exit(1)
