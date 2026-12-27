"""Wordless showcase and cover. Requires the media pack, depth model and a supplied score."""
import argparse, tempfile, sys
from pathlib import Path
import cv2 as cv,numpy as np
from showcase import frames,smooth,full,Writer
from depth import geometry,session,estimate
from render import relight
HERE=Path(__file__).resolve().parents[1]
def poster_plates(root,cache):
    video=root/'originals/14.mp4'
    if not cache.exists():estimate(video,cache,session(HERE/'system/depth.onnx'))
    i=64
    for j,g in enumerate(geometry(video,cache,1.008)):
        if j==i:break
    orig=next(frames(video,i,1))
    W=np.load(root/'measurements/S05.npz')['weights']
    reds=W[9]*.67+W[38]*.55
    left=relight(orig,g,reds*np.array([1.55,.51,1.02],'f'),1.008,.23,2.35)
    right=relight(orig,g,W[76]*np.array([.39,1.,1.13],'f'),1.008,.23,1.95)
    d=cv.resize(g[:,:,0],(1280,720))
    y,x=np.indices(d.shape,dtype='f')
    plates=[]
    for k,im in enumerate([left,orig,right]):
        rgb=im.astype('f')/255
        rgb=1.28*rgb-.045
        ink=np.array([[.40,.008,.88],[.12,.09,.06],[.95,.62,.012]][k],'f')
        air=np.exp(-((x-[343,606,854][k])/175)**2-((y-[192,250,380][k])/280)**2)
        rgb+=ink*(air*(.07+.56*np.clip(1-d*3,0,1)))[:,:,None]
        # Low-density halation around the bright foil.
        glow=cv.GaussianBlur(np.maximum(0,rgb-.72),(0,0),7)
        rgb+=.43*glow
        im=np.clip(255*rgb,0,255).astype('uint8')
        im=cv.addWeighted(im,1.38,cv.GaussianBlur(im,(0,0),1.1),-.38,0)
        plates.append(full(im[74:596,143:1071]))
    return plates

def portrait(plates,q=0,neutral=True):
    # Shift the two lighting boundaries without distorting the shared face.
    b=plates[2].copy()
    offset=(np.arange(1080)-356)*.35
    for y,x in enumerate(offset):
        l=round(842-x-1370*q);r=l+(211 if neutral else 0)
        if l>0:b[y,:l]=plates[0][y,:l]
        if r>0:b[y,max(0,l):r]=plates[1][y,max(0,l):r]
        for edge in [l,r] if neutral else [l]:
            if 1<=edge<1919:b[y,edge:edge+2]=[235,224,249]
    return b

# Horizontal framing at the start, midpoint and end. Retain primary subjects in portrait crops.
shots=[
 (5,[.62,.64,.62],[.56,.42,.50]),
 (4,[.45,.46,.45],[.31,.43,.55]),
 (3,[.39,.39,.39],[.47,.58,.62]),
 (9,[.50,.51,.585],[.42,.46,.46]),
 (2,[.51,.51,.51],[.70,.33,.56]),
 (6,[.59,.53,.59],[.34,.32,.42]),
 (8,[.48,.49,.44],[.43,.47,.53]),
 (7,[.29,.43,.63],[.40,.14,.46]),
 (10,[.54,.54,.54],[.48,.48,.46]),
 (1,[.38,.415,.45],[.51,.47,.49])
]
def place(v,p):
    return (1-p)**2*v[0]+2*p*(1-p)*v[1]+p*p*v[2]
def crop(im,w,center):
    if w==1920:return full(im)
    h,iw=im.shape[:2];take=w*h/1080
    x=min(iw-take,max(0,iw*center-take/2))
    step=h/1080
    return cv.warpAffine(im,np.array([[step,0,x+(step-1)/2],[0,step,(step-1)/2]]),(w,1080),
                         flags=cv.INTER_CUBIC|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_REPLICATE)
def interp(a,b,f):
    if f<.01:return a
    # Fractional editorial frames. Use the same sampling time for every panel.
    return cv.addWeighted(a,1-f,b,f,0)
def clip(root,shot):
    k,left,right=shot
    paths=[root/f'originals/{19+k}.mp4',root/f'originals/{9+k}.mp4',root/f'clean/S{k:02d}.mp4']
    v=zip(*(frames(p,0,120) for p in paths))
    a,b=next(v),next(v);i=0
    for t in range(180):
        # Preserve native 24fps through the center of the shot.
        s=min(119,t*.5+.5*min(60,max(0,t-45)))
        while i<int(s):
            a,b=b,next(v,b);i+=1
        src,target,result=[interp(x,y,s-i) for x,y in zip(a,b)]
        q=smooth((t-34)/22)
        end=smooth((t-129)/21)
        # Side-by-side, reveal, then remove the divider completely.
        source_w=round(960-200*q)
        edge=round(source_w*(1-end))
        w=1920-edge;center=place(right,s/119)
        pic=crop(target if q<1 else result,w,center)
        if 0<q<1:
            dest=crop(result,w,center)
            x=round(w*q);pic[:,:x]=dest[:,:x]
            pic[:,x:x+2]=236
        if edge:
            strip=crop(src,source_w,place(left,s/119))
            pic=np.concatenate([strip[:,source_w-edge:],pic],axis=1)
            pic[:,max(0,edge-1):edge+1]=20
        yield pic

def film(root,cover,output,audio,cache):
    plates=poster_plates(root,cache)
    cv.imwrite(str(cover),portrait(plates))
    w=Writer(output,1920,1080,24,audio,crf=16)
    v=iter(frames(root/'clean/S05.mp4',64,56))
    # Freeze the handmade cover, then move the boundaries into a live portrait.
    for t in range(90):
        if t<34:
            im=portrait(plates,smooth((t-18)/20))
        else:
            p=smooth((t-34)/52)
            b=next(v)
            nw=round(928+352*p);nh=round(nw*9/16)
            x=round(143*(1-p));y=round(74*(1-p))
            im=full(b[y:y+nh,x:x+nw])
            if t<43:
                im=interp(portrait(plates,smooth((t-18)/20)),im,smooth((t-34)/9))
        w.write(im)
    for shot in shots:
        print(shot[0],flush=True)
        for im in clip(root,shot):w.write(im)
    # End with the second lighting pass on the bloom, followed by a soft fade.
    for j,im in enumerate(frames(root/'clean/09.mp4',29,78)):
        w.write(cv.convertScaleAbs(full(im),alpha=1-smooth((j-53)/24)))
    w.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('examples',type=Path)
    parser.add_argument('score',type=Path,help='82-second edited score')
    parser.add_argument('output',type=Path,help='New MP4 path. A PNG cover will be written alongside it.')
    parser.add_argument('--cache',type=Path,help='Depth cache for the supplied model portrait only')
    a=parser.parse_args()
    cover=a.output.with_suffix('.png')
    if cover.exists() or a.output.exists():raise ValueError('Choose a fresh output name')
    with tempfile.TemporaryDirectory() as d:
        film(a.examples,cover,a.output,a.score,a.cache or Path(d)/'depth.npz')
