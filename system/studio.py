"""Single-user loopback studio. Temporary data is removed when the server exits normally."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import tempfile,secrets,webbrowser,sys,json,shutil
import numpy as np,cv2 as cv
from depth import estimate,geometry,session
from scene import measure_scene
from light import measure
from render import render,relight
root=Path(__file__).resolve().parent
class Studio:
    def __init__(self,folder):
        self.folder=folder;self.net=None;self.signature=None;self.gkey=None
    def file(self,which,stream,length):
        if not 0<length<512*1024**2:raise ValueError('Limit 512 MB per shot')
        p=self.folder/(which+'.mp4')
        if which=='target':
            self.gkey=None
            (self.folder/'depth.npz').unlink(missing_ok=True)
        else:self.signature=None
        with p.open('wb') as f:
            while length:
                b=stream.read(min(length,1048576))
                if not b:raise ValueError('Interrupted upload')
                f.write(b);length-=len(b)
        cap=cv.VideoCapture(str(p));valid=0<cap.get(7)<=360 and cap.get(5)>0 and 0<cap.get(3)*cap.get(4)<=3840*2160 and 0.5<=cap.get(3)/cap.get(4)<=3
        cap.release()
        if not valid:
            p.unlink();raise ValueError('Use a short readable shot up to 360 frames, within 4K.')
    def run(self,c,preview):
        source,target,depth,track,out=[self.folder/n for n in ['source.mp4','target.mp4','depth.npz','track.npz','out.mp4']]
        if not source.exists() or not target.exists():raise ValueError('Load two clips first.')
        sig=json.dumps([c.get('circle'),c['lights']])
        if sig!=self.signature:
            if c.get('circle'):measure(source,c['circle'],track)
            else:measure_scene(source,c,track)
            self.signature=sig
        relief,spec,gain=c['settings']
        if not depth.exists():
            if self.net is None:self.net=session(root/'depth.onnx')
            estimate(target,depth,self.net)
        v=cv.VideoCapture(str(target));fps=v.get(5)
        if v.get(3)%2 or v.get(4)%2:raise ValueError('Target dimensions must be even')
        width=min(480,round(480*v.get(3)/v.get(4)))
        if relief!=self.gkey:
            self.g=[g.astype('e') for g in geometry(target,depth,relief,width)]
            self.gkey=relief
        if not preview:
            v.release()
            render(target,self.g,track,out,relief,spec,gain,c.get('meter',0),c.get('guard',0),c.get('petals',False))
            return out.read_bytes()
        t=min(len(self.g)-1,max(0,int(c['time']*fps+1e-6)))
        a=np.load(track);W=a['weights'];f=min(len(W)-1,t*float(a['fps'])/fps)
        k=int(f);l=(1-f+k)*W[k]+(f-k)*W[min(k+1,len(W)-1)]
        v.set(1,t);im=v.read()[1];v.release()
        return cv.imencode('.jpg',relight(im,self.g[t],l,relief,spec,gain,c.get('meter',0),c.get('guard',0),c.get('petals',False)))[1].tobytes()

def main():
    token='/'+secrets.token_urlsafe(24)+'/'
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,b,mime='text/plain',status=200):
            self.send_response(status)
            self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(b)))
            self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.path!=token:return self.send_error(404)
            self.send((root/'studio.html').read_bytes(),'text/html; charset=utf-8')
        def do_POST(self):
            if self.headers.get('Origin',origin)!=origin or not self.path.startswith(token):return self.send_error(403)
            name=self.path[len(token):]
            try:
                length=int(self.headers['Content-Length'])
                if name in ['source','target']:
                    app.file(name,self.rfile,length)
                    return self.send(b'OK')
                if name in ['preview','render'] and 0<length<100000:
                    r=app.run(json.loads(self.rfile.read(length)),name=='preview')
                    return self.send(r,'image/jpeg' if name=='preview' else 'video/mp4')
                self.send_error(404)
            except Exception as e:self.send(str(e).encode(),status=400)
    with tempfile.TemporaryDirectory() as folder:
        app=Studio(Path(folder));server=HTTPServer(('127.0.0.1',0),Handler)
        origin='http://127.0.0.1:'+str(server.server_port)
        print(origin+token,flush=True)
        if '--no-open' not in sys.argv:webbrowser.open(origin+token)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
