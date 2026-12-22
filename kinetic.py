"""Kinetic captions. All times are on the edited output timeline."""
from pathlib import Path
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FONTS = Path(__file__).resolve().parent / "styles" / "kinetic-podcast-style" / "fonts"
FACES = {
    "arial": "LiberationSans-Regular.ttf",
    "ariali": "LiberationSans-Italic.ttf",
    "arialbd": "LiberationSans-Bold.ttf",
    "arialbi": "LiberationSans-BoldItalic.ttf",
    "georgiai": "LiberationSerif-Italic.ttf",
}
DEFAULTS = {
    "position": [
        0.16,
        0.28,
        0.22,
        1
    ],
    "scale": [
        0.18,
        0.15,
        0.29,
        1.1
    ],
    "exit": [
        0.48,
        0,
        0.89,
        0.46
    ],
    "opacity": [
        0.14,
        0.05,
        0.36,
        1
    ],
    "reflow": [
        0.33,
        0,
        0.21,
        1
    ],
    "entry": 0.236,
    "accent": 0.265,
    "delay": 0.033,
    "side": [],
    "sweep": []
}

def resolve_fonts(c):
    custom = c.get("kinetic_font_dir")
    root = Path(custom).expanduser() if custom else Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    paths = {}
    for face, fallback in FACES.items():
        path = root / (face + ".ttf")
        if not path.is_file() and not custom:
            path = FONTS / fallback
        if not path.is_file():
            raise FileNotFoundError(f"Missing kinetic font: {path}")
        ImageFont.truetype(str(path), 24)
        paths[face] = str(path)
    return paths

def prepare(c, censor, mask):
    """Validate before starting the encoder. Markup belongs only to line starts."""
    c["motion"] = {**DEFAULTS, **c.get("motion", {})}
    m = c["motion"]
    for key in ("position", "scale", "exit", "opacity", "reflow"):
        a, b, x, y = m[key]
        if not (0 <= a <= 1 and 0 <= x <= 1 and math.isfinite(b) and math.isfinite(y)):
            raise ValueError(f"Invalid motion.{key} curve")
    if min(m["entry"], m["accent"]) <= 0 or m["delay"] < 0:
        raise ValueError("Check kinetic entry, accent and delay durations")
    groups = []
    last = -1
    for row in c.get("titles", []):
        group = []
        for item in row.split("|"):
            stamp, raw = item.strip().split(maxsplit=1)
            at = float(stamp)
            prefix = raw[:1] if raw[:1] in "*/!" else ""
            words = raw[len(prefix):].split()
            if not words or not (0 <= at < c["_dur"] and at > last):
                raise ValueError(f"Invalid or out-of-order kinetic line: {item}")
            text = " ".join(mask(w) if w.strip(".,?!’‘“”" + chr(34) + chr(39)).lower() in censor else w for w in words)
            group.append((at, prefix + text))
            last = at
        groups.append(group)
    if not groups:
        raise ValueError("Kinetic captions require timed titles. See styles/kinetic-podcast-style.md")
    starts = {g[0][0] for g in groups}
    for key in ("side", "sweep"):
        if not set(m[key]) <= starts:
            raise ValueError(f"motion.{key} must use group start times")
    return groups, resolve_fonts(c)

