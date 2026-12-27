"""Make the film from an extracted examples.zip. Run from the repository root."""
import argparse,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'system'))
from render import Writer
from light import display
import numpy as np,cv2 as cv
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import tempfile,subprocess,wave
from score import score

# ID, first frame of input excerpt, scenes, note
shots=[
 (9,45,'Jellyfish','Peony','Color passes through thin petals.'),
 (4,12,'Blacksmith','Knight','Fire catches the engraved steel.'),
 (3,40,'Sea cliffs','Stallion','Lightning picks out the mane.'),
 (5,33,'Drummer','Model','Stage lights sweep across silver makeup.'),
 (2,38,'Patrol van','Detective','Reflections carry the siren colors.'),
 (6,68,'Island sunset','Marble bust','The last light warms the stone.'),
 (7,11,'Piano','Coupe','A highlight crosses the fender.'),
 (8,7,'Subway','Passenger','Train lights pass over a face.'),
 (1,13,'Arctic rescue','Mountaineer','A searchlight catches the frost.'),
 (10,37,'Stone angel','Barn owl','Daylight grazes the feathers.')]
dark=(23,21,17);fg='#f7f5ed';lime='#dcf88d';dim='#b9c5c6'
def smooth(x):
    x=min(1,max(0,x));return x*x*x*(10+x*(-15+6*x))
@lru_cache(600)
def stamp(s,size,color,face):
    mac=['Arial','Arial Bold','Georgia'][face]+'.ttf'
    linux=['DejaVuSans','DejaVuSans-Bold','DejaVuSerif'][face]+'.ttf'
    root=Path('/System/Library/Fonts/Supplemental')
    f=ImageFont.truetype(str(root/mac) if (root/mac).is_file() else linux,size)
    x,y,u,v=f.getbbox(s);im=Image.new('RGBA',(u-x+4,v-y+2))
    ImageDraw.Draw(im).text((-x,-y),s,font=f,fill=color)
    a=np.array(im); return a[:,:,2::-1].copy(),a[:,:,3:4].astype('f')/255
def text(b,x,y,s,size,color=fg,face=1,opacity=1):
    if opacity<=0:return
    rgb,m=stamp(s,size,color,face);h,w=m.shape[:2];x,y=round(x),round(y)
    if x<0 or y<0 or x+w>b.shape[1] or y+h>b.shape[0]:return
    dest=b[y:y+h,x:x+w];m=m*opacity
    dest[:]=rgb*m+dest*(1-m)
def full(im):return cv.resize(im,(1920,1080),interpolation=cv.INTER_CUBIC)
def panel(b,img,x,width):
    w=round(width);h=round(width*9/16);x=round(x);y=(1080-h)//2
    img=cv.resize(img,(w,h),interpolation=cv.INTER_AREA if w<1280 else cv.INTER_CUBIC)
    end=min(1920,x+w);start=max(0,x)
    if start<end:b[y:y+h,start:end]=img[:,start-x:end-x]
def cover(b,t,outro):
    im=full(b)
    y=np.linspace(0,1,1080,dtype='f')
    shade=1-.91*(1/(1+np.exp(-13*(y-.63))))-.46*np.exp(-y*11)
    im=(im*shade[:,None,None]).astype('uint8')
    text(im,75,60,'VIDEO LIGHT TRANSFER',26,lime)
    if outro:
        text(im,70,794,'Try it on your own shots.',79,fg,2)
        text(im,75,923,'github.com/gokayfem/video-light-transfer',40,lime)
        if t>=80:im=cv.convertScaleAbs(im,alpha=1-smooth((t-80)/15))
    else:
        text(im,75,711,'TWO VIDEOS    /    ONE RELIT SHOT',25,lime)
        text(im,70,777,'Borrow the light. Keep the motion.',78,fg,2)
        text(im,75,925,'Ten transfers from ordinary Muse Video 2 scenes.   Contains flashing lights.',31,dim,0)
    return im
