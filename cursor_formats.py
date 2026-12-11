"""Windows CUR/ANI and Linux Xcursor codecs; no display needed."""
from dataclasses import dataclass
from pathlib import Path
import io, struct
from PIL import Image

MAX_BYTES = 64 * 1024 * 1024
MAX_FRAMES = 2048
MAX_DIM = 512
X_IMAGE = 0xfffd0002

@dataclass
class Frame:
    size: int
    image: Image.Image
    x: int
    y: int
    delay: int = 0


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe_read(path):
    p = Path(path)
    require(p.is_file() and p.stat().st_size <= MAX_BYTES, 'File missing or larger than 64 MB')
    return p.read_bytes()


def dib_image(blob, w, h, count, bits):
    # Windows 32-bit DIB uses BGRA, bottom-up, and an optional 1-bit AND mask.
    hs, dw, dh, planes, depth, comp = struct.unpack_from('<IiiHHI', blob)
    if hs == 40 and depth == 32 and comp == 0 and dw == w and abs(dh) == h * 2:
        start = 40
        n = w * h * 4
        require(len(blob) >= start + n, 'Truncated cursor bitmap')
        im = Image.frombytes('RGBA', (w, h), blob[start:start+n], 'raw', 'BGRA', 0, -1 if dh > 0 else 1)
        # Legacy cursors with zero alpha use their AND transparency mask.
        if im.getchannel('A').getextrema() == (0, 0):
            stride = ((w + 31) // 32) * 4
            mask = blob[start+n:start+n+stride*h]
            if len(mask) == stride*h:
                alpha = bytearray(w*h)
                for y in range(h):
                    row = (h-1-y if dh > 0 else y)*stride
                    for x in range(w):
                        alpha[y*w+x] = 0 if mask[row+x//8] & (128 >> (x%8)) else 255
                im.putalpha(Image.frombytes('L',(w,h),bytes(alpha)))
        return im
    # Delegate indexed and other conventional ICO DIB encodings to Pillow.
    entry = struct.pack('<BBBBHHII',w%256,h%256,count,0,1,bits or depth,len(blob),22)
    with Image.open(io.BytesIO(struct.pack('<HHH',0,1,1)+entry+blob)) as im:
        require(im.size == (w,h), 'Icon dimensions mismatch')
        return im.convert('RGBA')


def read_cur(data):
    require(len(data)>=6, 'Truncated CUR/ICO header')
    zero,typ,n = struct.unpack_from('<HHH',data)
    require(zero==0 and typ in (1,2) and 0<n<=256 and len(data)>=6+16*n, 'Invalid CUR/ICO directory')
    result=[]
    for i in range(n):
        w,h,count,_,a,b,length,off=struct.unpack_from('<BBBBHHII',data,6+i*16)
        w,h=w or 256,h or 256
        require(length>0 and off>=6+16*n and off+length<=len(data),'Truncated cursor image')
        blob=data[off:off+length]
        if blob.startswith(b'\x89PNG\r\n\x1a\n'):
            with Image.open(io.BytesIO(blob)) as p:
                require(p.size==(w,h),'PNG cursor dimensions mismatch')
                im=p.convert('RGBA')
        else:
            require(len(blob)>=20,'Truncated bitmap header')
            im=dib_image(blob,w,h,count,b if typ==1 else 0)
        x,y=(a,b) if typ==2 else (0,0)
        require(x<w and y<h,'Hotspot outside image')
        result.append(Frame(max(w,h), im,x,y))
    # Multiple entries for the same nominal size usually represent color variants.
    # Favor the most detailed (last) entry, not accidental animation.
    return list({f.size:f for f in result}.values())


def riff_chunks(data,start,end):
    p=start
    while p+8<=end:
        kind,n=struct.unpack_from('<4sI',data,p)
        require(p+8+n<=end,'Truncated ANI chunk')
        yield kind,data[p+8:p+8+n]
        p+=8+n+(n&1)
    require(p==end,'Invalid RIFF padding')


def read_ani(data):
    require(len(data)>=12 and data[:4]==b'RIFF' and data[8:12]==b'ACON','Invalid ANI header')
    end=8+struct.unpack_from('<I',data,4)[0]
    require(end<=len(data),'Truncated RIFF')
    header=None; rates=[]; sequence=[]; icons=[]
    for kind,blob in riff_chunks(data,12,end):
        if kind==b'anih':
            require(len(blob)>=36,'Invalid ANI header chunk')
            header=struct.unpack_from('<9I',blob)
        elif kind in (b'rate',b'seq '):
            require(len(blob)%4==0 and len(blob)//4<=MAX_FRAMES,'Invalid ANI step table')
            vals=list(struct.unpack('<'+'I'*(len(blob)//4),blob))
            if kind==b'rate': rates=vals
            else: sequence=vals
        elif kind==b'LIST' and blob[:4]==b'fram':
            for k,icon in riff_chunks(blob,4,len(blob)):
                if k==b'icon':
                    require(len(icons)<MAX_FRAMES,'Too many ANI frames')
                    icons.append(read_cur(icon))
    require(header is not None and icons,'ANI has no icon frames')
    _,nframes,nsteps,_,_,_,_,default,flags=header
    require(flags & 1,'Raw bitmap ANI is not supported')
    require(nframes==len(icons) and 0<nsteps<=MAX_FRAMES,'Invalid ANI frame count')
    seq=sequence if (flags & 2) else list(range(nsteps))
    require(len(seq)>=nsteps and all(i<len(icons) for i in seq[:nsteps]),'Invalid ANI sequence')
    sizes=set.intersection(*(set(f.size for f in icon) for icon in icons))
    require(sizes,'ANI frames have no common image size')
    elapsed=0; last=0; result=[]
    for i,idx in enumerate(seq[:nsteps]):
        ticks=(rates[i] if i<len(rates) else default) or default or 1
        require(ticks<=36000,'ANI delay too large')
        elapsed+=ticks
        now=(elapsed*1000+30)//60
        delay=max(1,now-last); last=now
        for f in icons[idx]:
            if f.size in sizes:
                result.append(Frame(f.size,f.image,f.x,f.y,delay))
    require(sum(f.image.width*f.image.height*4 for f in result)<=MAX_BYTES,'Expanded ANI too large')
    return result


def read_xcursor(data):
    require(len(data)>=16 and data[:4]==b'Xcur','Invalid Xcursor file')
    _,head,version,n=struct.unpack_from('<4sIII',data)
    require(16<=head<=len(data) and n<=MAX_FRAMES*8 and head+12*n<=len(data),'Invalid Xcursor directory')
    result=[]; expanded=0
    for i in range(n):
        kind,sub,off=struct.unpack_from('<III',data,head+12*i)
        if kind!=X_IMAGE: continue
        require(off>=head+12*n and off+36<=len(data),'Invalid Xcursor chunk')
        ch,ct,cs,ver,w,h,x,y,delay=struct.unpack_from('<9I',data,off)
        require(ch>=36 and ct==kind and cs==sub and 0<sub<=MAX_DIM and 0<w<=MAX_DIM and 0<h<=MAX_DIM and x<w and y<h and off+ch+w*h*4<=len(data),'Invalid Xcursor image')
        expanded+=w*h*4
        require(expanded<=MAX_BYTES,'Expanded Xcursor too large')
        bgra=data[off+ch:off+ch+w*h*4]
        rgba=bytearray(len(bgra))
        for p in range(0,len(bgra),4):
            b,g,r,a=bgra[p:p+4]
            if a:
                rgba[p:p+4]=bytes((min(255,(r*255+a//2)//a),min(255,(g*255+a//2)//a),min(255,(b*255+a//2)//a),a))
        result.append(Frame(sub,Image.frombytes('RGBA',(w,h),bytes(rgba)),x,y,delay))
    require(result,'Xcursor contains no images')
    return result


def encode_xcursor(frames):
    frames=sorted(frames,key=lambda f:f.size)
    require(0<len(frames)<=MAX_FRAMES*8,'Invalid frame count')
    header=struct.pack('<4sIII',b'Xcur',16,0x10000,len(frames)); toc=[]; chunks=[]
    off=16+12*len(frames)
    for f in frames:
        w,h=f.image.size
        require(0<f.size<=MAX_DIM and 0<w<=MAX_DIM and 0<h<=MAX_DIM and 0<=f.x<w and 0<=f.y<h and 0<=f.delay<=0xffffffff,'Invalid frame')
        rgba=f.image.convert('RGBA').tobytes(); bgra=bytearray(len(rgba))
        for p in range(0,len(rgba),4):
            r,g,b,a=rgba[p:p+4]
            bgra[p:p+4]=bytes(((b*a+127)//255,(g*a+127)//255,(r*a+127)//255,a))
        chunk=struct.pack('<9I',36,X_IMAGE,f.size,1,w,h,f.x,f.y,f.delay)+bgra
        toc.append(struct.pack('<III',X_IMAGE,f.size,off)); chunks.append(chunk); off+=len(chunk)
        require(off<=MAX_BYTES,'Converted cursor exceeds 64 MB')
    return header+b''.join(toc)+b''.join(chunks)


def load(path):
    data=safe_read(path)
    if data[:4]==b'Xcur': return data,read_xcursor(data)
    if data[:4]==b'RIFF': frames=read_ani(data)
    elif data[:4] in (b'\x00\x00\x02\x00',b'\x00\x00\x01\x00'): frames=read_cur(data)
    else: raise ValueError('Only Windows CUR/ANI/ICO and Linux Xcursor are supported')
    return encode_xcursor(frames),frames


def nearest(frames,size):
    actual=min({f.size for f in frames},key=lambda n:(abs(n-size),-n))
    return [f for f in frames if f.size==actual]


def resize_frames(frames, size):
    """Produce one actual nominal pixel size, including every animation step.

    Use a native frame group if possible, otherwise use the smallest group
    at least as large as requested, or the largest available group. Preserve
    proportional canvas geometry, alpha, delay and click hotspot.
    """
    size=int(size)
    require(16<=size<=128,'Cursor size must be 16-128 px')
    sizes=sorted({f.size for f in frames})
    require(sizes,'No cursor frames')
    source=next((n for n in sizes if n>=size),sizes[-1])
    result=[]
    resample=getattr(Image,'Resampling',Image)
    for f in frames:
        if f.size!=source: continue
        w,h=f.image.size
        # Match the requested nominal size even for unusual non-square images.
        ratio=size/max(w,h)
        nw,nh=max(1,round(w*ratio)),max(1,round(h*ratio))
        x,y=min(nw-1,round(f.x*nw/w)),min(nh-1,round(f.y*nh/h))
        im=f.image if (w,h)==(nw,nh) else f.image.resize((nw,nh),resample.LANCZOS)
        result.append(Frame(size,im,x,y,f.delay))
    return result
