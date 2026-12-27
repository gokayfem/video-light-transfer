"""Held-out varying emitter, curved diagonal ridges. Same light estimates, two visibility solvers."""
import control as lab, render as engine
from control import *
def heights(x,y):
    return 14*np.exp(-((x-.55*y+4)/5.2)**2)+7*np.sin(y/10+x/19)*np.cos(x/11)
def run(folder):
    folder=Path(folder);folder.mkdir(exist_ok=True)
    src=folder/'panel.mp4'
    engine.sp.run(['c++','-shared','-O3','-fPIC','-ffast-math','-std=c++17',str(Path(__file__).with_name('legacy.cpp')),'-o',str(engine.libpath.parent/'old.so')],check=True)
    old=engine.ct.CDLL(str(engine.libpath.parent/'old.so'))
    new=engine.lib
    y,x=np.mgrid[-32:32,-56:56].astype('f')
    lab.height=heights
    z=heights(x,y);dy,dx=np.gradient(z);n=unit(np.dstack([-dx,-dy,np.ones_like(z)]))
    albedo=.4+.21*np.sin(x/6+.5)*np.sin(y/3.1)
    srcw=Writer(src,320,320,12,crf=12)
    Y,X=(np.indices((320,320))+.5)/320
    k=np.arange(72)
    rad=np.sqrt((k+.5)/72)
    ox=rad*np.sin(k*2.3999632);oy=rad*np.cos(k*2.3999632)
    ref=[];oc=[];axes=[];spreads=[]
    for i in range(30):
        t=2*np.pi*i/30
        cx=.50+.30*np.cos(t+.63);cy=.44+.145*np.sin(2*t)
        r=.135+.050*np.sin(t+.93)
        col=np.array([.38+.21*np.sin(t),.47,.46-.17*np.sin(t)])*(.76+.22*np.cos(3*t))
        srcw.write(byte((((X-cx)**2+(Y-cy)**2)<r*r)[:,:,None]*col))
        rays=unit(np.column_stack([cx+ox*r-.50,cy+oy*r-.65,np.full(len(k),.21)]))
        axis=unit(rays.mean(0));axes.append(axis)
        spreads.append(np.rad2deg(np.sqrt((np.arccos((rays@axis).clip(-1,1))**2).mean())))
        gt=lab.truth(n,z,x,y,rays)
        ref.append((albedo*gt[:,:,0]+.19*gt[:,:,1])[:,:,None]*col)
        oc.append((gt[:,:,2]-gt[:,:,0])>.08)
    srcw.close()
    rig=dict(lights=[dict(visible=True,anchor=[.5,.65],offset=.21,roi=[0,0,1,1],power=1,reference=1,sigma=14,fraction=.014,direction=[0,0,1])])
    measure_scene(src,rig,folder/'panel.npz')
    a=np.load(folder/'panel.npz');W=a['weights'];B=W[:,:-1].mean(2)
    vc=unit(B@D)
    angles=lambda a,b:np.rad2deg(np.arccos(np.clip((a*b).sum(-1),-1,1)))
    sd=np.sqrt((B*angles(vc[:,None],D)**2).sum(-1)/B.sum(-1))
    ref=np.array(ref);oc=np.array(oc)
    res=dict(mean_axis_deg=float(angles(vc,axes).mean()),max_axis_deg=float(angles(vc,axes).max()),
             spread_mae_deg=float(np.abs(sd-spreads).mean()),best_fixed_spread_mae_deg=float(np.abs(np.median(spreads)-spreads).mean()),shadow_fraction=float(oc.mean()))
    seq=[ref]
    for key,L,sh in [('previous',old,.72),('revised',new,1.)]:
        engine.lib=L
        p=np.array([shade(z,n,l,sh) for l in W])
        o=albedo[None,:,:,None]*p[:,:,:,:3]+.19*p[:,:,:,3:]
        seq.append(o)
        e=(o-ref)**2
        res[key]=dict(rgb_rmse=float(np.sqrt(e.mean())),shadow_rmse=float(np.sqrt(e[oc].mean())))
    writer=Writer(folder/'holdout.mp4',1344,256,12,crf=13)
    for i in range(len(ref)):
        writer.write(cv.resize(byte(np.hstack([a[i] for a in seq])),None,fx=4,fy=4,interpolation=cv.INTER_NEAREST))
    writer.close()
    (folder/'holdout.json').write_text(json.dumps(res,indent=2))
if __name__=='__main__':run(sys.argv[1])
