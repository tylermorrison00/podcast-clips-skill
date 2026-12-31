"""Rebuild the four original instrumental beds. Run with python music/compose.py."""
from pathlib import Path
import subprocess
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

RATE = 24000
SCORES = [
    ("after-hours", 72, 25, [(38,53,57,60,64),(34,50,53,57,60),(41,52,57,60,65),(36,52,55,60,62)],
     [(0,1),(.75,2),(2,3),(3.5,2)]),
    ("paper-lantern", 82, 29, [(43,55,59,62,69),(38,54,57,62,64),(40,55,59,62,66),(36,55,59,62,64)],
     [(0,2),(.5,3),(1.5,4),(2.5,3),(3,1)]),
    ("still-water", 64, 23, [(45,52,55,60,64),(41,53,57,60,64),(36,52,55,59,62),(43,50,55,59,62)],
     [(0,3),(1.5,2),(3,1)]),
    ("soft-focus", 88, 31, [(39,55,58,62,65),(43,53,58,62,67),(36,51,55,58,62),(41,53,57,60,67)],
     [(0,2),(1,1),(1.75,3),(2.5,2),(3.5,4)])]

def make(index,name,bpm,bars,harmony,pattern):
    rng=np.random.default_rng(481+index)
    beat=60/bpm
    out=np.zeros(int((bars*4*beat+2)*RATE))
    def note(at,pitch,level,length,kind):
        start=max(0,int(at*RATE))
        t=np.arange(int(length*RATE))/RATE
        phase=2*np.pi*440*2**((pitch-69)/12)*t
        if kind=='pad':
            wave=(np.sin(phase+.2*np.sin(t*3))+.67*np.sin(phase*1.002)+.18*np.sin(phase*2.001))
            env=np.minimum(1,t/.8)*np.minimum(1,(length-t)/1.35)
        elif kind=='bass':
            wave=np.sin(phase)+.28*np.sin(2*phase)
            env=(1-np.exp(-t*17))*np.exp(-.56*t)
        else:
            wave=np.sin(phase+.17*np.exp(-4*t)*np.sin(phase*2.003))
            for j,v in enumerate([.38,.19,.09,.045,.026],2):
                wave+=v*np.sin(phase*j*(1+.00011*j*j))*np.exp(-j*t*(.6+index*.1))
            wave+=.32*np.sin(phase*.9985)
            env=(1-np.exp(-t*(70 if index==2 else 145)))*np.exp(-t*(1.18,1.88,.91,1.53)[index])
        sound=wave*env*np.clip((length-t)*4,0,1)
        n=min(len(t),len(out)-start)
        if n>0:out[start:start+n]+=level*sound[:n]
    for bar in range(bars):
        chord=harmony[bar%4 if bar<bars-1 else 0]
        base=bar*4*beat
        note(base,chord[0],.82,4.3*beat,'bass')
        for pitch in chord[1:4]:
            note(base,pitch,.14 if index!=2 else .22,beat*4+1.4,'pad')
        seq=pattern if bar%4!=3 else [(0,2),(1.5,4),(2.5,3)]
        if bar%8==6:seq=[(0,1),(2,3)]
        if bar==bars-1:seq=[(0,1),(.08,2),(.17,3)]
        for step,j in seq:
            note(base+step*beat+rng.uniform(-.014,.014),chord[j],rng.uniform(.42,.66),3.3,'key')
        if bar%8 in (1,4,5) and bar<bars-2:
            note(base+beat*2.2,chord[1]+12,.31,3,'key')
            note(base+beat*3,chord[2]+12,.21,3,'key')
        if index in (1,3) and 3<bar<bars-2:
            note(base+beat*2,chord[0]+12,.26,.8,'bass')
    t=np.arange(RATE*2)/RATE
    ir=sosfilt(butter(2,3200,fs=RATE,output='sos'),rng.normal(size=t.size))*np.exp(-3.3*t)
    ir[:900]=0
    out+=.29*fftconvolve(out,ir/np.linalg.norm(ir))[:len(out)]
    out=sosfilt(butter(2,[48,5200],fs=RATE,btype='bandpass',output='sos'),out)
    out[:4800]*=np.linspace(0,1,4800)
    out[-RATE*3:]*=np.linspace(1,0,RATE*3)
    out*=.12/np.sqrt(np.mean(out**2))
    path=Path(__file__).with_name(name+'.mp3')
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(RATE),'-ac','1','-i','-','-ar','48000','-b:a','128k',str(path)],input=np.tanh(out).astype('<f4').tobytes(),check=True)
    print(name,round(len(out)/RATE,2),flush=True)

if __name__=='__main__':
    for i,score in enumerate(SCORES):
        make(i,*score)
