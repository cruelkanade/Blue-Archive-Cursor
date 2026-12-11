import sys, tempfile, time, tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from app import App,ROOT,ALL,IMPORTED,short
from test_fixtures import THEMES
from theme_store import Store,ROLE_MAP
from tkinter import simpledialog
class Mock(Store):
    theme='Demo-Multi'; size=32
    def current(self):return self.theme,self.size
    def apply_settings(self,theme,size):self.theme=theme;self.size=size
with tempfile.TemporaryDirectory() as d:
    d=Path(d); s=Mock(home=d,config=d/'cfg',roots=[d/'.icons',THEMES,Path('/usr/share/icons')]); root=tk.Tk(); a=App(root,s)
    def drain(secs=.6):
        until=time.monotonic()+secs
        while time.monotonic()<until:root.update();time.sleep(.01)
    drain(); assert len(a.tiles)>10,len(a.tiles)
    a.source.set(short('Demo-Mini')); a.show_catalog();drain(); tile,p,label=a.tiles[0];tile.event_generate('<Button-1>');drain(.2); assert 'normal' in a.overrides
    a.tree.selection_set('link');drain(.2);a.source.set(short('Demo-Multi-Animated'));a.show_catalog();drain(); tile,p,label=a.tiles[-1];tile.event_generate('<Button-1>');drain(.2);assert 'link' in a.overrides
    a.size.set('64'); a.change_size(); drain(); assert {max(f.image.size) for f in a.preview_frames}=={64}
    simpledialog.askstring=lambda *a,**k:'Test Mix'; a.apply(); drain();assert s.current()[0].startswith('KuroCursor-'); assert len(s.list_schemes()['Test Mix']['overrides'])==2; assert s.current()[1]==64
    for role in ('normal','link','wait','text'):
        for alias in ROLE_MAP[role][1]:assert (s.dest/s.theme/'cursors'/alias).is_file(),alias
    assert (s.modern_dest/s.theme/'cursors'/'default').is_file()
    a.source.set(ALL);a.show_catalog();drain(1.3);assert len(a.tiles)>40,len(a.tiles)
    a.close()
    root=tk.Tk(); b=App(root,s);drain(); assert b.active_name=='Test Mix';assert len(b.overrides)==2; b.close()
    print('GUI: catalog, mix two themes, save, apply, native alias coverage, restart restore: PASS')
