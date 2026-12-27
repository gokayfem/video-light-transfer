"""Small CPU tests. No model file, credentials or internet required."""
from pathlib import Path
import tempfile, sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'system'))
import numpy as np
import cv2 as cv
from scene import lobe, trajectory, measure_scene
from render import shade, D, Writer, render

class TestPipeline(unittest.TestCase):
    def test_path_endpoints(self):
        t=np.arange(9.)
        p=np.stack((t,t*t),axis=1)
        np.testing.assert_allclose(trajectory(p,1.35),p,atol=1e-6)

    def test_directional_energy(self):
        weights=lobe([1,-.3,.2],16)
        self.assertTrue((weights>=0).all())
        self.assertAlmostEqual(float(weights.sum()),1,places=5)
        self.assertGreater((weights@D)[0],.8)

    def test_shadow(self):
        z=np.zeros((64,112),'f');z[:,55:58]=12
        n=np.zeros((*z.shape,3),'f');n[:,:,2]=1
        L=np.zeros((202,3),'f');L[3]=1
        lit=shade(z,n,L)
        self.assertLess(lit[32,50,0],.02)
        self.assertAlmostEqual(lit[32,88,0],.5,places=3)

    def test_encoded_event_and_last_frame_hold(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b,out,track=[Path(folder)/n for n in ('a.mp4','b.mp4','out.mp4','lights.npz')]
            for path,values in [(a,[15,15,240,15]),(b,[140]*6)]:
                w=Writer(path,128,72,24)
                for x in values:w.write(np.full((72,128,3),x,'uint8'))
                w.close()
            measure_scene(a,dict(lights=[dict(roi=[0,0,1,1],direction=[0,0,1],sigma=12,power=1)]),track)
            g=np.zeros((72,128,4),'f');g[:,:,0]=g[:,:,3]=1
            render(b,[g]*6,track,out,1,.1,1)
            v=cv.VideoCapture(str(out));y=[]
            while True:
                ok,f=v.read()
                if not ok:break
                y.append(f.mean())
            v.release()
            self.assertEqual(len(y),6)
            self.assertEqual(np.argmax(y),2)
            self.assertLess(abs(y[3]-y[5]),3)
if __name__=='__main__':unittest.main()
