"""Probe-free transfer with editable light priors and ordinary highlighted surfaces."""
import numpy as np,cv2 as cv
from light import D,linear
from depth import unit
def lobe(direction,sigma):
    # Quadrature weights for direction grid. Angular sigma in degrees.
    dot=D@unit(np.array(direction,'f'))
    area=np.sqrt(np.maximum(0,1-D[:,2]**2));area[-1]=.65
    p=area*np.exp((dot-dot.max())/np.deg2rad(max(4,sigma))**2)
    return p/p.sum()
def sample(rgb,rec,x,y):
    a,b,c,d=rec['roi']
    m=(x>=a)&(x<c)&(y>=b)&(y<d)
    if m.sum()<5:raise ValueError("Region is too small")
    pixels=rgb[m]/np.array(rec.get('tint',[1,1,1]),'f')
    value=pixels.max(1)
    # Smooth top-fraction weighting reduces jumps when highlights cross a quantile.
    q=np.quantile(value,1-rec.get('fraction',.28))
    wt=np.clip((value-q)/max(.002,q*.35)+.5,0,1)
    colour=(pixels*wt[:,None]).sum(0)/max(wt.sum(),1)
    bright=wt*value**2+1e-12
    shape=[0.,0.,1.,float(rec["sigma"])]
    if rec.get("visible"):
        # Witness plane spans one image height. A depth offset resolves the
        # front/back ambiguity. Directional moments use the entire bright patch.
        ax,ay=rec.get("anchor",[.5,.55]); z=float(rec.get("offset",.25))
        if abs(z)<.01:raise ValueError("Light plane must have nonzero signed depth")
        ray=unit(np.column_stack(((x[m]-ax)*x.shape[1]/x.shape[0],y[m]-ay,np.full(m.sum(),z))))
        # Suppress the dark floor but retain the full illuminated area.
        floor=np.quantile(value,.12)
        mass=np.maximum(0,value-floor-.015*(value.max()-floor))
        if mass.sum()<1e-6:mass=np.ones_like(mass)
        axis=unit((ray*mass[:,None]).sum(0))
        ang=np.arccos(np.clip((ray*axis).sum(1),-1,1))
        sigma=np.rad2deg(np.sqrt(.5*(mass*ang**2).sum()/mass.sum()))
        shape=[*axis,sigma]
    return [*colour,bright@x[m]/bright.sum(),bright@y[m]/bright.sum(),*shape]
def trajectory(path,sigma):
    """Centered local quadratic regression with one-sided fits at endpoints."""
    if sigma<.55 or len(path)<4:return path
    out=path.copy()
    r=int(np.ceil(3*sigma))
    for i in range(len(path)):
        seg=slice(max(0,i-r),min(len(path),i+r+1))
        dt=(np.arange(seg.start,seg.stop)-i)/sigma
        A=np.column_stack((np.ones_like(dt),dt,dt**2))
        wt=np.exp(-dt**2/4)[:,None]
        out[i]=np.linalg.lstsq(A*wt,path[seg]*wt,rcond=None)[0][0]
    return out

def measure_scene(src,rig,out):
    v=cv.VideoCapture(str(src));fps=v.get(5); rows=[]
    lamps=rig['lights']
    w=224;h=round(v.get(4)*w/v.get(3)); y,x=np.indices((h,w),dtype='f')
    x=(x+.5)/w;y=(y+.5)/h
    lut=linear(np.arange(256,dtype='f')/255)
    while True:
        ok,b=v.read()
        if not ok:break
        rgb=cv.resize(lut[b[:,:,::-1]],(w,h),interpolation=cv.INTER_AREA)
        rows.append([sample(rgb,l,x,y) for l in lamps])
    v.release()
    raw=np.array(rows,'f');W=np.zeros((len(raw),202,3),'f')
    rgb=np.zeros_like(raw[:,:,:3]);axes=np.zeros_like(rgb)
    widths=np.zeros(raw.shape[:2],"f")
    for j,r in enumerate(lamps):
        path=raw[:,j,3:5].copy()
        # center regularization only, energy and colour evaluated on each exact frame
        blur=r.get('smoothing',1.35)
        if blur>0:path=trajectory(path,blur)
        direction=np.array(r['direction'],'f')[None,:]+np.column_stack([(path-r.get('origin',[.5,.5]))*r.get('travel',[0,0]),np.zeros(len(path))])
        widths[:,j]=r['sigma']
        if r.get('visible'):
            est=trajectory(raw[:,j,5:],blur)
            direction=est[:,:3]
            widths[:,j]=np.clip(est[:,3],8,50)
        axes[:,j]=unit(direction)
        e=raw[:,j,:3]
        scale=r.get('reference',max(.001,np.percentile(e.max(1),99.6)))
        e=e*r['power']/scale
        rgb[:,j]=e
        for i,vec in enumerate(direction):
            if widths[i,j]>=180: W[i,-1]+=e[i]
            else: W[i,:-1]+=lobe(vec,widths[i,j])[:,None]*e[i]
    np.savez(out,weights=W,directions=D,fps=fps,raw=raw,axes=axes,rgb=rgb,widths=widths)
