"""Full-frame comparison masters. Run in package root."""
from PIL import Image,ImageFont,ImageDraw
from render import *
from light import display
import json,sys
pairs=json.load(open('system/pairs.json'))
rigs=json.load(open('system/rigs.json'))
notes=[
'The bright patch travels across the hood and catches the frost.',
'Reflections on two panels of the van drive two colored lights.',
'Watch the mane and the muzzle when lightning strikes.',
'Light from below glances off the engraved steel.',
'The shirt and cymbals catch different colors of stage light.',
'The sky and the white facade supply separate light cues.',
'The bright patch on the lid steers a highlight over the fender.',
'The passing train and the lit face supply the warm surge.',
'The jellyfish supplies color. The petal folds shape the shadows.',
'The owl catches the shaft of daylight on its left side.',
'The crescent on the sphere becomes a rim on the hood.',
'Blue and red arrive from opposite sides of the frame.',
'The horse turns while the flash comes from the upper left.',
'Watch the visor as the flame drops out and returns.',
'The light changes sides while the model turns.',
'The edge light travels over the curls as the camera moves.',
'The key crosses the front of the car and falls behind it.',
'Compare the rise and fall of the gold light in both shots.',
'The changing light reveals the shape of the opening petals.',
'The second doorway opens on the opposite side of the owl.'
]
ink='#f3eee5';mute='#a8b4b9';gold='#edbc71';bg='#10161a'
def label(img,x,y,s,sz=22,col=ink,f='Arial Bold'):
    file=Path('/System/Library/Fonts/Supplemental')/(f+'.ttf')
    alt={'Arial':'DejaVuSans','Arial Bold':'DejaVuSans-Bold','Georgia':'DejaVuSerif'}
    font=ImageFont.truetype(str(file) if file.exists() else alt[f]+'.ttf',sz)
    ImageDraw.Draw(img).text((x,y),s,font=font,fill=col,anchor='lt')
def arr(img):return np.asarray(img)[:,:,::-1].copy()
def film(i,scene):
    tag=('S' if scene else '')+'%02d'%(i+1)
    title,desc=pairs[i][:2];ev,who=desc.split(' / ')
    subject=rigs[i]['name'] if scene else ev
    img=Image.new('RGB',(1920,1080),bg)
    label(img,38,29,'LIGHT TRANSFER    /    MUSE VIDEO 2',23,gold)
    label(img,38,80,title,48,ink,'Georgia')
    label(img,685,43,'RELIT TARGET     /     '+who.upper(),23,gold)
    label(img,685,85,subject+'   →   '+who,34)
    label(img,1585,43,('SCENE' if scene else 'PROBE')+'     %02d   /   10'%(i+1),25,mute)
    label(img,38,924,'SAMPLED RGB' if scene else 'MEAN PROBE RGB',20,mute)
    label(img,38,1005,'0 s                                                              5 s',24,mute,'Arial')
    label(img,685,924,'LIGHTING CUE',21,gold)
    label(img,685,968,notes[(0 if scene else 10)+i],33,ink,'Arial')
    base=arr(img)
    a=np.load('measurements/'+tag+'.npz')
    s=a['rgb'].sum(1) if scene else a['observed'][:,0]
    s=(255*display(s/s.max())).astype('uint8')
    base[958:992,38:518]=np.repeat(s[:,::-1],4,0)
    badges=[]
    for name in ['SOURCE','BEFORE']:
        u=Image.new('RGB',(114,38),bg);label(u,13,10,name,20);badges.append(arr(u))
    seq=[cv.VideoCapture(s) for s in ['originals/%d.mp4'%(20*scene+i),'originals/%d.mp4'%(10+i),'clean/'+tag+'.mp4']]
    v=Writer('compare/'+tag+'.mp4',1920,1080,24,crf=17)
    for t in range(120):
        im=base.copy()
        for j in range(2):
            y=160+360*j
            im[y:y+360,:640]=cv.resize(seq[j].read()[1],(640,360),interpolation=cv.INTER_AREA)
            im[y+14:y+52,16:130]=badges[j]
        im[160:880,640:]=seq[2].read()[1]
        im[160:880,638:641]=0;im[519:522,:640]=0
        im[951:999,38+t*4:41+t*4]=255
        v.write(im)
    v.close()
    for s in seq:s.release()
if __name__=='__main__':
    for s in [1,0]:
        for i in range(10):
            print(s,i,flush=True);film(i,s)
