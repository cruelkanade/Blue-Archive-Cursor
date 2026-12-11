#!/usr/bin/env python3
"""KuroCursor 0.5: select a role, click a material, save/apply."""
import base64, io, json, os, shutil, subprocess, sys, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import Image
from cursor_formats import load, nearest, resize_frames
from theme_store import Store, ROLES, ROLE_MAP, atomic_json
from ui import BG, SIDE, PAPER, INK, MUTED, LINE, HOVER, SELECT, ACCENT, ACCENT_ACTIVE, FONT, SMALL, HEAD, TITLE, Pill, Popup, rounded, icon

ROOT=Path(__file__).resolve().parent
SIZES=(16,20,24,28,32,36,40,48,56,64,72,80,96,112,128)
ALL='全部素材'; IMPORTED='我的素材'; EXTRA='原版额外素材'; CURRENT='（当前系统）'
SHORT={'BlueArchive-Regular':'蔚蓝档案 · 普通','BlueArchive-Mini':'蔚蓝档案 · 迷你','BlueArchive-Millennium':'蔚蓝档案 · 千年','BlueArchive-Millennium-Animated':'蔚蓝档案 · 千年动态'}
RESAMPLE=getattr(Image,'Resampling',Image)


def role_label(role):
    return {'diag1':'对角调整 ↘','diag2':'对角调整 ↙'}.get(role,ROLE_MAP[role][0].split(' / ')[0])
def short(theme): return SHORT.get(theme,theme)
def photo(image,limit):
    im=image.copy(); scale=limit/max(im.size)
    im=im.resize(tuple(max(1,round(n*scale)) for n in im.size),RESAMPLE.NEAREST if scale>=1 else RESAMPLE.LANCZOS)
    buf=io.BytesIO(); im.save(buf,format='PNG'); return tk.PhotoImage(data=base64.b64encode(buf.getvalue()).decode('ascii'))

