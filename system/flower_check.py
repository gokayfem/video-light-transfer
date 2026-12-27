"""Compare decoded full-size flower sequences in package root against an older clean directory."""
from compare import *
def test(previous):
    movie=Writer('control/Peony.mp4',1920,800,24,crf=14)
    res={}
    for id in ['09','S09']:
        xy=np.zeros((2,5),float)
        for detail in [False,True]:
            img=Image.new('RGB',(1920,800),bg)
            label(img,35,29,'PEONY    /    '+('GREENHOUSE' if id=='09' else 'JELLYFISH')+' LIGHT',21,gold)
            label(img,35,66,'Previous render',38,ink,'Georgia')
            label(img,997,29,'DETAIL CROP' if detail else 'FULL FRAME',21,gold)
            label(img,997,66,'Revised petals',38,ink,'Georgia')
            label(img,35,720,('Watch the water droplets and the thin petals around the center.' if detail else 'Same flower, motion and light track. Compare the outlines where the petals overlap.'),33,ink,'Arial')
            bgpic=arr(img)
            caps=[cv.VideoCapture(str(x)) for x in ['originals/18.mp4',Path(previous)/(id+'.mp4'),'clean/'+id+'.mp4']]
            for j in range(120):
                original,o,n=[v.read()[1] for v in caps]
                pic=bgpic.copy()
                for k,b in enumerate([o,n]):
                    shot=b[56:416,275:915] if detail else b
                    pic[130:670,k*960:(k+1)*960]=cv.resize(shot,(960,540),interpolation=cv.INTER_CUBIC if detail else cv.INTER_AREA)
                pic[130:670,958:962]=0
                movie.write(pic)
                if detail:continue
                y=cv.cvtColor(original,cv.COLOR_BGR2GRAY).astype('f')
                mask=(y>125)&(original[:,:,2].astype(int)+4>=original[:,:,1])
                mask=cv.erode(mask.astype('uint8'),np.ones((15,15),'uint8'))>0
                def band(y):
                    lum=np.log(8+y)
                    return (cv.GaussianBlur(lum,(0,0),1)-cv.GaussianBlur(lum,(0,0),5))[mask][::6]
                a=band(y)
                for k,b in enumerate([o,n]):
                    z=band(cv.cvtColor(b,cv.COLOR_BGR2GRAY).astype('f'))
                    xy[k]+=[a@z,a@a,z@z,((z-a)**2).sum(),len(a)]
            for v in caps:v.release()
        res[id]={key:dict(detail_cosine=float(q/np.sqrt(r*s)),band_rmse=float(np.sqrt(t/u))) for key,(q,r,s,t,u) in zip(['previous','revised'],xy)}
    movie.close()
    Path('measurements/peony.json').write_text(json.dumps(res,indent=2))
if __name__=='__main__':test(sys.argv[1])
