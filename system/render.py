import ctypes as ct, tempfile, subprocess as sp
from pathlib import Path
import cv2 as cv,numpy as np
from light import basis,D,normals
from depth import unit
tmp=tempfile.TemporaryDirectory()
libpath=Path(tmp.name)/'shader.so'
sp.run(['c++','-shared','-fPIC','-O3','-ffast-math','-std=c++17',str(Path(__file__).with_name('shade.cpp')),'-o',str(libpath)],check=True)
lib=ct.CDLL(str(libpath))
def ptr(a):
    assert a.flags.c_contiguous and a.dtype in (np.dtype('f'),np.dtype('uint8'))
    return ct.c_void_p(a.ctypes.data)
def shade(z,n,L,shadow=1.0,gloss=.32):
    h,w=z.shape
    z,n,L=[np.ascontiguousarray(x,'f') for x in (z,n,L)]
    assert n.shape==(h,w,3) and L.shape==(202,3)
    out=np.empty((h,w,6),'f')
    lib.shade(w,h,*map(ptr,(z,n,D,L,out)),ct.c_float(shadow),ct.c_float(gloss))
    return out
mean=basis(normals(27)).mean(0)
def relight(im,g,L,relief,spec,exposure,meter=0,guard=0,petals=False):
    h,w=im.shape[:2];g=g.astype('f'); d=g[:,:,0]
    if petals:
        import petal
        return petal.frame(im,g,L,relief,spec,exposure,shade,mean@L)
    s=shade(cv.GaussianBlur(d,(0,0),max(.5,1.2*d.shape[1]/480))*len(d)*relief,g[:,:,1:],L,gloss=min(1,spec*2))
    val=(cv.cvtColor(cv.resize(im,d.shape[::-1]),cv.COLOR_BGR2GRAY).astype('f')/255)**2
    field=cv.resize(np.dstack([cv.GaussianBlur(s,(0,0),.85),d,cv.GaussianBlur(val,(0,0),4)]),(w,h))
    avg=np.ascontiguousarray(mean@L,'f')
    if meter>0:
        # One bounded scalar for the entire frame. Do not change hue, axes, or timestamps.
        a=val[::3,::3]+.005
        o=s[::3,::3]
        fg=np.clip((d[::3,::3]-.12)*3,0,1)
        fg=fg*fg*(3-2*fg)
        ref=float(avg.mean())
        sim=fg*(.90*o[:,:,:3].mean(-1)+.14*ref+spec*1.3*o[:,:,3:].mean(-1))+(1-fg)*(.09*o[:,:,:3].mean(-1)+.42*ref)
        ratio=(ref+.012)/((sim*a).sum()/a.sum()+.012)
        exposure*=np.clip(ratio**meter,.64,1.55)
    if guard:
        # A guided matte is useful on dark hair against a luminous backdrop.
        # Regress foreground coverage against target luminance near depth edges.
        a=np.clip((d-.12)*3,0,1)
        v=np.sqrt(val)
        k=2*max(2,round(len(d)*.048))+1
        box=lambda x:cv.blur(x,(k,k))
        r=max(1,round(.015*len(d)))
        a=cv.erode(a,cv.getStructuringElement(cv.MORPH_ELLIPSE,(r*2+1,r*2+1)))
        mx=box(v);my=box(a)
        beta=(box(v*a)-mx*my)/(box(v*v)-mx*mx+.001)
        beta=np.clip(beta,-5,5)
        b=cv.resize(box(my-beta*mx),(w,h))
        u=cv.resize(box(beta),(w,h))
        y=cv.cvtColor(im,cv.COLOR_BGR2GRAY).astype('f')/255
        pred=np.clip(u*y+b,0,1)
        # Can suppress an uncertain rim but never invent new foreground.
        lim=.12+pred/3
        field[:,:,6]=np.minimum(field[:,:,6],.12+(1-guard)/3+guard*(lim-.12))
    dst=np.empty_like(im)
    lib.compose(w,h,*map(ptr,(im,field,avg)),ct.c_float(exposure),ct.c_float(spec),ptr(dst))
    return dst
class Writer:
    def __init__(self,path,w,h,fps,audio=None,crf=15):
        self.proc=sp.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','-']+(['-i',str(audio),'-map','0:v','-map','1:a:0?','-c:a','aac','-b:a','192k'] if audio else [])+['-vf','scale=out_color_matrix=bt709','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-vcodec','libx264','-threads','4','-preset','veryfast','-crf',str(crf),'-movflags','+faststart',str(path)],stdin=sp.PIPE)
    def write(self,x):self.proc.stdin.write(x.tobytes())
    def close(self):
        self.proc.stdin.close()
        if self.proc.wait():raise RuntimeError("Encoder failed")
def render(target,geom,track,out,relief,spec,exposure,meter=0,guard=0,petals=False):
    v=cv.VideoCapture(str(target));a=np.load(track)
    L=a['weights'];fps=v.get(5)
    if not np.allclose(D,a['directions']):raise ValueError("Unknown direction grid")
    writer=Writer(out,int(v.get(3)),int(v.get(4)),fps,target)
    for i,g in enumerate(geom):
        f=min(i*float(a['fps'])/fps,len(L)-1); k=int(f)
        light=(1-f+k)*L[k]+(f-k)*L[min(k+1,len(L)-1)]
        ok,im=v.read()
        if not ok:raise ValueError('Target truncated')
        writer.write(relight(im,g,light,relief,spec,exposure,meter,guard,petals))
    writer.close();v.release()