class App:
    def __init__(self,root,store=None):
        self.root=root; self.store=store or Store(); self.role='normal'; self.overrides={}; self.dirty=False
        self.thumbs={}; self.tiles=[]; self.preview_frames=[]; self.preview_index=0; self.job=None; self.catalog_job=None; self.active_name=None
        self.activefile=self.store.config/'active.json'; self.importfile=self.store.config/'materials.json'
        self.root.title('KuroCursor'); root.geometry('1040x740'); root.minsize(780,570); root.configure(bg=BG)
        self.popup=None
        root.option_add('*Font',FONT)
        style=ttk.Style(root); style.theme_use('clam')
        style.configure('.',font=FONT,background=BG,foreground=INK)
        style.configure('Treeview',background=SIDE,fieldbackground=SIDE,rowheight=35,borderwidth=0,relief='flat',padding=3)
        style.map('Treeview',background=[('selected',SELECT)],foreground=[('selected',INK)])
        style.layout('Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
        style.configure('Muted.TLabel',foreground=MUTED,font=SMALL)
        style.configure('TFrame',background=BG)
        style.layout('Vertical.TScrollbar',[('Vertical.Scrollbar.trough',{'sticky':'ns','children':[('Vertical.Scrollbar.thumb',{'expand':1,'sticky':'nswe'})]})])
        style.configure('Vertical.TScrollbar',background='#d5d5d8',troughcolor=BG,borderwidth=0,arrowsize=8,width=8,relief='flat',gripcount=0,bordercolor=BG,lightcolor='#d5d5d8',darkcolor='#d5d5d8')
        style.configure('Side.Vertical.TScrollbar',troughcolor=SIDE,bordercolor=SIDE)
        try: theme,size=self.store.current()
        except Exception: theme,size='Adwaita',32
        self.base=theme; self.size=tk.StringVar(value=str(size)); self.scheme=tk.StringVar(value=CURRENT); self.source=tk.StringVar(value=short('BlueArchive-Millennium'))
        self.size_label=tk.StringVar(value=f'{size} px');self.size.trace_add('write',lambda *_:self.size_label.set(self.size.get()+' px'))
        self.status=tk.StringVar(value='选左侧用途，再点右侧素材。修改只在保存并应用后生效。'); self.preview_text=tk.StringVar(); self.editing=tk.StringVar(value='正在编辑：正常选择')
        self.build(); self.refresh_sources(); self.refresh_schemes()
        try:
            active=json.loads(self.activefile.read_text())
            if active['theme']==theme and active['name'] in self.store.list_schemes() and self.store.list_schemes()[active['name']]['size']==size: self.load_named(active['name'],quiet=True)
        except (OSError,ValueError,KeyError,TypeError): pass
        self.refresh_rows(); self.tree.selection_set('normal'); self.tree.focus('normal'); self.tree.see('normal'); self.show_preview(); self.show_catalog(); root.protocol('WM_DELETE_WINDOW',self.close)

    def build(self):
        root=self.root
        root.columnconfigure(0,weight=1); root.rowconfigure(1,weight=1)
        # ChatGPT-inspired header: no native menubar or native dropdowns.
        header=tk.Frame(root,bg=BG,padx=16,pady=10);header.grid(row=0,column=0,sticky='ew');header.columnconfigure(2,weight=1)
        tk.Label(header,text='KuroCursor',font=TITLE,bg=BG,fg=INK).grid(row=0,column=0,sticky='w',padx=(4,14))
        self.schemebox=Pill(header,variable=self.scheme,arrow=True,width=152,kind='ghost',command=self.open_schemes);self.schemebox.grid(row=0,column=1,sticky='w')
        self.scheme.trace_add('write',lambda *_:self.fit_scheme());self.fit_scheme()
        self.sizebox=Pill(header,variable=self.size_label,arrow=True,width=100,kind='outline',command=self.open_sizes);self.sizebox.grid(row=0,column=3,padx=(8,8))
        self.more=Pill(header,width=38,glyph='more',command=self.open_more);self.more.grid(row=0,column=4)
        tk.Frame(header,height=1,bg=LINE).grid(row=1,column=0,columnspan=5,sticky='ew',pady=(10,0))
        body=tk.Frame(root,bg=BG);body.grid(row=1,column=0,sticky='nsew');body.columnconfigure(1,weight=1);body.rowconfigure(0,weight=1)
        left=tk.Frame(body,bg=SIDE,padx=12,pady=12);left.grid(row=0,column=0,sticky='nsew',padx=(12,0));left.columnconfigure(0,weight=1);left.rowconfigure(1,weight=1)
        tk.Label(left,text='指针用途',font=HEAD,bg=SIDE,fg=INK).grid(row=0,column=0,columnspan=2,sticky='w',padx=5,pady=(0,8))
        self.tree=ttk.Treeview(left,show='tree',selectmode='browse',height=10);self.tree.column('#0',width=202,minwidth=170,stretch=True);self.tree.grid(row=1,column=0,sticky='nsew')
        sc=ttk.Scrollbar(left,orient='vertical',style='Side.Vertical.TScrollbar',command=self.tree.yview);sc.grid(row=1,column=1,sticky='ns');self.tree.configure(yscrollcommand=sc.set);self.tree.bind('<<TreeviewSelect>>',self.select_role)
        tk.Label(left,text='实际尺寸预览',font=SMALL,bg=SIDE,fg=MUTED).grid(row=2,column=0,columnspan=2,sticky='w',padx=5,pady=(14,6))
        self.preview=tk.Canvas(left,width=205,height=150,bg=SIDE,highlightthickness=0,bd=0);self.preview.grid(row=3,column=0,columnspan=2,sticky='ew');self.preview.bind('<Configure>',lambda e:self.draw_preview())
        tk.Label(left,textvariable=self.preview_text,font=SMALL,bg=SIDE,fg=MUTED,justify='left',wraplength=212).grid(row=4,column=0,columnspan=2,sticky='w',padx=5,pady=(8,0))
        right=tk.Frame(body,bg=BG,padx=20,pady=12);right.grid(row=0,column=1,sticky='nsew');right.columnconfigure(0,weight=1);right.rowconfigure(2,weight=1)
        top=tk.Frame(right,bg=BG);top.grid(row=0,column=0,columnspan=2,sticky='ew',pady=(0,6));top.columnconfigure(1,weight=1)
        tk.Label(top,text='素材库',font=HEAD,bg=BG,fg=INK).grid(row=0,column=0,padx=(0,12),sticky='w')
        self.sourcebox=Pill(top,variable=self.source,arrow=True,width=220,kind='outline',command=self.open_sources);self.sourcebox.grid(row=0,column=1,sticky='ew')
        self.import_button=Pill(top,text='导入素材',glyph='plus',width=122,kind='outline',command=self.import_files);self.import_button.grid(row=0,column=2,padx=(10,0))
        tk.Label(right,textvariable=self.editing,font=SMALL,bg=BG,fg=MUTED).grid(row=1,column=0,columnspan=2,sticky='w',pady=(4,10))
        self.gridcanvas=tk.Canvas(right,bg=BG,highlightthickness=0,bd=0);self.gridcanvas.grid(row=2,column=0,sticky='nsew');gs=ttk.Scrollbar(right,orient='vertical',command=self.gridcanvas.yview);gs.grid(row=2,column=1,sticky='ns');self.gridcanvas.configure(yscrollcommand=gs.set)
        self.grid=tk.Frame(self.gridcanvas,bg=BG,padx=0,pady=0);self.gridwindow=self.gridcanvas.create_window(0,0,window=self.grid,anchor='nw');self.grid.bind('<Configure>',lambda e:self.gridcanvas.configure(scrollregion=self.gridcanvas.bbox('all')));self.gridcanvas.bind('<Configure>',self.resize_catalog)
        for w in (self.gridcanvas,self.grid):
            w.bind('<Button-4>',self.scroll);w.bind('<Button-5>',self.scroll);w.bind('<MouseWheel>',self.scroll)
        foot=tk.Frame(root,bg=BG,padx=20,pady=12);foot.grid(row=2,column=0,sticky='ew');foot.columnconfigure(0,weight=1)
        tk.Frame(foot,height=1,bg=LINE).grid(row=0,column=0,columnspan=2,sticky='ew',pady=(0,12))
        self.status_label=tk.Label(foot,textvariable=self.status,font=SMALL,bg=BG,fg=MUTED,wraplength=560,justify='left');self.status_label.grid(row=1,column=0,sticky='w',padx=(0,12))
        self.save_button=Pill(foot,text='保存并应用',width=132,height=40,kind='primary',command=self.apply);self.save_button.grid(row=1,column=1,sticky='e')
        root.bind('<Control-s>',lambda e:self.apply())
        root.bind('<Configure>',self.on_root_configure,add='+')
    def fit_scheme(self):
        import tkinter.font as tkfont
        width=tkfont.Font(root=self.root,font=FONT).measure(self.scheme.get())+38
        self.schemebox.configure(width=min(260,max(126,width)))
    def on_root_configure(self,event):
        if event.widget==self.root and self.popup and self.popup.anchor.winfo_exists():
            self.popup.close(restore=False)
        if event.widget==self.root and hasattr(self,'status_label'):
            self.status_label.configure(wraplength=max(260,event.width-190))
    def show_popup(self,anchor,entries,width=254,align='left',heading=None):
        if self.popup:
            previous=self.popup.anchor;self.popup.close()
            if previous==anchor:return
        self.popup=Popup(self.root,anchor,entries,width,align,heading,lambda:setattr(self,'popup',None))
    def open_schemes(self):
        entries=[('当前系统',lambda:self.pick_scheme(CURRENT),None,self.scheme.get()==CURRENT)]
        entries.extend((name,lambda name=name:self.pick_scheme(name),None,self.scheme.get()==name) for name in self.scheme_values if name!=CURRENT)
        entries += [None,('另存为新方案',lambda:self.apply(True),'save',False),('整套替换为…',self.open_bases,'layers',False),('删除当前保存方案',self.delete_scheme,'trash',False)]
        self.show_popup(self.schemebox,entries,width=276,heading='选择方案')
    def pick_scheme(self,name):
        if self.scheme.get()!=name:self.scheme.set(name);self.switch_scheme()
    def open_bases(self):
        self.show_popup(self.schemebox,[(short(t),lambda t=t:self.change_base(t),None,t==self.base) for t in self.theme_names],width=280,heading='整套替换为')
    def open_sizes(self):
        self.show_popup(self.sizebox,[(f'{n} px',lambda n=n:self.pick_size(n),None,str(n)==self.size.get()) for n in SIZES],width=148,align='right',heading='实际像素尺寸')
    def pick_size(self,n):
        if self.size.get()!=str(n):self.size.set(str(n));self.change_size()
    def open_sources(self):
        self.show_popup(self.sourcebox,[(s,lambda s=s:self.pick_source(s),None,s==self.source.get()) for s in self.source_values],width=min(380,max(240,self.sourcebox.winfo_width())),heading='选择素材来源')
    def pick_source(self,s):
        if self.source.get()!=s:self.source.set(s);self.show_catalog()
    def open_more(self):
        self.show_popup(self.more,[('刷新素材库',self.refresh_all,'refresh',False),('浏览器兼容性检查',self.diagnose,'browser',False),('同步 Snap 浏览器…',self.snap_help,'terminal',False),None,('恢复当前用途',self.reset_role,'reset',False),('恢复 GNOME 默认…',lambda:self.restore(False),'reset',False),('恢复首次应用前设置…',lambda:self.restore(True),'reset',False),None,('关于 KuroCursor',self.about,'info',False)],width=272,align='right')
    def about(self):
        messagebox.showinfo('KuroCursor','KuroCursor v0.5.0\nUbuntu / GNOME X11\n自定义静态与动态鼠标指针。',parent=self.root)

    def error(self,e): self.status.set(str(e)); messagebox.showerror('KuroCursor',str(e),parent=self.root)
    def paths(self):
        # Built-ins are also available directly if the user deleted an installed copy.
        if ROOT/'examples/themes' not in self.store.roots: self.store.roots.append(ROOT/'examples/themes')
    def refresh_sources(self):
        self.paths(); self.theme_names=[t for t in self.store.themes() if not t.startswith('KuroCursor-') and t!='default']
        self.sources={short(t):t for t in self.theme_names};self.source_values=[ALL,*self.sources]
        if (ROOT/'examples/windows').is_dir(): self.source_values.append(EXTRA)
        self.source_values.append(IMPORTED)
        if self.source.get() not in self.source_values: self.source.set(short(self.base) if short(self.base) in self.sources else ALL)
    def refresh_all(self): self.thumbs.clear(); self.refresh_sources(); self.refresh_rows(); self.show_catalog(); self.show_preview()
    def refresh_schemes(self): self.scheme_values=[CURRENT,*sorted(self.store.list_schemes(),key=str.casefold)]
    def current_path(self,role):
        info=self.overrides.get(role)
        return self.store.asset_path(info['asset']) if info else self.store.resolve(self.base,role)
    def thumbnail(self,p,limit):
        key=(str(p),int(self.size.get()),limit)
        if key not in self.thumbs:
            _,frames=load(p); group=nearest(frames,int(self.size.get())); self.thumbs[key]=(photo(group[0].image,limit),len(group)>1)
        return self.thumbs[key]
    def refresh_rows(self):
        for role,_,_ in ROLES:
            image=''
            try:
                p=self.current_path(role)
                if p: image=self.thumbnail(p,29)[0]
            except (ValueError,OSError):pass
            text='  '+role_label(role)
            if self.tree.exists(role):self.tree.item(role,text=text,image=image)
            else:self.tree.insert('','end',iid=role,text=text,image=image)
    def select_role(self,event=None):
        selection=self.tree.selection()
        if selection:self.role=selection[0]; self.tree.see(self.role); self.editing.set('正在编辑：'+role_label(self.role)+'  |  点击素材直接替换'); self.show_preview(); self.highlight_tiles()
    def change_size(self,event=None): self.dirty=True; self.refresh_rows(); self.show_preview(); self.show_catalog()
    def change_base(self,theme):
        if self.overrides and not messagebox.askyesno('整套替换','将所有指针换成 '+short(theme)+'？',parent=self.root):return
        self.base=theme; self.overrides={}; self.dirty=True; self.refresh_rows(); self.show_preview(); self.highlight_tiles(); self.status.set('整套已替换，可继续混搭。')
    def reset_role(self): self.overrides.pop(self.role,None); self.dirty=True; self.refresh_rows(); self.show_preview(); self.highlight_tiles()
    def choose(self,path,label):
        try:
            key,_=self.store.import_asset(path); self.overrides[self.role]={'asset':key,'label':label}; self.dirty=True; self.refresh_rows(); self.show_preview(); self.highlight_tiles(); self.status.set(role_label(self.role)+' 已替换；可以继续选择其他用途。')
        except Exception as e:self.error(e)
    def imports(self):
        if not self.importfile.exists():return {}
        obj=json.loads(self.importfile.read_text(encoding='utf-8')); return obj if isinstance(obj,dict) else {}
    def import_files(self):
        paths=filedialog.askopenfilenames(parent=self.root,title='导入一个或多个鼠标素材',filetypes=[('Windows 光标','*.cur *.ani *.ico'),('全部文件 / Xcursor','*')]);
        if not paths:return
        try:
            items=self.imports(); errors=[]
            for path in paths:
                try:key,_=self.store.import_asset(path); items[key]=Path(path).name
                except (ValueError,OSError) as e:errors.append(Path(path).name+': '+str(e))
            atomic_json(self.importfile,items); self.source.set(IMPORTED); self.show_catalog(); self.status.set('素材已导入，点击图片即可替换。')
            if errors:messagebox.showwarning('部分素材未导入','\n'.join(errors[:8]),parent=self.root)
        except Exception as e:self.error(e)
    def theme_entries(self,theme):
        # List real roles, not duplicated X11 hashed aliases. Extra original Windows variants are separate.
        entries=[]; seen=set()
        import hashlib
        for role,_,aliases in ROLES:
            p=next((x for a in aliases.split() if (x:=self.store.raw_cursor(theme,a)) is not None),None)
            if not p:continue
            try:key=hashlib.sha256(p.read_bytes()).digest()
            except OSError:continue
            if key in seen:continue
            seen.add(key); entries.append((p,role_label(role),short(theme)))
        # Additional unique assets of third-party themes, excluding duplicate aliases.
        if theme not in SHORT:
            for name in self.store.cursor_files(theme):
                p=self.store.raw_cursor(theme,name)
                try:key=hashlib.sha256(p.read_bytes()).digest() if p and p.stat().st_size<=64*1024*1024 else None
                except OSError:continue
                if key is not None and key not in seen:seen.add(key); entries.append((p,name,short(theme)))
        return entries
    def catalog_entries(self):
        source=self.source.get(); entries=[]
        if source==ALL:
            for theme in self.theme_names:entries.extend(self.theme_entries(theme))
        elif source in self.sources:entries=self.theme_entries(self.sources[source])
        if source in (ALL,EXTRA):
            base=ROOT/'examples/windows'
            for p in sorted(base.rglob('*')):
                if p.suffix.lower() not in ('.cur','.ani','.ico'):continue
                if not any(x in ('Optional','Experimental') for x in p.relative_to(base).parts):continue
                entries.append((p,p.stem,'原版额外素材'))
        if source in (ALL,IMPORTED):
            for key,name in self.imports().items():
                try:entries.append((self.store.asset_path(key),name,IMPORTED))
                except ValueError:pass
        return entries
    def resize_catalog(self,event):
        self.gridcanvas.itemconfigure(self.gridwindow,width=event.width); cols=max(2,(event.width-4)//124)
        if getattr(self,'cols',None)!=cols:
            self.cols=cols; self.layout_tiles()
    def layout_tiles(self):
        cols=getattr(self,'cols',4)
        for i,t in enumerate(self.tiles):t[0].grid(row=i//cols,column=i%cols,sticky='nsew',padx=4,pady=4)
        for c in range(max(12,cols)):self.grid.columnconfigure(c,weight=1 if c<cols else 0,uniform='tiles' if c<cols else '')
    def show_catalog(self):
        if self.catalog_job:self.root.after_cancel(self.catalog_job); self.catalog_job=None
        for child in self.grid.winfo_children():child.destroy()
        self.tiles=[]; self.gridcanvas.yview_moveto(0)
        try:entries=self.catalog_entries()
        except Exception as e:self.error(e);return
        if not entries:tk.Label(self.grid,text='没有素材，请导入文件。',bg=BG,fg=MUTED,pady=24).grid(row=0,column=0);return
        def batch(start=0):
            self.catalog_job=None
            for p,label,group in entries[start:start+12]:
                try:im,anim=self.thumbnail(p,44)
                except (OSError,ValueError):continue
                tile=tk.Canvas(self.grid,bg=BG,height=118 if self.source.get()==ALL else 100,width=116,bd=0,highlightthickness=0,cursor='hand2',takefocus=1)
                tile.image=im;tile.label=label;tile.group=group;tile.anim=anim;tile.selected=False;tile.hover=False;tile.focused=False;tile.show_group=self.source.get()==ALL
                tile.bind('<Configure>',lambda e,t=tile:self.draw_tile(t));tile.bind('<Enter>',lambda e,t=tile:self.tile_state(t,'hover',True));tile.bind('<Leave>',lambda e,t=tile:self.tile_state(t,'hover',False))
                tile.bind('<FocusIn>',lambda e,t=tile:self.tile_state(t,'focused',True));tile.bind('<FocusOut>',lambda e,t=tile:self.tile_state(t,'focused',False))
                for event in ('<Button-1>','<Return>','<space>'):
                    tile.bind(event,lambda e,p=p,label=label,group=group,t=tile:(t.focus_set(),self.choose(p,group+' / '+label)))
                tile.bind('<Button-4>',self.scroll);tile.bind('<Button-5>',self.scroll);tile.bind('<MouseWheel>',self.scroll)
                self.tiles.append((tile,p,group+' / '+label))
            self.layout_tiles(); self.highlight_tiles()
            if start+12<len(entries):self.catalog_job=self.root.after(5,lambda:batch(start+12))
        batch()
    def scroll(self,event): self.gridcanvas.yview_scroll(-2 if getattr(event,'num',0)==4 or getattr(event,'delta',0)>0 else 2,'units'); return 'break'
    def highlight_tiles(self):
        label=self.overrides.get(self.role,{}).get('label','')
        try:current=self.current_path(self.role)
        except (ValueError,OSError):current=None
        for tile,p,name in self.tiles:
            selected=(label==name) or (not label and current is not None and current==p)
            tile.selected=selected;self.draw_tile(tile)
    def tile_state(self,tile,key,value):
        setattr(tile,key,value);self.draw_tile(tile)
    def draw_tile(self,tile):
        tile.delete('all');w=max(100,tile.winfo_width());h=int(tile.cget('height'));selected=tile.selected
        rounded(tile,1,1,w-1,h-1,12,SELECT if selected else (HOVER if tile.hover else PAPER),ACCENT if selected or tile.focused else LINE)
        tile.create_image(w/2,36,image=tile.image)
        text=tile.label+(' · 动' if tile.anim else '')
        tile.create_text(w/2,76,text=text,font=SMALL,fill=INK,width=w-14,justify='center')
        if tile.show_group:tile.create_text(w/2,102,text=tile.group,font=('Noto Sans CJK SC',-10),fill=MUTED,width=w-14,justify='center')
        if selected:
            tile.create_oval(w-25,8,w-9,24,fill=ACCENT,outline='');icon(tile,'check',w-17,16,PAPER)
    def show_preview(self):
        if self.job:self.root.after_cancel(self.job); self.job=None
        self.preview_frames=[]; self.preview_index=0
        try:
            p=self.current_path(self.role)
            if p:
                _,frames=load(p); self.preview_frames=resize_frames(frames,int(self.size.get())); self.preview_text.set(role_label(self.role)+' · '+('动画' if len(self.preview_frames)>1 else '静态')+' · '+self.size.get()+' px\n'+self.overrides.get(self.role,{}).get('label',short(self.base)))
            else:self.preview_text.set(role_label(self.role)+' · 系统默认')
        except Exception:self.preview_text.set('暂无预览')
        self.draw_preview(); self.animate()
    def draw_preview(self):
        self.preview.delete('all')
        w=max(100,self.preview.winfo_width());h=max(80,self.preview.winfo_height());rounded(self.preview,1,1,w-1,h-1,12,PAPER,LINE)
        if not self.preview_frames:return
        f=self.preview_frames[self.preview_index]; self.preview_photo=photo(f.image,max(f.image.size)); self.preview.create_image(w//2,h//2,image=self.preview_photo)
    def animate(self):
        if len(self.preview_frames)>1:self.job=self.root.after(max(10,self.preview_frames[self.preview_index].delay or 100),self.next_frame)
    def next_frame(self): self.job=None; self.preview_index=(self.preview_index+1)%len(self.preview_frames); self.draw_preview(); self.animate()
    def switch_scheme(self,event=None):
        target=self.scheme.get()
        if self.dirty and not messagebox.askyesno('未保存修改','放弃未保存的修改？',parent=self.root):self.scheme.set(self.active_name or CURRENT);return
        try:
            if target==CURRENT:
                self.base,size=self.store.current(); self.size.set(str(size)); self.overrides={}; self.active_name=None; self.dirty=False
                self.refresh_rows(); self.show_preview(); self.show_catalog()
            else:self.load_named(target)
        except Exception as e:self.error(e); self.scheme.set(self.active_name or CURRENT)
    def load_named(self,name,quiet=False):
        s=self.store.list_schemes()[name]
        for info in s['overrides'].values():self.store.asset_path(info['asset'])
        self.base=s['base']; self.size.set(str(s['size'])); self.overrides=s['overrides']; self.scheme.set(name); self.active_name=name; self.dirty=False
        if not quiet:self.refresh_rows(); self.show_preview(); self.show_catalog(); self.status.set('已载入方案；保存并应用后生效。')
    def apply(self,save_as=False):
        try:
            name=self.active_name
            if save_as or not name:
                name=simpledialog.askstring('保存方案','方案名称：',initialvalue=(name+' 副本') if name else '我的方案',parent=self.root)
                if not name or not name.strip():return
                name=name.strip()
                if name in self.store.list_schemes() and not messagebox.askyesno('覆盖方案','覆盖 '+name+'？',parent=self.root):return
            size=int(self.size.get()); theme=self.store.compose(name,self.base,size,self.overrides); self.store.apply_settings(theme,size)
            atomic_json(self.activefile,{'name':name,'theme':theme}); self.active_name=name; self.scheme.set(name); self.dirty=False; self.refresh_schemes(); self.status.set('已保存并应用 '+name+'。已打开的应用可能需要重启。'+(' Firefox Snap：请同步主题（右上角 ⋯）。' if Path('/snap/firefox/current').exists() else ''))
        except Exception as e:self.error(e)
    def delete_scheme(self):
        name=self.active_name
        if name and messagebox.askyesno('删除方案','删除保存的方案？不会删除素材和当前系统主题。',parent=self.root):self.store.delete(name); self.active_name=None; self.scheme.set(CURRENT); self.refresh_schemes(); self.dirty=True
    def restore(self,original):
        if not messagebox.askyesno('恢复设置','恢复系统鼠标设置？保存的方案不会删除。',parent=self.root):return
        try:theme,size=self.store.restore(original); self.status.set('系统已恢复：'+theme+'。编辑方案保持不变。')
        except Exception as e:self.error(e)
    def snap_help(self):
        cmd='~/.local/bin/kurocursor snap sync'
        if self.dirty:
            messagebox.showinfo('同步浏览器','请先保存并应用当前方案，再同步浏览器。',parent=self.root); return
        if not messagebox.askokcancel('同步浏览器','请先完全退出 Firefox / Chromium。同步将在终端中执行，可能需要 sudo 确认。',parent=self.root):return
        script='"$1" "$2" sync; rc=$?; printf "\\nExit status: %s\\n" "$rc"; read -r -p "Press Enter to close... " _; exit "$rc"'
        args=['/bin/bash','-c',script,'kurocursor-sync',sys.executable,str(ROOT/'snap_bridge.py')]
        for terminal,sep in [('gnome-terminal','--'),('x-terminal-emulator','-e')]:
            exe=shutil.which(terminal)
            if exe:
                try:subprocess.Popen([exe,sep,*args],start_new_session=True); return
                except OSError:pass
        self.root.clipboard_clear(); self.root.clipboard_append(cmd); self.root.update()
        messagebox.showinfo('同步浏览器','未找到终端程序。请在终端运行（已复制）：\n\n'+cmd,parent=self.root)
    def diagnose(self):
        try:theme,size=self.store.current(); root=self.store.theme_dir(theme); missing=[r for r in ('normal','link','text','wait','progress') if not self.store.resolve(theme,r)]
        except Exception as e:self.error(e);return
        msg=f'当前主题：{theme}\n尺寸：{size}px\n目录：{root}\n常见网页指针：'+('缺少 '+', '.join(missing) if missing else '可读取')
        if Path('/snap/firefox/current').exists():msg+='\n\n检测到 Firefox Snap。普通主题目录无法保证被沙盒读取。请使用⋯ → 同步 Snap 浏览器，或使用 Mozilla 官方 DEB 版。'
        else:msg+='\n\n未发现标准 Firefox Snap 路径。请先完全退出浏览器再启动；网页也可能通过 CSS 指定自己的光标。'
        messagebox.showinfo('浏览器兼容性检查',msg,parent=self.root)
    def close(self):
        if self.dirty and not messagebox.askyesno('未保存修改','退出并放弃未保存修改？',parent=self.root):return
        if self.popup:self.popup.close(restore=False)
        if self.job:self.root.after_cancel(self.job)
        if self.catalog_job:self.root.after_cancel(self.catalog_job)
        self.root.destroy()

if __name__=='__main__':
    root=tk.Tk(); App(root); root.mainloop()