def frames(path,start,n):
    cap=cv.VideoCapture(str(path))
    if start:cap.set(1,start)
    for i in range(n):
        ok,im=cap.read()
        if not ok:raise ValueError('Missing or short file: '+str(path))
        yield im
    cap.release()
def sequence(root,index):
    num,start,title,name,note=shots[index]
    id='S%02d'%num
    paths=[root/'originals'/f'{num+19}.mp4',root/'originals'/f'{num+9}.mp4',root/'clean'/(id+'.mp4')]
    colors=np.load(root/'measurements'/(id+'.npz'))['rgb'].sum(1)
    colors=(255*display(colors/colors.max())).astype('uint8')[:,::-1]
    inputs=[frames(p,min(start,65),55) for p in paths[:2]]
    final=zip(*[frames(p,0,120) for p in paths])
    first=next(final)
    for t in range(180):
        j=max(0,t-60)
        if t<55:
            a,b=next(inputs[0]),next(inputs[1])
            if t>45:
                q=smooth((t-45)/10)
                a=cv.addWeighted(a,1-q,first[0],q,0);b=cv.addWeighted(b,1-q,first[1],q,0)
            r=first[2]
        else:a,b,r=first if not j else next(final)
        move=smooth((t-44)/20)
        wipe=smooth((t-54)/16)
        end=smooth((t-145)/19)
        if end>=1:
            yield full(r);continue
        canvas=np.full((1080,1920,3),dark,'uint8')
        opa=1-smooth((t-42)/9);opb=smooth((t-62)/7)*(1-smooth((t-142)/9))
        text(canvas,58,55,'VIDEO LIGHT TRANSFER',22,lime,1,1-smooth((t-142)/8))
        text(canvas,1650,55,'STUDY   %02d / 10'%(index+1),23,dim,1,1-smooth((t-142)/8))
        for x,lab,s in [(58,'01    LIGHT SOURCE',title),(1000,'02    ORIGINAL TARGET',name)]:
            text(canvas,x,159,lab,23,lime,1,opa)
            text(canvas,x,212,s,49,fg,2,opa)
        text(canvas,58,887,'Take the light',39,dim,0,opa)
        text(canvas,1000,887,'Keep the scene and motion',39,dim,0,opa)
        text(canvas,58,258,'LIGHT SOURCE',22,lime,1,opb)
        text(canvas,56,310,title,44,fg,2,opb)
        text(canvas,58,758,'SAMPLED COLOR',21,dim,1,opb)
        if opb>0:
            bar=canvas[810:837,58:538]
            bar[:]=bar*(1-opb)+np.repeat(colors,4,axis=0)*opb
            x=58+j*4;canvas[804:843,x:x+3]=round(248*opb)
        text(canvas,596,108,'RELIT TARGET    /    '+name.upper(),25,lime,1,opb)
        text(canvas,595,956,note,36,fg,0,opb)
        panel(canvas,a,58-610*end,862-382*move)
        if opa>.01:
            text(canvas,940,517,'+',59,lime,0,opa)
        if 0<wipe<1:
            k=int(wipe*1280);b=b.copy();b[:,:k]=r[:,:k];b[:,k:k+3]=[145,248,220]
        panel(canvas,r if wipe>=1 else b,(1000-404*move)*(1-end),(862+418*move)*(1-end)+1920*end)
        yield canvas

def main(root,output):
    if output.exists():raise ValueError('Output already exists')
    with tempfile.TemporaryDirectory() as d:
        audio=Path(d)/'score.wav';score(audio)
        w=Writer(output,1920,1080,24,audio,crf=16)
        for t,b in enumerate(frames(root/'clean/S04.mp4',9,72)):w.write(cover(b,t,False))
        for i in range(10):
            print(shots[i][2],flush=True)
            for b in sequence(root,i):w.write(b)
        for t,b in enumerate(frames(root/'clean/S09.mp4',24,96)):w.write(cover(b,t,True))
        w.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('examples',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();main(a.examples,a.output)
