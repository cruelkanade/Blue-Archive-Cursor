#!/usr/bin/env python3
"""Exercise custom controls without modifying real desktop settings."""
import tempfile,time,tkinter as tk
from pathlib import Path
from app import App,ROOT,ALL
from test_fixtures import THEMES
from theme_store import Store

class Mock(Store):
    def current(self):return 'Demo-Multi',72

with tempfile.TemporaryDirectory() as d:
    d=Path(d);s=Mock(home=d,config=d/'cfg',roots=[d/'.icons',THEMES]);root=tk.Tk();a=App(root,s)
    def drain(secs=.2):
        until=time.monotonic()+secs
        while time.monotonic()<until:root.update();time.sleep(.01)
    drain(.6);assert not root.cget('menu')
    a.more.invoke();drain();assert a.popup and a.popup.win.grab_current()==a.popup.win
    p=a.popup;p.win.event_generate('<Down>');drain();assert p.hot==0;p.win.event_generate('<Down>');drain();assert p.hot==1;p.win.event_generate('<Escape>');drain();assert a.popup is None
    a.sizebox.invoke();drain();p=a.popup
    assert p.total>p.height
    for _ in range(15):p.step(1)
    assert p.hot==14 and p.canvas.canvasy(0)>0
    p.activate(p.hot);drain();assert a.size.get()=='128' and a.size_label.get()=='128 px' and a.popup is None
    a.sourcebox.invoke();drain();p=a.popup
    # Mouse selection through the real popup binding.
    _,t,b=p.rows[0];y=int((t+b)/2);x=40
    p.canvas.event_generate('<ButtonPress-1>',x=x,y=y,rootx=p.win.winfo_rootx()+x,rooty=p.win.winfo_rooty()+y);drain(.7);assert a.source.get()==ALL and len(a.tiles)>40 and a.popup is None
    a.schemebox.invoke();drain();p=a.popup;index=next(i for i,e in enumerate(p.entries) if e and e[0]=='整套替换为…');p.activate(index);drain();assert a.popup and a.popup.heading=='整套替换为';a.popup.close();drain()
    a.more.invoke();drain();p=a.popup;p.win.event_generate('<ButtonPress-1>',x=-5,y=-5,rootx=p.win.winfo_rootx()-5,rooty=p.win.winfo_rooty()-5);drain();assert a.popup is None
    root.destroy()
    print('Custom popups: no native menubar, keyboard navigation, scroll, size and source selection, second-level chooser, outside click: PASS')