def lettering(txt,stack,i,fonts):
    key=txt[0] if txt[0] in '*/!' else ''
    if key:txt=txt[1:]
    face='georgiai' if key=='/' else 'arialbi' if key=='!' else 'arialbd' if stack or key else 'ariali' if i%4==0 else 'arial'
    font=ImageFont.truetype(fonts[face],200 if key else 122 if stack else 102)
    tracking=-font.size*.052
    x=15
    m=Image.new('L',(max(3200,int(font.getlength(txt))+100),320)); draw=ImageDraw.Draw(m)
    for ch in txt:
        draw.text((x,5),ch,fill=255,font=font)
        x+=font.getlength(ch)+tracking
    if not m.getbbox(): raise ValueError('Empty kinetic caption')
    m=m.crop(m.getbbox())
    sc=min(1,910/m.width)
    a=cv2.resize(np.array(m),None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA)
    a=np.pad(a,52)
    h,w=a.shape
    col=((255,255,255),)*2
    if key=='*':col=((255,143,0),(255,248,0)) if i%3 else ((255,222,0),(255,255,24))
    if key=='!':col=((255,37,182),(255,116,250))
    if key=='/':col=((255,37,182),(255,116,250))
    rgb=np.linspace(*col,w).astype('uint8')[None,:,:]
    im=Image.new('RGBA',(w,h))
    for r,off,opacity,color in [(9,7,.84,(0,0,0)),(18,0,.54 if key else 0,col[0]),(4,0,.45,(0,0,0))]:
        if not opacity:continue
        mask=Image.fromarray(np.roll(a,off,axis=0)).filter(ImageFilter.GaussianBlur(r)).point(lambda v:v*opacity)
        layer=Image.new('RGBA',im.size,color);layer.putalpha(mask);im=Image.alpha_composite(im,layer)
    if key in ("/","!"):
        shadow=Image.new("RGBA",im.size,(0,0,0,0))
        shadow.putalpha(Image.fromarray(cv2.GaussianBlur(cv2.dilate(a,np.ones((7,7),np.uint8)),(0,0),3)).point(lambda n:n*.83))
        im=Image.alpha_composite(im,shadow)
    fg=Image.fromarray(np.broadcast_to(rgb,(h,w,3)).copy());fg.putalpha(Image.fromarray(a))
    return np.array(Image.alpha_composite(im,fg)),h-104

def graph(u,points):
    if u<=0:return 0.
    if u>=1:return 1.
    x1,y1,x2,y2=points
    def cubic(v,a,b):
        return 3*(1-v)**2*v*a+3*(1-v)*v*v*b+v**3
    lo,hi=0.,1.
    for _ in range(16):
        v=(lo+hi)*.5
        if cubic(v,x1,x2)<u:lo=v
        else:hi=v
    return cubic((lo+hi)*.5,y1,y2)

