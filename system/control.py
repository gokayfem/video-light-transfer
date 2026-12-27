"""Independent forward experiment. No recovered parameter is used for the reference."""
import numpy as np,cv2 as cv, json, sys
from render import Writer,shade,unit,Path
from light import display,measure,D
from scene import measure_scene
def byte(x):return (255*display(x).clip(0,1)+.5).astype('uint8')[:,:,::-1].copy()
def height(x,y):
    return 17*np.exp(-((x+12)**2/60+(y-2)**2/255))+9*np.cos((x-15)/12)*np.cos((y+7)/17)
def truth(N,z,x,y,lights):
    diff=shine=bare=0
    for X,Y,Z in lights:
        occ=np.zeros(z.shape,bool)
        for r in np.arange(.7,24,.8):
            occ|=height(x+r*X,y+r*Y)>z+r*Z+.02
        inc=np.maximum(0,N@[X,Y,Z])
        bare=bare+inc
        inc=inc*~occ
        b=np.maximum(0,N@unit(np.array([X,Y,Z+1])))
        diff=diff+inc;shine=shine+inc*(.68*b**16+.8*b**64)
    return np.stack([diff,shine,bare],-1)/len(lights)
def experiment(folder):
    folder=Path(folder);folder.mkdir(exist_ok=True)
    rng=np.random.default_rng(271)
    y,x=np.mgrid[-32:32,-56:56].astype('f')
    z=height(x,y)
    dy,dx=np.gradient(z)
    N=unit(np.dstack([-dx,-dy,np.ones_like(dx)]))
    a=.35+.22*np.sin(x/3)*np.sin(y/4)
    spec=.22
    v=Writer(folder/'probe.mp4',256,256,12,crf=10)
    e=Writer(folder/'emitter.mp4',256,256,12,crf=10)
    yy,xx=(np.indices((256,256),dtype='f')-128)/110
    n=np.dstack([xx,yy,np.sqrt(np.maximum(0,1-xx*xx-yy*yy))])
    gts=[];colors=[];dirs=[];spreads=[]
    # On a black stage, a distant moving circular emitter with known trajectory mapping
    # is seen directly by a witness camera. Cross-check with a second diffuse probe.
    offsets=rng.standard_normal((18,2));offsets=np.vstack([offsets,-offsets])
    offsets/=np.sqrt((offsets**2).mean())
    for i in range(24):
        t=i/24*2*np.pi
        cx=.5+.37*np.sin(t);cy=.42+.16*np.cos(t)
        axis=unit(np.array([4*(cx-.5),2*(cy-.5)-.28,.61]))
        energy=(.55+.18*np.sin(3*t))*np.array([.8+.17*np.cos(t),.58,.75-.17*np.cos(t)])
        sigma=10+4*np.sin(t)
        u=unit(np.cross(axis,[0,1,0]));b=np.cross(axis,u)
        rays=unit(axis+np.deg2rad(sigma)*(offsets@np.array([u,b])))
        colors.append(energy);dirs.append(axis)
        spreads.append(np.rad2deg(np.sqrt((np.arccos((rays@axis).clip(-1,1))**2).mean())))
        E=np.maximum(0,n@rays.T).mean(-1)*(xx**2+yy**2<=1)
        v.write(byte(E[:,:,None]*energy))
        disk=((xx*110/256+.5-cx)**2+(yy*110/256+.5-cy)**2)<.084**2
        e.write(byte(disk[:,:,None]*energy))
        gts.append(truth(N,z,x,y,rays)[:,:,:,None]*energy)
    v.close();e.close()
    measure(folder/'probe.mp4',[128,128,110],folder/'probe.npz')
    for name,smoothing in [('direct',1.35),('raw_emitter',0)]:
        measure_scene(folder/'emitter.mp4',dict(lights=[dict(roi=[0,0,1,1],fraction=.014,power=1,reference=1,direction=[0,-.28,.61],travel=[4,2],sigma=10,smoothing=smoothing)]),folder/(name+'.npz'))
    gt=np.array(gts);ref=gt[:,:,:,0]*a[None,:,:,None]+spec*gt[:,:,:,1]
    def err(p,q):return float(np.sqrt(np.mean((p-q)**2)))
    result={};images=[ref]
    for key in ['probe','direct','raw_emitter']:
        W=np.load(folder/(key+'.npz'))['weights']
        B=W[:,:-1].mean(-1); vec=unit(B@D)
        angle=np.rad2deg(np.arccos((vec*dirs).sum(-1).clip(-1,1)))
        spread=np.rad2deg(np.sqrt((B*np.arccos((vec@D.T).clip(-1,1))**2).sum(-1)/B.sum(-1)))
        p=np.array([shade(z,N,l) for l in W])
        flat=np.array([shade(z,N,l,0) for l in W])
        test=p[:,:,:,:3]*a[None,:,:,None]+spec*p[:,:,:,3:]
        if key!='raw_emitter':images.append(test)
        shadow=(gt[:,:,:,2]-gt[:,:,:,0]).max(-1)>.03
        result[key]=dict(mean_axis_deg=float(angle.mean()),max_axis_deg=float(angle.max()),angular_rms_radius_mae_deg=float(np.abs(spread-spreads).mean()),rgb_energy_rmse=err(W[:,:-1].sum(1),colors),unshadowed_diffuse_rmse=err(flat[:,:,:,:3],gt[:,:,:,2]),diffuse_rmse=err(p[:,:,:,:3],gt[:,:,:,0]),specular_rmse=err(p[:,:,:,3:],gt[:,:,:,1]),combined_rmse=err(test,ref),shadow_region_combined_rmse=err(test[shadow],ref[shadow]),shadow_fraction=float(shadow.mean()),global_grade_rmse=err(((ref*a[None,:,:,None]).mean((1,2))/(a*a).mean())[:,None,None,:]*a[None,:,:,None],ref))
    v=Writer(folder/'test.mp4',1344,256,12)
    for i in range(24):
        v.write(cv.resize(byte(np.hstack([a[i] for a in images])),None,fx=4,fy=4,interpolation=cv.INTER_NEAREST))
    v.close()
    (folder/'test.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':experiment(sys.argv[1])
