from pathlib import Path
import json,subprocess as sp,hashlib
logs=[]
for a in ['inputs']:
 for j in json.load(open('measurements/'+a+'.json')):
    p=Path('originals/%d.mp4'%j['index']);assert p.stat().st_size==j['file_size']
for folder,n,wh,count in [('originals',30,(1280,720),120),('clean',20,(1280,720),120),('compare',20,(1920,1080),120),('.',1,(1920,1080),3480)]:
 files=sorted(Path(folder).glob('*.mp4'));assert len(files)==n
 for p in files:
    r=sp.run(['ffprobe','-v','error','-threads','4','-count_frames','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,codec_name,codec_type','-of','json',str(p)],capture_output=True,check=True)
    if r.stderr: print(p,r.stderr);raise ValueError
    streams=json.loads(r.stdout)['streams']
    v=next(s for s in streams if s['codec_type']=='video')
    assert (v['width'],v['height'])==wh and int(v['nb_read_frames'])==count and v['avg_frame_rate']=='24/1',p
    if folder!='compare':assert any(s['codec_type']=='audio' for s in streams)
    logs.append(dict(file=str(p),streams=streams,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 print(folder,n,flush=True)
Path('measurements/media-audit.json').write_text(json.dumps(logs,indent=2))
