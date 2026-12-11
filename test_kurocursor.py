#!/usr/bin/env python3
import ctypes as C, os, struct, tempfile, unittest
from pathlib import Path
from cursor_formats import load, read_xcursor, encode_xcursor, nearest, Frame, resize_frames
from theme_store import Store, ROLE_MAP, ROLES
from snap_bridge import stage_theme, browser_plugs
from unittest.mock import patch
from subprocess import CompletedProcess
from PIL import Image
from test_fixtures import THEMES, WINDOWS

ROOT=Path(__file__).resolve().parent

class FormatTests(unittest.TestCase):
    def test_windows_assets(self):
        files=[p for p in (WINDOWS).rglob('*') if p.suffix.lower() in ('.cur','.ani','.ico')]
        self.assertEqual(len(files),5)
        for p in files:
            with self.subTest(p=p.name):
                data,frames=load(p); out=read_xcursor(data)
                expected=sorted(frames,key=lambda f:f.size)
                self.assertEqual([(f.size,f.x,f.y,f.delay,f.image.size) for f in expected],[(f.size,f.x,f.y,f.delay,f.image.size) for f in out])
                self.assertEqual(encode_xcursor(out),data)
                if p.suffix=='.ani':self.assertGreater(len(nearest(out,32)),1)

    def test_generated_themes(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(home=d,config=Path(d)/'cfg',roots=[THEMES])
            self.assertEqual(len(s.themes()),4)
            for theme in s.themes():
                for role,_,_ in ROLES[:15]:
                    p=s.resolve(theme,role); self.assertIsNotNone(p,(theme,role)); raw,frames=load(p); self.assertTrue(frames)
                raw,frames=load(s.resolve(theme,'normal'))
                self.assertEqual(sorted({f.size for f in frames}),[32,48,64] if 'Multi' in theme else [32])
                self.assertEqual(len(nearest(frames,32))>1,theme.endswith('Animated'))

    def test_real_resize(self):
        for theme in ('Demo-Regular','Demo-Mini','Demo-Multi-Animated'):
            s=Store(roots=[THEMES]); fs=load(s.resolve(theme,'normal'))[1]
            for size in (24,48,64,96,128):
                out=resize_frames(fs,size)
                self.assertEqual({f.size for f in out},{size})
                self.assertEqual({max(f.image.size) for f in out},{size})
                native=next((n for n in sorted({f.size for f in fs}) if n>=size),max(f.size for f in fs))
                original=[f for f in fs if f.size==native]
                self.assertEqual([f.delay for f in out],[f.delay for f in original])
                for f,old in zip(out,original):
                    self.assertLessEqual(abs(f.x-old.x*f.image.width/old.image.width),1)
                    self.assertLessEqual(abs(f.y-old.y*f.image.height/old.image.height),1)
                self.assertEqual(len(read_xcursor(encode_xcursor(out))),len(out))

    def test_bad_formats(self):
        for data in [b'',b'Xcur',b'Xcur'+b'\xff'*100]:
            with self.assertRaises(ValueError):read_xcursor(data)

class SnapDetectionTests(unittest.TestCase):
    def test_connection_formats(self):
        for iface in ('content','content[icon-themes]'):
            with self.subTest(interface=iface):
                def fake_run(*args, **kwargs):
                    if args[:2]==('snap','list'):
                        return CompletedProcess(args,0 if args[2]=='firefox' else 1,'','')
                    return CompletedProcess(args,0,iface+'    firefox:icon-themes    gtk-common-themes:icon-themes    -\n','')
                with patch('snap_bridge.shutil.which',return_value='/usr/bin/snap'), patch('snap_bridge.run',side_effect=fake_run):
                    self.assertEqual(browser_plugs(),['firefox:icon-themes'])

class StoreTests(unittest.TestCase):
    def test_compose(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); s=Store(home=d,config=d/'cfg',roots=[d/'.icons',THEMES])
            p=s.resolve('Demo-Multi-Animated','wait'); key,_=s.import_asset(p)
            overrides={'normal':{'asset':key,'label':'test animation'}}
            name=s.compose('测试 custom','Demo-Multi',48,overrides)
            target=d/'.icons'/name
            self.assertTrue((target/'index.theme').exists()); self.assertTrue((target/'.kurocursor-generated').exists())
            for alias in ROLE_MAP['normal'][1]:self.assertEqual((target/'cursors'/alias).read_bytes(),encode_xcursor(resize_frames(load(p)[1],48)))
            self.assertEqual(s.resolve(name,'link').read_bytes(),encode_xcursor(resize_frames(load(s.resolve('Demo-Multi','link'))[1],48)))
            self.assertEqual(s.list_schemes()['测试 custom']['size'],48)
            self.assertEqual(s.compose('测试 custom','Demo-Multi',48,overrides),name)
            new=s.compose('测试 custom','Demo-Multi',64,overrides)
            self.assertNotEqual(new,name)
            for alias in ROLE_MAP['normal'][1]:
                fs=load(s.dest/new/'cursors'/alias)[1]
                self.assertEqual({f.size for f in fs},{64})
                self.assertEqual({max(f.image.size) for f in fs},{64})
            stage=d/'stage'; stage.mkdir(); stage_theme(new,64,s.dest/new,stage)
            self.assertTrue((stage/'share/icons'/new/'cursors/left_ptr').is_file())
            meta=(stage/'meta/snap.yaml').read_text()
            self.assertIn('confinement: strict',meta); self.assertIn('content: icon-themes',meta)
            self.assertNotIn('apps:',meta)
            s.delete('测试 custom'); self.assertEqual(s.list_schemes(),{}); self.assertTrue(target.exists())
            # Native library verification: actual Xcursor theme lookup, animation and inherited roles.
            if os.environ.get('KUROCURSOR_NATIVE_TEST')=='1':
                os.environ['XCURSOR_PATH']=str(d/'.icons')+':'+str(THEMES)+':/usr/share/icons'
                lib=C.CDLL('libXcursor.so.1')
                class XImage(C.Structure):
                    _fields_=[(field,C.c_uint) for field in ('version','size','width','height','xhot','yhot','delay')]+[('pixels',C.c_void_p)]
                class XImages(C.Structure):
                    _fields_=[('nimage',C.c_int),('images',C.POINTER(C.POINTER(XImage))),('name',C.c_char_p)]
                lib.XcursorLibraryLoadImages.argtypes=[C.c_char_p,C.c_char_p,C.c_int]; lib.XcursorLibraryLoadImages.restype=C.POINTER(XImages)
                lib.XcursorImagesDestroy.argtypes=[C.POINTER(XImages)]
                for alias in (b'left_ptr',b'default',b'watch',b'pointer'):
                    obj=lib.XcursorLibraryLoadImages(alias,name.encode(),48)
                    self.assertTrue(obj,alias)
                    if alias in (b'left_ptr',b'default'): self.assertGreater(obj.contents.nimage,1)
                    lib.XcursorImagesDestroy(obj)
                # A legacy client requesting 24px must still load the fixed 64px image.
                for requested in (24,64,96):
                    obj=lib.XcursorLibraryLoadImages(b'default',new.encode(),requested)
                    self.assertTrue(obj)
                    self.assertEqual(obj.contents.images[0].contents.size,64)
                    self.assertEqual(max(obj.contents.images[0].contents.width,obj.contents.images[0].contents.height),64)
                    lib.XcursorImagesDestroy(obj)

    def test_settings_mock(self):
        class Mock(Store):
            theme='Adwaita'; size=24
            def gsettings(self,op,schema,key,*args):
                field='theme' if key=='cursor-theme' else 'size'
                if op=='get':return repr(self.theme) if field=='theme' else str(self.size)
                if op=='set':setattr(self,field,args[0] if field=='theme' else int(args[0]))
                elif op=='reset':setattr(self,field,'Adwaita' if field=='theme' else 24)
        with tempfile.TemporaryDirectory() as d:
            s=Mock(home=d,config=Path(d)/'cfg'); s.apply_settings('custom',48); self.assertEqual(s.current(),('custom',48)); s.apply_settings('other',64); self.assertEqual(s.restore(True),('Adwaita',24))

if __name__=='__main__':unittest.main(verbosity=2)
