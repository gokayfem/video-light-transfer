"""Original synthesized stereo score. Accents line up with the 7.5 second scenes."""
import numpy as np,wave
def score(path):
    sr=44100;n=sr*82
    y=np.zeros((n,2))
    chords=[[38,57,65,69,76],[34,57,62,69,72],[41,55,60,69,74],[36,55,62,67,76],[31,58,62,69,74]]
    def note(pitch,start,level,pan=.5,pad=False):
        i=int(sr*start);t=np.arange(min(sr*12,n-i))/sr
        w=t*2*np.pi*440*2**((pitch-69)/12)
        if pad:
            env=np.sin(np.pi*t/12)**2
            sig=(np.sin(w)+.44*np.sin(w*1.998)+.23*np.sin(w*3.008))*env
        else:
            env=(1-np.exp(-36*t))*np.exp(-.73*t)
            sig=(np.sin(w)+.36*np.sin(2.003*w)+.29*np.sin(4.01*w)*np.exp(-2*t)+.14*np.sin(6.93*w)*np.exp(-6*t))*env
        y[i:i+len(t)]+=level*sig[:,None]*[1-pan,pan]
    note(69,0,.29);note(76,1.25,.20,.35)
    for i in range(11):
        start=3+7.5*i
        a=chords[i%5]
        for j,pitch in enumerate(a[:4]):
            note(pitch,start-2.9,.38 if j==0 else .13,.5 if not j else .22*j,True)
        keys=[1,2,4,3,2,3] if i%2==0 else [3,1,4,2,1,2]
        for j,q in enumerate(keys):
            if i==10 and j>0:break
            note(a[q]+(12 if i in (1,4,6,8) and j==2 else 0),start+[0,1.25,2.5,3.75,5.625,6.25][j],[.29,.18,.36,.19,.16,.17][j],.35+.14*(j%3))
        if i==10:continue
        for beat in [0,2.5,5]:
            k=round((start+beat)*sr);t=np.arange(sr)/sr
            pulse=np.sin(2*np.pi*(52*t+3*(1-np.exp(-35*t))))*np.exp(-8*t)
            y[k:k+sr]+=(.22 if beat==2.5 else .12)*pulse[:,None]
    for sec,g in [(.3125,.27),(.625,.16),(1.25,.12),(2.81,.10)]:
        k=round(sec*sr);y[k:]+=g*y[:-k,::-1]
    y[-3*sr:]*=np.linspace(1,0,3*sr)[:,None]
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,sr,n,'NONE','NONE'));f.writeframes((y/np.max(abs(y))*19100).astype('<i2').tobytes())
