"""Single near-white translucent blossom. Assume a curved bloom with nested thin laminae."""
import cv2 as cv,numpy as np
from light import D,linear,display
from depth import unit
decode=linear(np.arange(256,dtype='f')/255)
encode=(255*display(np.arange(65536,dtype='f')/65535)+.5).astype('uint8')
def blur(x,s):
    return cv.GaussianBlur(x,(0,0),s)
def layer_slope(d,step,scale,axis):
    # A jump of depth may be an occlusion. Fit a slope using only same-layer neighbours.
    d1=np.roll(d,-step,axis=axis)-d
    d2=d-np.roll(d,step,axis=axis)
    a=1/(1+(d1/scale)**2)**2
    b=1/(1+(d2/scale)**2)**2
    return blur(a*d1+b*d2,step*.8)/(step*(.30+blur(a+b,step*.8)))
def frame(im,g,L,relief,spec,exposure,shade,avg):
    H,W=im.shape[:2];d=g[:,:,0];h,w=d.shape
    thumb=cv.resize(im,(w,h),interpolation=cv.INTER_AREA).astype('f')/255
    b,q,r=cv.split(thumb)
    # Pollen is yellow. Leaves are greener and generally darker than the petals.
    m=np.clip((r-.17)*4,0,1)*np.clip(1+(r-q)*11,0,1)*np.clip((d-.10)*9,0,1)
    y,x=np.indices((h,w),dtype='f')
    def mean(x):return (x*m).sum()/max(1,m.sum())
    def radial(x):
        v=x-mean(x)
        return (v/max(h*.20,2.1*np.sqrt(mean(v*v)))).clip(-1.25,1.25)
    u,v=radial(x),radial(y)
    # Broad curvature is derived from current silhouette moments. Local relief from same-layer depth.
    def normal(t,axis):
        slope=.58*layer_slope(d,3,.016,axis)+.42*layer_slope(d,8,.035,axis)
        return t*1.38-1.04*np.tanh(slope*relief*h*.85)
    n=unit(np.dstack([normal(u,1),normal(v,0),np.ones_like(u)]))
    # Partial transmission through overlying petals. Integrate a wrapped
    # response on each side, plus direct visibility to nearby surfaces.
    s=shade(blur(d,1.2)*h*relief,n,L,shadow=.30,gloss=.4)
    # Integrate (1+n.l)/2 in closed form for the scattering component.
    incident=L[:-1].sum(0)
    wrap=(incident + n@(D.T@L[:-1]))*.5+L[-1]
    scatter=.21*wrap+.10*avg
    lit=.98*blur(s[:,:,:3],1.8)+scatter+spec*.40*s[:,:,3:]
    # Chromatic separation lives in the light, albedo and dewdrops in the target.
    b,q,r=cv.split(im.astype('f')/255)
    alpha=np.clip((r-.18)*4.8,0,1)*np.clip(1+(r-q)*10,0,1)
    alpha*=cv.resize(blur(np.clip((d-.06)*9,0,1),1.5),(W,H))
    pix=decode[im[:,:,::-1]]
    y=.299*r+.587*q+.114*b
    mids=cv.resize(blur(cv.resize(y,(w,h)),4),(W,H))
    detail=(y-blur(y,1.35))*1.15+(y-mids)*.64
    light=cv.resize(lit,(W,H))
    tint=.055+exposure*(light*alpha[:,:,None]+.43*avg*(1-alpha[:,:,None]))
    out=pix*tint
    # Luminance-preserving shoulder and highlight desaturation, retaining contrasts in the brightest petals.
    peak=out.max(2,keepdims=True)
    out=out/(1+.55*peak)
    white=np.maximum(0,peak-.48)*.12
    out+=np.minimum(.18,white)*alpha[:,:,None]
    fine=detail.clip(-.19,.21)[:,:,None]*alpha[:,:,None]
    out*=1+fine*1.7
    # Luminance excess at fine translucent edges and dewdrops.
    out+=np.maximum(0,fine)*np.minimum(1,peak)*.66
    out=out.clip(0,1)
    return encode[(out[:,:,::-1]*65535).astype('uint16')]
