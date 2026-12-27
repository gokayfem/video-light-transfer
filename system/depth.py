"""Depth Anything V2 Small. Keyframes in normalized inverse-depth units."""
import cv2 as cv, numpy as np, os
cv.setNumThreads(3)
def session(path):
    import onnxruntime as ort
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    return ort.InferenceSession(str(path),opts,providers=['CPUExecutionProvider'])
def estimate(video,cache,net,stride=3):
    v=cv.VideoCapture(str(video))
    ds=[]; ids=[]; t=0
    while 1:
        ok,b=v.read()
        if not ok:break
        if t%stride==0 or t==int(v.get(7))-1:
            h,w=b.shape[:2]
            shape=tuple(14*max(8,round(46*a/max(w,h))) for a in [w,h])
            x=cv.resize(b,shape,interpolation=cv.INTER_AREA)[:,:,::-1]/255.
            x=(x-[.485,.456,.406])/[.229,.224,.225]
            a=net.run(None,{'pixel_values':x.transpose(2,0,1)[None].astype('f')})[0].squeeze()
            l,r=np.percentile(a,[3,99])
            ds.append(((a-l)/max(1e-5,r-l)).astype('e'))
            ids.append(t)
        t+=1
    v.release()
    np.savez(cache,d=ds,t=ids)

def unit(a):
    return a/np.maximum(1e-5,np.linalg.norm(a,axis=-1,keepdims=True))

def geometry(video,cache,relief,width=480):
    """Two-sided optical flow aligns depth and normals. All flow stays inside one clip."""
    a=np.load(cache); ids=a['t']; ds=a['d']; v=cv.VideoCapture(str(video))
    w=width; h=round(w*v.get(4)/v.get(3)); size=(w,h)
    grid=np.indices((h,w),dtype='f')[::-1].transpose(1,2,0).copy()
    flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    flow.setFinestScale(1)
    keys={};gr=[]
    for i in range(int(ids[-1])+1):
        ok,im=v.read()
        if not ok:raise ValueError("Stale cache or truncated clip")
        g=cv.cvtColor(cv.resize(im,size,interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
        gr.append(g)
        if i in ids:
            d=cv.resize(ds[len(keys)].astype('f'),size)
            # Gentle slope limit near depth discontinuities, fine + broad surface shape.
            z=d*h*relief
            fine=cv.GaussianBlur(z,(0,0),1.45*w/480)
            broad=cv.GaussianBlur(z,(0,0),4.4*w/480)
            dy,dx=np.gradient(.78*fine+.22*broad)
            mag=np.maximum(1,np.hypot(dx,dy)/3.2)
            n=unit(np.stack([-dx,-dy,mag],-1))
            keys[i]=np.dstack([d,n]).astype('f')
    v.release()
    stride=np.median(np.diff(ids)) if len(ids)>1 else 1
    for i,g in enumerate(gr):
        total=mass=0
        for j in ids[np.abs(ids-i)<2*stride]:
            k=keys[j]; wt=np.float32(np.exp(-.5*((i-j)/(.80*stride))**2))
            if i!=j:
                uv=grid+flow.calc(g,gr[j],None)
                k=cv.remap(k,uv,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
                ref=cv.remap(gr[j],uv,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
                err=cv.GaussianBlur(cv.absdiff(g,ref).astype('f'),(0,0),2)
                wt=wt/(1+(err[:,:,None]/28)**2)
            mass=mass+wt
            total=total+wt*k
        a=total/mass
        a[:,:,1:]=unit(a[:,:,1:])
        yield a
