"""Timed photo layers for Kinetic solo shots. Local processing only."""
from pathlib import Path
import math
import os
import cv2
import numpy as np
from kinetic import graph

W, H = 1080, 1920


def prepare(c):
    layers = []
    for item in sorted(c.get("panels", []), key=lambda row: row["t0"]):
        a, b = item["t0"], item["t1"]
        if not 0 <= a < b <= c["_dur"] + 1e-6:
            raise ValueError("Panel outside output timeline")
        for other in c.get("broll", []) + layers:
            if max(a, other["t0"]) < min(b, other["t1"]):
                raise ValueError("Give each panel or cutaway its own time window")
        if item.get("badge") not in (None, "list", "meal"):
            raise ValueError("Use list or meal only where the photo calls for it")
        shape = item.get("shape", "portrait")
        if shape not in ("circle","portrait","square"):
            raise ValueError("Invalid panel shape")
        if not 0 < item.get("scale",.8) <= 1.5:
            raise ValueError("Invalid panel scale")
        path = Path(c["_imgdir"])/item["img"]
        if not path.is_file():
            raise FileNotFoundError(path)
        photo = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
        if photo is None:
            raise ValueError(f"Unreadable image {path}")
        layers.append(dict(item, art=make_card(photo,shape)))
    return layers


def make_card(photo,shape):
    w,h=420,(546 if shape=="portrait" else 420)
    z=max((w-12)/photo.shape[1],(h-12)/photo.shape[0])
    photo=cv2.resize(photo,None,fx=z,fy=z,interpolation=cv2.INTER_AREA)
    y,x=(photo.shape[0]-h+12)//2,(photo.shape[1]-w+12)//2
    paper=(241,247,253)
    photo=cv2.copyMakeBorder(photo[y:y+h-12,x:x+w-12],6,6,6,6,cv2.BORDER_CONSTANT,value=paper)
    mask=np.zeros((h,w),np.uint8)
    if shape=="circle":
        cv2.circle(mask,(210,210),206,255,-1,cv2.LINE_AA)
        cv2.circle(photo,(210,210),203,paper,6,cv2.LINE_AA)
    else:
        cv2.rectangle(mask,(0,20),(w-1,h-21),255,-1)
        cv2.rectangle(mask,(20,0),(w-21,h-1),255,-1)
        for u in [20,w-21]:
            for v in [20,h-21]:
                cv2.circle(mask,(u,v),20,255,-1,cv2.LINE_AA)
    card=np.zeros((h+80,w+80,4),np.uint8)
    card[55:55+h,40:40+w,3]=mask
    card[:,:,3]=cv2.convertScaleAbs(cv2.GaussianBlur(card[:,:,3],(0,0),13),alpha=.56)
    crop=card[40:-40,40:-40]
    crop[mask>127,:3]=photo[mask>127]
    crop[mask>127,3]=255
    return card


def session():
    try:
        import onnxruntime as ort
    except ImportError as exc:
        raise RuntimeError("Run python setup.py --behind for masked cards") from exc
    from setup import valid, MATTE
    paths=[Path(__file__).resolve().parent/"models"/MATTE[0],
           Path(os.environ.get("U2NET_HOME",str(Path.home()/".u2net")))/MATTE[0]]
    model=next((p for p in paths if valid(p,MATTE)),None)
    if model is None:
        raise RuntimeError("Missing verified U2NetP. Run python setup.py --behind")
    options=ort.SessionOptions()
    options.intra_op_num_threads=3
    return ort.InferenceSession(str(model),sess_options=options,providers=["CPUExecutionProvider"])


def matte(net,frame):
    pixels=cv2.resize(frame,(320,320),interpolation=cv2.INTER_AREA)[:,:,::-1].astype("float32")/255
    pixels=(pixels-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])
    mask=net.run([net.get_outputs()[0].name],{net.get_inputs()[0].name:pixels.transpose(2,0,1)[None]})[0].squeeze()
    alpha=cv2.resize(np.uint8(255*np.clip((mask-.11)/.78,0,1)),(W,H))
    return cv2.GaussianBlur(cv2.dilate(alpha,np.ones((5,5),np.uint8)),(15,15),3)


