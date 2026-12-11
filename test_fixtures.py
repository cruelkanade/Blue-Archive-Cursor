"""Original, synthetic cursor fixtures. No downloaded artwork is required."""
import io
import struct
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from cursor_formats import Frame, encode_xcursor
from theme_store import ROLES

_TMP = tempfile.TemporaryDirectory(prefix='kurocursor-fixtures-')
ROOT = Path(_TMP.name)
THEMES = ROOT / 'themes'
WINDOWS = ROOT / 'windows'
REGULAR = 'Demo-Regular'
MINI = 'Demo-Mini'
MULTI = 'Demo-Multi'
ANIMATED = 'Demo-Multi-Animated'


def sample(size, index=0, variant=0, phase=0, delay=0):
    """Draw simple geometric test shapes, with unique colors and hotspots."""
    im = Image.new('RGBA', (32, 32))
    d = ImageDraw.Draw(im)
    rgb = ((35 + variant*39 + index*17) % 205 + 25,
           (82 + variant*29 + index*31) % 190 + 25,
           (122 + variant*47 + index*13) % 190 + 25, 255)
    edge = (30, 35, 44, 255)
    if index in (3, 7, 19, 20):
        d.ellipse((4, 4, 27, 27), fill=(248, 248, 250, 255), outline=edge, width=2)
        d.arc((7, 7, 24, 24), 35+phase*100, 260+phase*100, fill=rgb, width=5)
        if index == 7:
            d.line((8, 24, 24, 8), fill=rgb, width=3)
        if index in (19, 20):
            d.line((11, 16, 21, 16), fill=edge, width=2)
            if index == 19: d.line((16, 11, 16, 21), fill=edge, width=2)
        hot = (16, 16)
    elif index == 5:
        d.line((8, 4, 24, 4), fill=edge, width=3)
        d.line((16, 4, 16, 28), fill=rgb, width=3)
        d.line((8, 28, 24, 28), fill=edge, width=3)
        hot = (16, 16)
    elif index in (4, 8, 9, 10, 11, 12):
        d.line((16, 2, 16, 29), fill=rgb, width=3)
        d.line((2, 16, 29, 16), fill=edge, width=3)
        d.polygon([(16,2),(12,8),(20,8)], fill=edge)
        d.polygon([(16,29),(12,23),(20,23)], fill=edge)
        d.rectangle((13, 13, 19, 19), fill=rgb, outline=edge)
        if index in (10, 11): im = im.rotate(45 if index == 10 else -45)
        hot = (16, 16)
    else:
        d.polygon([(4, 3), (4, 25), (11, 19), (17, 29), (21, 26), (15, 17), (25, 17)], fill=rgb, outline=edge)
        if phase: d.ellipse((20, 2, 29, 11), fill=(250, 200, 80, 255), outline=edge)
        if index: d.rectangle((23, 24, 26, 27), fill=rgb, outline=edge)
        hot = (4, 3)
    im = im.resize((size, size), getattr(Image, 'Resampling', Image).NEAREST)
    return Frame(size, im, round(hot[0]*size/32), round(hot[1]*size/32), delay)


def cur_bytes(frames, ico=False):
    blobs = []
    entries = []
    offset = 6 + 16 * len(frames)
    for f in frames:
        buf = io.BytesIO()
        f.image.save(buf, 'PNG')
        data = buf.getvalue()
        a, b = (1, 32) if ico else (f.x, f.y)
        entries.append(struct.pack('<BBBBHHII', f.size % 256, f.size % 256, 0, 0, a, b, len(data), offset))
        blobs.append(data)
        offset += len(data)
    return struct.pack('<HHH', 0, 1 if ico else 2, len(frames)) + b''.join(entries + blobs)


def chunk(kind, data):
    return struct.pack('<4sI', kind, len(data)) + data + (b'\0' if len(data) % 2 else b'')


def build():
    for variant, name in enumerate((REGULAR, MINI, MULTI, ANIMATED)):
        root = THEMES / name
        cursors = root / 'cursors'
        cursors.mkdir(parents=True, exist_ok=True)
        (root / 'index.theme').write_text('[Icon Theme]\nName=' + name + '\n', encoding='utf-8')
        sizes = (32, 48, 64) if name.startswith('Demo-Multi') else (32,)
        for index, (_, _, aliases) in enumerate(ROLES):
            animated = name == ANIMATED and index in (0, 2, 3, 14)
            frames = [sample(n, index, variant, phase, (100+phase*30) if animated else 0)
                      for n in sizes for phase in range(3 if animated else 1)]
            (cursors / aliases.split()[0]).write_bytes(encode_xcursor(frames))
    WINDOWS.mkdir(parents=True, exist_ok=True)
    (WINDOWS / 'single.cur').write_bytes(cur_bytes([sample(32)]))
    (WINDOWS / 'multiple.cur').write_bytes(cur_bytes([sample(n) for n in (32, 48, 64)]))
    (WINDOWS / 'single.ico').write_bytes(cur_bytes([sample(32, 5)], ico=True))
    # Windows 32-bit bottom-up DIB and AND mask.
    f = sample(32, 2)
    dib = struct.pack('<IiiHHIIiiII', 40, 32, 64, 1, 32, 0, 4096, 0, 0, 0, 0)
    dib += f.image.transpose(getattr(Image, 'Transpose', Image).FLIP_TOP_BOTTOM).tobytes('raw', 'BGRA') + bytes(128)
    (WINDOWS / 'bitmap.cur').write_bytes(struct.pack('<HHHBBBBHHII', 0, 2, 1, 32, 32, 0, 0, f.x, f.y, len(dib), 22) + dib)
    seq = struct.pack('<3I', 0, 1, 0)
    rate = struct.pack('<3I', 6, 9, 12)
    header = struct.pack('<9I', 36, 2, 3, 32, 32, 32, 1, 6, 3)
    icons = b''.join(chunk(b'icon', cur_bytes([sample(32, 3, 1, phase)])) for phase in range(2))
    body = b'ACON' + chunk(b'anih', header) + chunk(b'rate', rate) + chunk(b'seq ', seq) + chunk(b'LIST', b'fram' + icons)
    (WINDOWS / 'animated.ani').write_bytes(b'RIFF' + struct.pack('<I', len(body)) + body)


build()
