"""Relight a continuous shot. Run --help for inputs."""
import argparse, json, tempfile
from pathlib import Path
import numpy as np
import cv2 as cv
from depth import estimate,geometry,session
from light import measure
from scene import measure_scene
from render import render
here=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path,help='video or measured NPZ track')
    p.add_argument('target',type=Path)
    p.add_argument('output',type=Path,help='new .mp4 path')
    q=p.add_mutually_exclusive_group()
    q.add_argument('--rig',type=Path,help='JSON from Studio')
    q.add_argument('--circle',type=float,nargs=3,metavar=('X','Y','R'))
    q.add_argument('--circles',type=Path,help='CSV, one X,Y,R row per source frame, no header')
    q.add_argument('--preset',help='S01..S10 for scenes or 01..10 for probes')
    p.add_argument('--relief',type=float)
    p.add_argument('--exposure',type=float)
    p.add_argument('--spec',type=float)
    p.add_argument('--model',type=Path,default=here/'depth.onnx')
    p.add_argument('--stride',type=int,default=3)
    p.add_argument('--cache',type=Path,help='NPZ depth keyframes, reused if present. Only reuse for an identical target.')
    p.add_argument('--track',type=Path,help='Save measured weights to a new .npz file')
    p.add_argument('--meter',type=float,help='Bounded exposure compensation, 0 to 1')
    p.add_argument('--guard',type=float,help='Edge protection, 0 to 1')
    p.add_argument('--petals',action='store_true',help='Single translucent near-white blossom')
    a=p.parse_args()
    guard=.96 if a.preset in ('S03','03') else 0
    petals=a.petals or a.preset in ('S09','09')
    meter=.65 if a.preset=='07' else 0
    if a.output.exists() or a.output.suffix!='.mp4':p.error('Use a new .mp4 output path')
    if a.track and (a.track.exists() or a.track.suffix!='.npz'):p.error('Use a new .npz track path')
    if a.stride<1:p.error('stride must be positive')
    if not a.source.is_file() or not a.target.is_file():p.error('Input file missing')
    v=cv.VideoCapture(str(a.target))
    if v.get(5)<=0 or v.get(3)%2 or v.get(4)%2:p.error('Use a decodable even-sized target')
    count=int(v.get(7));v.release()
    rig=None;circle=a.circle;settings=[1,.1,1.6]
    if a.preset:
        i=int(a.preset.lstrip('S'))-1
        if not 0<=i<10:p.error('Unknown preset')
        pair=json.load(open(here/'pairs.json'))[i]
        settings=[2.8*pair[5],pair[6],pair[7]]
        if a.preset.startswith('S'):rig=json.load(open(here/'rigs.json'))[i]
        else:circle=pair[2:5]
    if a.rig:
        rig=json.load(open(a.rig))
        guard=rig.get('guard',guard)
        petals=petals or rig.get('petals',False)
        meter=rig.get('meter',meter)
        settings=rig.get('settings',settings)
        if rig.get("circle"):circle=rig["circle"];rig=None
    if a.guard is not None:guard=a.guard
    if not 0<=guard<=1:p.error('Use --guard 0 to 1')
    if a.meter is not None:meter=a.meter
    if not 0<=meter<=1:p.error('Use --meter 0 to 1')
    if a.circles:circle=np.loadtxt(a.circles,delimiter=',')
    relief,spec,gain=[b if b is not None else d for b,d in zip([a.relief,a.spec,a.exposure],settings)]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        cache=a.cache or tmp/'depth.npz'
        track=a.track or tmp/'light.npz'
        if a.source.suffix=='.npz':track=a.source
        elif rig:measure_scene(a.source,rig,track)
        elif circle is not None:measure(a.source,circle,track)
        else:p.error('Provide --rig, --circle, --circles or --preset for a source video')
        if not cache.exists():
            print('Estimating target depth',flush=True)
            estimate(a.target,cache,session(a.model),a.stride)
        if int(np.load(cache)['t'][-1])+1!=count:raise ValueError('Depth cache frame count mismatch')
        print('Rendering',count,'frames',flush=True)
        geom=(x.astype('e') for x in geometry(a.target,cache,relief))
        render(a.target,geom,track,a.output,relief,spec,gain,meter,guard,petals)
if __name__=='__main__':main()