def room(frame,t,windows):
    for win in windows:
        a,b=win["t0"],win["t1"]
        if a-.52<=t<=b+.48:
            level=graph(min((t-a+.52)/.56,(b+.48-t)/.52),[.34,0,.35,1])
            shift=round(min(280,max(0,win.get("headroom",0)))*level)
            if shift:
                frame[shift:]=frame[:-shift].copy()
                frame[:shift]=cv2.resize(frame[shift:shift+6],(W,shift))
            break


def draw(s,fr,t):
    from kinetic import place_motion
    for item in s.layers:
        a,b=item["t0"],item["t1"]
        if not a<=t<b:
            continue
        lift=graph((t-a)/.39,[.19,.04,.2,1])-graph(1-(b-t)/.25,[.54,0,.86,.58])
        if lift<=.008:
            return
        xc,yc=item["x"],item["y"]
        behind=item.get("behind",False)
        origin=item.get("from",[540,619] if behind else [xc,yc+75])
        x,y=[u+(v-u)*lift for u,v in zip(origin,[xc,yc])]
        sign=1 if xc>540 else -1
        sz=item.get("scale",.8)*(.52+.48*lift)
        angle=item.get("tilt",sign*5)*(1+.9*(1-lift))
        yaw=sign*.46*(1-lift)
        blur=19*(1-lift)
        img=item["art"]
        h,w=img.shape[:2]
        corners=np.float32([[0,0],[w,0],[w,h],[0,h]])
        u,v=(corners-[w/2,h/2]).T
        scale=sz*1350/(1350+u*math.sin(yaw))
        u=u*math.cos(yaw)*scale
        v=v*scale
        angle=math.radians(angle)
        cs,sn=math.cos(angle),math.sin(angle)
        dst=np.float32(np.stack([x+u*cs-v*sn,y+u*sn+v*cs],1))
        left,top=np.maximum(0,np.floor(dst.min(0)).astype(int))
        right,bottom=np.minimum([W,H],np.ceil(dst.max(0)).astype(int))
        if left>=right or top>=bottom:
            return
        warp=cv2.getPerspectiveTransform(corners,np.float32(dst-[left,top]))
        card=cv2.warpPerspective(img,warp,(int(right-left),int(bottom-top)))
        if blur>1:
            card=cv2.blur(card,(int(blur)|1,3))
        if lift<.6:
            card=cv2.convertScaleAbs(card,alpha=lift/.6)
        if behind:
            alpha=matte(s.net,fr)[top:bottom,left:right]
            card=cv2.multiply(card,cv2.merge([255-alpha]*4),scale=1/255)
        roi=fr[top:bottom,left:right]
        roi[:]=cv2.add(cv2.multiply(roi,cv2.merge([255-card[:,:,3]]*3),scale=1/255),card[:,:,:3])
        if item.get("badge") and lift>.72:
            badge=np.zeros((128,128,4),np.uint8)
            gold=(14,222,255,255)
            white=(246,250,255,255)
            cv2.circle(badge,(64,64),58,(47,29,21,255),-1,cv2.LINE_AA)
            cv2.circle(badge,(64,64),56,gold,4,cv2.LINE_AA)
            if item["badge"]=="list":
                for i in range(3):
                    yy=42+22*i
                    cv2.line(badge,(59,yy),(93,yy),white,5,cv2.LINE_AA)
                    if t-a>.23+.09*i:
                        cv2.polylines(badge,[np.int32([[32,yy],[39,yy+6],[51,yy-6]])],False,gold,5,cv2.LINE_AA)
            else:
                cv2.ellipse(badge,(64,74),(32,29),0,180,360,gold,5,cv2.LINE_AA)
                cv2.circle(badge,(64,36),5,white,-1)
                for yy in [74,83]:
                    cv2.line(badge,(30,yy),(98,yy),white,5,cv2.LINE_AA)
            corner=0 if sign<0 else 1
            bx,by=.77*dst[corner]+.23*np.array([x,y])
            f=graph((lift-.72)/.28,[.17,.05,.24,1.16])
            place_motion(fr,badge,bx,by,max(.05,f*sz*1.15),min(1,f),0,0)
        return
