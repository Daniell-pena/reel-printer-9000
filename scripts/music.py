"""A soft 40 second marimba loop, made from scratch with code. Change the tempo, chords or seed to get your own track.

    python scripts/music.py music.mp3
"""
import pathlib, subprocess, sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "engine"))
import config

config.need_ffmpeg()
out = sys.argv[1] if len(sys.argv) > 1 else "music.mp3"
SR=48000;bpm=96;b=60/bpm;T=b*64;n=int(T*SR);x=np.zeros(n+SR*3);R=np.random.default_rng(7)
def add(t,s,v):
    i=int(t*SR);x[i:i+len(s)]+=s*v
hz=lambda m:440*2**((m-69)/12)
def mar(m,d=1.1):
    t=np.arange(int(d*SR))/SR;f=hz(m);return (np.sin(2*np.pi*f*t)+.28*np.sin(2*np.pi*4*f*t)*np.exp(-t*16)+.12*np.sin(2*np.pi*2*f*t))*np.exp(-t*4.6)*np.minimum(1,t/.004)
def pad(ns,d):
    t=np.arange(int(d*SR))/SR;s=sum(np.sin(2*np.pi*hz(m)*(1+q)*t+k) for k,m in enumerate(ns) for q in(-.0016,.0016));e=np.minimum(1,t/.5)*np.minimum(1,(d-t)/.5);return s*e/len(ns)
def bass(m,d):
    t=np.arange(int(d*SR))/SR;f=hz(m);return np.tanh(1.4*np.sin(2*np.pi*f*t))*np.exp(-t*2.4)*np.minimum(1,t/.008)
def kick():t=np.arange(int(.28*SR))/SR;return np.sin(2*np.pi*(48*t+ 60*(1-np.exp(-t*34))/34))*np.exp(-t*13)
def hat(d=.05):t=np.arange(int(d*SR))/SR;z=R.standard_normal(len(t));z=np.diff(z,prepend=0);return z*np.exp(-t*95)
def rim():t=np.arange(int(.09*SR))/SR;return (np.sin(2*np.pi*1720*t)+.6*np.sin(2*np.pi*880*t))*np.exp(-t*60)
AC=[([57,61,64,71],45),([54,57,61,68],42),([50,57,61,66],38),([52,59,62,66],40)]
pat=[0,2,1,3,2,1,3,2]
for c in range(16):
    ns,ba=AC[c%4];t0=c*4*b;add(t0,pad(ns,4*b),.16)
    for k in(0,1.5,2.5):add(t0+k*b,bass(ba,1*b),.26)
    for k in range(8):
        if c%4==3 and k in(5,7):continue
        add(t0+k*b/2+(.012 if k%2 else 0),mar(ns[pat[(k+c)%8]]+12),.2 if k%2==0 else .13)
    for k in(0,2):add(t0+k*b,kick(),.42)
    for k in(1,3):add(t0+k*b,rim(),.07)
    for k in range(8):add(t0+(k+.5)*b/2,hat(),.035)
y=x[:n].copy();y[:SR*3]+=x[n:n+SR*3]
y = y / abs(y).max() * .8
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-b:a", "192k", out],
               input=y.astype(np.float32).tobytes(), check=True)
print(f"{out}: {T:.1f} s")