def motion_words(im,txt):
    # Find the widest empty columns between words, retaining the original tracking.
    mask=im[:,:,3]
    ink=(mask>248).any(axis=0)
    ix=np.flatnonzero(ink)
    gaps=sorted([(b-a,(b+a)//2) for a,b in zip(ix,ix[1:]) if b-a>1],reverse=True)
    cuts=[0]+sorted(x for _,x in gaps[:txt.count(' ')])+[im.shape[1]]
    pix=im[:,:,[2,1,0,3]].copy()
    pix[:,:,:3]=cv2.multiply(pix[:,:,:3],cv2.merge([mask]*3),scale=1/255)
    return [(a,b,pix[:,a:b].copy()) for a,b in zip(cuts,cuts[1:])]

def place_motion(fr,pix,x,y,scale,opacity,dx,dy):
    h,w=pix.shape[:2]
    l=int(x-w*scale/2)-16
    top=int(y-h*scale/2)-16
    rw,rh=int(w*scale)+34,int(h*scale)+34
    tr=np.float32([[scale,0,x-l-w*scale/2],[0,scale,y-top-h*scale/2]])
    part=cv2.warpAffine(pix,tr,(rw,rh))
    speed=math.hypot(dx,dy)
    if speed>2:
        k=np.zeros((25,25),np.uint8)
        r=min(12,speed*.5)
        u,v=round(dx*r/speed),round(dy*r/speed)
        cv2.line(k,(12-u,12-v),(12+u,12+v),255,1,cv2.LINE_AA)
        # Small sparse kernel, centred on direction of travel
        k=k[12-abs(v):13+abs(v),12-abs(u):13+abs(u)]
        part=cv2.filter2D(part,-1,k.astype(np.float32)/k.sum())
    a,b=max(0,l),max(0,top)
    r,d=min(W,l+rw),min(H,top+rh)
    if a>=r or b>=d:return
    patch=part[b-top:d-top,a-l:r-l]
    roi=fr[b:d,a:r]
    alpha=cv2.convertScaleAbs(patch[:,:,3],alpha=opacity)
    inv=cv2.bitwise_not(alpha)
    bg=cv2.multiply(roi,cv2.merge([inv]*3),scale=1/255)
    roi[:]=cv2.addWeighted(bg,1,patch[:,:,:3],opacity,0)

def kinetic(s,fr,t,lay,i,g,end):
    m=s.c['motion']
    start=g[0][0]
    quiet=len(g)==1 and g[0][1][0] not in '*/!'
    side=lay=='solo' and start in m.get('side',[]) and not any(p['t0']<end and p['t1']>start for p in s.layers)
    sweep=start in m.get('sweep',[])
    if (i,side) not in s.cache:
        s.cache.clear()
        lines=[]
        for at,txt in g:
            im,h=lettering(txt,len(g)>1,i,s.kinetic_fonts)
            if side and at!=g[-1][0]:
                fac=min(.79,432/im.shape[1])
                im=cv2.resize(im,None,fx=fac,fy=fac,interpolation=cv2.INTER_AREA)
                h*=fac
            lines.append((im.shape[1],h,motion_words(im,txt)))
        s.cache[i,side]=lines
    lines=s.cache[i,side]
    ht=sum(h for _,h,_ in lines)+6*(len(lines)-1)
    anchor=1120 if sweep else 1090
    if quiet:anchor=1045
    if lay=='split':anchor=960
    if side:anchor=1195
    if lay=="solo":
        for shot in s.c.get("framing",[]):
            if shot["t0"]<=t<shot["t1"]:
                anchor=shot.get("caption_y",anchor)
                break
    if lay=="full":anchor=960
    if lay=="card":anchor=1530
    y=anchor-ht/2
    for j,((at,txt),(w,h,words)) in enumerate(zip(g,lines)):
        sign=(-1)**(i+j)
        strong=txt[0] in '*/!'
        until=g[j+1][0] if j+1<len(g) else end
        span=min(end-at,until-at+.11)
        duration=min(m['accent'] if strong else m['entry'],span*.65)
        step=min(m['delay'],max(0,span*.30/max(1,len(words)-1)))
        center=540 if lay=="full" else 540+sign*(min(88,(1014-w+104)/2) if len(g)>1 else 0)
        if side:
            if j==0:y=644
            if j==len(g)-1:y=1110
            else:center=825
        if quiet:duration=min(.135,duration);step=0
        if strong or sweep:step=0
        def pose(now,idx,offset):
            u=(now-at+.021-step*idx)/duration
            out=0 if i==len(s.titles)-1 else graph(1-(end-now)/min(.075 if quiet else .12,(end-at)*.23),m['exit'])
            p=graph(u,m['position'])
            z=graph(u,m['scale'])
            scale=1-(.04 if quiet else .185 if strong else .085)*(1-z)-out*.07
            rise=0
            for nxt,_ in g[j+1:]:
                rise+=26*(1-graph((now-nxt+.05)/.25,m['reflow']))
            # Phrase-specific travel paths. Let an incoming hero line lift its setup.
            if side:rise=0
            vx,vy=(0,25) if quiet else (sign*212,6) if sweep and strong else (0,146) if strong or side else (sign*74,98)
            if len(words)>1 and step>0:vx=sign*28
            x=center+offset*scale+vx*(1-p)-sign*(0 if quiet else 52)*out
            yy=y+h/2+rise+vy*(1-p)-(10 if quiet else 38)*out
            return x,yy,scale,graph(u*2.25,m['opacity'])*(1-out)
        for idx,(a,b,pix) in enumerate(words):
            off=(a+b-w)/2
            x,yy,z,op=pose(t,idx,off)
            if op<=.001:continue
            px,py,_,_=pose(t-.76/FPS,idx,off)
            place_motion(fr,pix,x,yy,z,op,x-px,yy-py)
        y+=h+6

def draw(s,fr,t,lay):
    c=s.c
    if t >= s.titles[0][0][0]:
        i = max(j for j, group in enumerate(s.titles) if group[0][0] <= t + .001)
        end = s.titles[i+1][0][0] if i+1 < len(s.titles) else c["_dur"]
        kinetic(s, fr, t, lay, i, s.titles[i], end)
    for j,cut in enumerate(c.get('whips',[])):
        dt=t-cut
        if abs(dt)<.145:
            p=(1-abs(dt)/.145)**2
            mat=cv2.getRotationMatrix2D((540,960),p*3,1+p*.18)
            mat[0,2]+=(-1)**j*(1 if dt<0 else -1)*p*275
            fr=cv2.warpAffine(fr,mat,(W,H),borderMode=cv2.BORDER_REFLECT_101)
            fr=cv2.blur(fr,(1+int(159*p),1+int(11*p)))
    for cut in c.get('light',[]):
        dt=t-cut
        if -.04<=dt<.19:
            p=(1-abs(dt)/(.19 if dt>=0 else .04))**2
            fr=cv2.transform(fr,np.array([[1+.3*p,0,0,35*p],[0,1+.46*p,0,57*p],[0,0,1+.68*p,77*p]],np.float32))
    return fr
