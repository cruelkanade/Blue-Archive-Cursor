"""User-level theme composition and GNOME settings."""
from pathlib import Path
import configparser, hashlib, json, os, re, shutil, subprocess, tempfile, time
from cursor_formats import load, safe_read, resize_frames, encode_xcursor

# Primary name followed by X11, CSS, Qt and historical hashed aliases.
ROLES = [
 ('normal','正常选择 / Normal','left_ptr default arrow left-arrow top_left_arrow top_left_arrow_cursor'),
 ('help','帮助选择 / Help','help left_ptr_help question_arrow whats_this d9ce0ab605698f320427677b458ad60b'),
 ('progress','后台运行 / Progress','progress left_ptr_watch half-busy 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599'),
 ('wait','忙碌 / Busy','wait watch busy'),
 ('cross','精确选择 / Precision','crosshair cross cell cross_reverse diamond_cross tcross plus'),
 ('text','文本选择 / Text','text xterm I-beam ibeam vertical-text vertical_text'),
 ('pen','手写 / Pen','pencil pen draft_large draft_small'),
 ('blocked','不可用 / Unavailable','not-allowed forbidden crossed_circle no-drop dnd-none no_drop'),
 ('vertical','垂直调整 / Resize NS','ns-resize n-resize s-resize top_side bottom_side sb_v_double_arrow v_double_arrow row-resize size_ver split_v 00008160000006810000408080010102 028006030e0e7ebffc7f7070c0600140'),
 ('horizontal','水平调整 / Resize EW','ew-resize e-resize w-resize left_side right_side sb_h_double_arrow h_double_arrow col-resize size_hor split_h 00008160000006810000408080010103 14fef782d02440884392942c11205230'),
 ('diag1','对角调整 / Resize NW-SE','nwse-resize nw-resize se-resize top_left_corner bottom_right_corner bd_double_arrow size_fdiag c7088f0f3e6c8088236ef8e1e3e70000'),
 ('diag2','对角调整 / Resize NE-SW','nesw-resize ne-resize sw-resize top_right_corner bottom_left_corner fd_double_arrow size_bdiag fcf1c3c7cd4491d801f1e1c78f100000'),
 ('move','移动 / Move','move all-scroll all-resize fleur dnd-move size-all size_all size_move'),
 ('up','候选选择 / Alternate','up-arrow center_ptr right_ptr sb_up_arrow'),
 ('link','链接选择 / Link','pointer hand hand1 hand2 pointing_hand pointing-hand pointinghand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106'),
 ('grab','抓取 / Grab','grab openhand open-hand open_hand 5aca4d189052212118709018842178c0'),
 ('grabbing','抓取中 / Grabbing','grabbing closedhand closed-hand closed_hand 208530c400c041818281048008011002'),
 ('copy','复制 / Copy','copy dnd-copy 1081e37283d90000800003c07f3ef6bf'),
 ('alias','快捷方式 / Alias','alias dnd-link 6407b0e94181790501fd1e167b474872'),
 ('zoom-in','放大 / Zoom in','zoom-in'),
 ('zoom-out','缩小 / Zoom out','zoom-out'),
 ('menu','上下文菜单 / Context menu','context-menu context_menu'),
]
ROLE_MAP={key:(label,aliases.split()) for key,label,aliases in ROLES}
KEY='org.gnome.desktop.interface'
SAFE=re.compile(r'^[A-Za-z0-9_.+-]+$')


def atomic_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='.tmp-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(obj,f,ensure_ascii=False,indent=2); f.write('\n')
        os.replace(temp,path)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def safe_name(s):
    return isinstance(s,str) and bool(SAFE.fullmatch(s)) and s not in ('.','..')


