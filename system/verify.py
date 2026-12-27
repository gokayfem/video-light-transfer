"""Run in package root. If supplied, cache directory contains g0.npy ... g9.npy."""
import numpy as np,cv2 as cv,sys,json
from render import *
from light import linear
from depth import geometry
def sync(a,b):
    # common interval for all lag candidates
    def corr(a,b):return float((a*b).sum()/max(1e-9,np.linalg.norm(a)*np.linalg.norm(b)))
    u,v=np.diff(a,axis=0),np.diff(b,axis=0)
    scores=[corr(u[5:-5],v[5+k:len(v)-5+k]) for k in range(-5,6)]
    return dict(lag_frames=int(np.argmax(scores))-5,zero_lag_delta_cosine=round(scores[5],4))
def frames(path,size):
    v=cv.VideoCapture(str(path))
    assert v.get(5)==24 and v.get(3)==1280 and v.get(4)==720
    imgs=[]
    while 1:
        ok,b=v.read()
        if not ok:break
        imgs.append(cv.resize(b,size,interpolation=cv.INTER_AREA))
    assert len(imgs)==120
    return np.stack(imgs)
def test(cache):
    size=(192,108)
    grid=np.indices(size[::-1],dtype='f')[::-1].transpose(1,2,0).copy()
    flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    results={}
    for i,p in enumerate(json.load(open('system/pairs.json'))):
        target='originals/%d.mp4'%(i+10)
        base=frames(target,size)
        if (cache/('g%d.npy'%i)).exists():g=np.load(cache/('g%d.npy'%i),mmap_mode='r')
        else:g=(a.astype('e') for a in geometry(target,cache/('d%d.npz'%i),2.8*p[5]))
        geo=np.stack([cv.resize(a.astype('f'),size) for a in g])
        grey=[cv.cvtColor(im,cv.COLOR_BGR2GRAY) for im in base]
        uv=[grid+flow.calc(a,b,None) for a,b in zip(grey[1:],grey)]
        for prefix in ['S','']:
            name=prefix+'%02d'%(i+1)
            a=np.load('measurements/'+name+'.npz')
            W=a['weights']
            out=frames('clean/'+name+'.mp4',size)
            before=linear(base[:,:,:,::-1].astype('f')/255)
            after=linear(out[:,:,:,::-1].astype('f')/255)
            gain=after.sum((1,2))/(before+.001).sum((1,2))
            drive=a['rgb'].sum(1) if prefix else a['observed'][:,0]
            r=sync(drive,gain)
            if not prefix:
                r['heldout_linear_rmse']=float(np.sqrt(np.mean(a['rmse']**2)))
                r['probe_moments']=sync(a['observed'],a['fitted'])
            # Freeze at strongest integrated light, identical neutral material everywhere
            L=W[W.sum((1,2)).argmax()]
            neutral=np.full_like(base[0],130)
            old=None;errors=[];coverage=[]
            for t,k in enumerate(geo):
                im=relight(neutral,k,L,2.8*p[5],p[6],p[7],.65 if name=='07' else 0,.96 if i==2 else 0,i==8)
                if t:
                    warp=lambda x:cv.remap(x,uv[t-1],None,cv.INTER_LINEAR)
                    m=(k[:,:,0]>.35)&(warp(geo[t-1,:,:,0])>.35)&(cv.absdiff(grey[t],warp(grey[t-1]))<12)
                    errors.extend(cv.absdiff(im,warp(old))[m].mean(1)[::5])
                    coverage.append(m.mean())
                old=im
            r.update(frozen_mae_255=round(np.mean(errors),2),frozen_p95_255=round(np.percentile(errors,95),2),valid_fraction=round(np.mean(coverage),3))
            results[name]=r;print(name,r,flush=True)
    Path('measurements/checks.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':test(Path(sys.argv[1]))
