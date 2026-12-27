"""Camera axes +right, +down, +toward viewer. Arrays use linear RGB."""
import cv2 as cv, numpy as np
from pathlib import Path
def linear(a):
    return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
def display(a):
    a=np.maximum(0,a)
    return np.where(a<.0031308,12.92*a,1.055*a**(1/2.4)-.055)
# 20 meridians, 10 polar angles and one shared on-axis sample.
phi,theta=np.meshgrid(np.arange(20)*2*np.pi/20,np.deg2rad(np.arange(15,151,15)),indexing='ij')
D=np.vstack([np.stack([np.sin(theta)*np.cos(phi),np.sin(theta)*np.sin(phi),np.cos(theta)],-1).reshape(-1,3),[0,0,1]]).astype('f')
def basis(N):
    return np.concatenate([np.maximum(0,N@D.T),np.ones((*N.shape[:-1],1),'f')],axis=-1)
def normals(size=55,limit=.963):
    y,x=np.mgrid[-1:1:complex(size),-1:1:complex(size)]
    m=x*x+y*y<limit**2
    return np.stack([x[m],y[m],np.sqrt(1-x[m]**2-y[m]**2)],1).astype('f')
def fit(N,Y,iters=480,reg=.00019):
    """Batched projected FISTA with column preconditioning. Y = samples x frames x 3."""
    A=basis(N)
    b=Y.reshape(len(N),-1).astype('f')
    scale=np.maximum(.06,np.sqrt(np.mean(A*A,axis=0)))
    A=A/scale
    penalty=np.full(len(scale),reg,'f');penalty[-1]*=.05
    G=A.T@A/len(A)+np.diag(penalty/scale**2)
    step=1/np.linalg.norm(G,2)
    M=np.eye(len(G),dtype='f')-step*G
    l1=np.full(len(scale),reg*.6,'f');l1[-1]=0
    rhs=step*(A.T@b/len(A)-(l1/scale)[:,None]*np.max(b,axis=0))
    x=z=np.zeros_like(rhs)
    for i in range(iters):
        new=np.maximum(M@z+rhs,0)
        z=new+(new-x)*(i/(i+3))
        x=new
    return (x/scale[:,None]).reshape(len(scale),-1,3).transpose(1,0,2).copy()
def measure(src,circle,out):
    v=cv.VideoCapture(str(src));fps=v.get(5)
    N=normals();Y=[]
    circles=np.array(circle,dtype='f').reshape(-1,3)
    lut=linear(np.arange(256,dtype='f')/255)
    while True:
        ok,b=v.read()
        if not ok:break
        x,y,r=circles[0 if len(circles)==1 else len(Y)]
        if r<10 or x-r<0 or y-r<0 or x+r>=b.shape[1] or y+r>=b.shape[0]:
            raise ValueError('Circle must fit in the source image')
        # small Gaussian aperture then decimate, no temporal smoothing
        rgb=cv.GaussianBlur(b,(0,0),max(.7,r*.009))
        q=cv.remap(rgb,(r*N[:,0]+x)[:,None],(r*N[:,1]+y)[:,None],cv.INTER_LINEAR)
        Y.append(lut[q[:,0,::-1]])
    if not Y:raise ValueError('Empty source')
    v.release()
    Y=np.stack(Y,axis=1)
    held=np.arange(len(N))%5==0
    W=fit(N[~held],Y[~held])
    B=basis(N[held]); P=B@W
    T=Y[held].transpose(1,0,2)
    # directional moments of observed vs reconstructed irradiance
    stats=np.column_stack([np.ones(held.sum()),N[held,:2]])
    np.savez(out,weights=W,directions=D,fps=fps,circle=circles,
             observed=stats.T@T/len(B),fitted=stats.T@P/len(B),
             rmse=np.sqrt(((T-P)**2).mean((1,2))),peak=T.max((1,2)))