class Store:
    def __init__(self,home=None,config=None,roots=None):
        self.home=Path(home or Path.home())
        self.config=Path(config or Path(os.environ.get('XDG_CONFIG_HOME',self.home/'.config'))/'kurocursor')
        self.dest=self.home/'.icons'
        self.modern_dest=Path(os.environ.get('XDG_DATA_HOME',self.home/'.local/share') if home is None else self.home/'.local/share')/'icons'
        self.assets=self.config/'assets'
        self.schemes=self.config/'schemes.json'
        self.backup=self.config/'original-settings.json'
        if roots is None:
            datahome=Path(os.environ.get('XDG_DATA_HOME',self.home/'.local/share'))
            data_dirs=os.environ.get('XDG_DATA_DIRS','/usr/local/share:/usr/share').split(':')
            roots=[self.dest,datahome/'icons',*(Path(p)/'icons' for p in data_dirs if p)]
            roots += [Path(os.path.expandvars(os.path.expanduser(p))) for p in os.environ.get('XCURSOR_PATH','').split(':') if p]
        self.roots=list(dict.fromkeys(Path(p) for p in roots))

    def themes(self):
        names=set()
        for root in self.roots:
            if root.is_dir():
                for p in root.iterdir():
                    if safe_name(p.name) and (p/'cursors').is_dir(): names.add(p.name)
        return sorted(names,key=str.casefold)

    def theme_dir(self,name):
        if not safe_name(name): return None
        for root in self.roots:
            p=root/name
            if (p/'cursors').is_dir() or (p/'index.theme').is_file(): return p
        return None

    def inherited(self,theme):
        p=self.theme_dir(theme)
        if not p: return []
        c=configparser.ConfigParser(interpolation=None,strict=False)
        try:
            c.read(p/'index.theme',encoding='utf-8')
            return [x.strip() for x in re.split('[,;]',c.get('Icon Theme','Inherits',fallback='')) if safe_name(x.strip())]
        except (OSError,ValueError,configparser.Error): return []

    def resolve(self,theme,role):
        aliases=ROLE_MAP[role][1]; seen=set()
        def visit(name):
            if name in seen: return None
            seen.add(name)
            if not safe_name(name): return None
            for root in self.roots:
                for alias in aliases:
                    p=root/name/'cursors'/alias
                    if p.is_file(): return p
            for parent in self.inherited(name):
                p=visit(parent)
                if p: return p
            return None
        return visit(theme) or visit('Adwaita') or visit('default')

    def cursor_files(self,theme):
        p=self.theme_dir(theme)
        return sorted(f.name for f in (p/'cursors').iterdir() if f.is_file() and safe_name(f.name)) if p and (p/'cursors').is_dir() else []

    def raw_cursor(self,theme,name):
        if not safe_name(theme) or not safe_name(name): return None
        for root in self.roots:
            p=root/theme/'cursors'/name
            if p.is_file(): return p
        return None

    def import_asset(self,path):
        data,frames=load(path)
        key=hashlib.sha256(data).hexdigest()
        self.assets.mkdir(parents=True,exist_ok=True)
        dest=self.assets/key
        if not dest.exists():
            fd,tmp=tempfile.mkstemp(dir=self.assets)
            try:
                with os.fdopen(fd,'wb') as f: f.write(data)
                os.replace(tmp,dest)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
        return key,frames

    def asset_path(self,key):
        if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{64}',key): raise ValueError('Invalid asset ID')
        p=self.assets/key
        if not p.is_file(): raise ValueError('Cursor asset missing: '+key[:12])
        return p

    def list_schemes(self):
        if not self.schemes.exists(): return {}
        obj=json.loads(self.schemes.read_text(encoding='utf-8'))
        if not isinstance(obj,dict): raise ValueError('Invalid schemes file')
        return obj

    def save(self,name,base,size,overrides):
        if not name.strip() or len(name)>80 or '\n' in name or '\r' in name: raise ValueError('Enter a scheme name (1–80 characters)')
        if not safe_name(base): raise ValueError('Invalid base theme')
        if not 16<=int(size)<=128: raise ValueError('Invalid cursor size')
        for role,info in overrides.items():
            if role not in ROLE_MAP: raise ValueError('Unknown cursor role')
            self.asset_path(info['asset'])
        schemes=self.list_schemes(); schemes[name]={'base':base,'size':int(size),'overrides':overrides}
        atomic_json(self.schemes,schemes)

    def delete(self,name):
        schemes=self.list_schemes(); schemes.pop(name,None); atomic_json(self.schemes,schemes)

    def _complete_sources(self,base,overrides):
        # Explicitly materialize all known roles, rather than relying on client inheritance.
        paths={}
        for role,_,aliases in ROLES:
            source=self.asset_path(overrides[role]['asset']) if role in overrides else self.resolve(base,role)
            if source:
                for alias in aliases.split():paths[alias]=source
        # Keep extra cursor names from the base and its parents (e.g. toolkit-specific hashes).
        seen=set()
        def visit(theme):
            if theme in seen or not safe_name(theme):return
            seen.add(theme)
            for name in self.cursor_files(theme):
                p=self.raw_cursor(theme,name)
                if p:paths.setdefault(name,p)
            for parent in self.inherited(theme):visit(parent)
        visit(base); visit('Adwaita'); visit('default')
        return paths

    def _publish(self,target,root):
        root.mkdir(parents=True,exist_ok=True)
        dest=root/target.name
        if dest.exists() or dest.is_symlink():
            if dest.resolve()==target.resolve():return
            if not (dest/'.kurocursor-generated').is_file():raise ValueError('Theme name conflicts with unmanaged theme: '+str(dest))
            return
        tmp=Path(tempfile.mkdtemp(prefix='.kurocursor-',dir=root))
        try:
            shutil.copytree(target,tmp,dirs_exist_ok=True,symlinks=True)
            tmp.rename(dest)
        finally:
            if tmp.exists():shutil.rmtree(tmp)

    def compose(self,name,base,size,overrides):
        # A complete immutable theme avoids missing aliases and many client-side cache issues.
        size=int(size)
        if not 16<=size<=128:raise ValueError('Invalid cursor size')
        paths=self._complete_sources(base,overrides)
        if 'left_ptr' not in paths or 'default' not in paths:raise ValueError('Base theme has no normal pointer')
        slug=re.sub('[^A-Za-z0-9_-]+','-',name).strip('-')[:32] or 'custom'
        hashes={}; by_alias={}
        for alias,source in sorted(paths.items()):
            p=source.resolve()
            if p not in hashes:hashes[p]=hashlib.sha256(safe_read(p)).hexdigest()
            by_alias[alias]=hashes[p]
        payload=json.dumps({'format':3,'base':base,'size':size,'aliases':by_alias},sort_keys=True).encode()
        theme='KuroCursor-'+slug+'-'+hashlib.sha256(payload).hexdigest()[:10]
        self.dest.mkdir(parents=True,exist_ok=True); target=self.dest/theme
        if target.exists() or target.is_symlink():
            if not (target/'.kurocursor-generated').is_file():raise ValueError('Theme name conflicts with unmanaged theme')
        else:
            tmp=Path(tempfile.mkdtemp(prefix='.kurocursor-',dir=self.dest))
            try:
                cursors=tmp/'cursors'; cursors.mkdir(); first={}
                for alias,source in sorted(paths.items()):
                    digest=by_alias[alias]
                    if digest in first:(cursors/alias).symlink_to(first[digest])
                    else:
                        _,frames=load(source)
                        (cursors/alias).write_bytes(encode_xcursor(resize_frames(frames,size)))
                        first[digest]=alias
                (tmp/'index.theme').write_text('[Icon Theme]\nName='+theme+'\nComment=Generated by KuroCursor 0.3\nInherits=Adwaita\n',encoding='utf-8')
                (tmp/'.kurocursor-generated').write_text('3\n')
                tmp.rename(target)
            finally:
                if tmp.exists():shutil.rmtree(tmp)
        # Real files (and internal relative aliases) at both standard user-level search paths.
        # No privileged writes or sandbox permission modifications.
        if self.modern_dest.resolve()!=self.dest.resolve():self._publish(target,self.modern_dest)
        self.save(name,base,size,overrides)
        return theme

    def gsettings(self,*args):
        proc=subprocess.run(['gsettings',*args],capture_output=True,text=True,timeout=10)
        if proc.returncode: raise RuntimeError(proc.stderr.strip() or 'gsettings failed')
        return proc.stdout.strip()

    def current(self):
        theme=self.gsettings('get',KEY,'cursor-theme').strip("'\"")
        size=int(self.gsettings('get',KEY,'cursor-size'))
        return theme,size

    def apply_settings(self,theme,size):
        old_theme,old_size=self.current()
        if not self.backup.exists(): atomic_json(self.backup,{'theme':old_theme,'size':old_size})
        try:
            self.gsettings('set',KEY,'cursor-theme',theme)
            self.gsettings('set',KEY,'cursor-size',str(size))
            if self.current()!=(theme,int(size)): raise RuntimeError('GNOME settings did not persist')
        except Exception:
            self.gsettings('set',KEY,'cursor-theme',old_theme)
            self.gsettings('set',KEY,'cursor-size',str(old_size))
            raise

    def restore(self,original=False):
        if original:
            if not self.backup.exists(): raise ValueError('No previous settings have been saved')
            old=json.loads(self.backup.read_text()); self.apply_settings(old['theme'],old['size'])
        else:
            self.gsettings('reset',KEY,'cursor-theme'); self.gsettings('reset',KEY,'cursor-size')
        return self.current()
