"""Optional CPU render finish. Requires oidnDenoise 2.x on PATH."""
from PIL import Image
import numpy as np,subprocess,sys,tempfile
from scipy.ndimage import gaussian_filter
from pathlib import Path
for name in sys.argv[1:]:
 with tempfile.TemporaryDirectory() as wd:
  f=Path(wd)/'in.pfm';g=Path(wd)/'out.pfm'
  im=Image.open(name).convert('RGB')
  a=np.asarray(im,dtype='f')/255
  f.write_bytes(('PF\n%d %d\n-1.0\n'%im.size).encode()+a[::-1].tobytes())
  subprocess.run(['oidnDenoise','--ldr',str(f),'--srgb','--threads','2','-o',str(g)],check=True,stdout=subprocess.DEVNULL)
  out=np.fromfile(g,'f',offset=g.stat().st_size-a.nbytes).reshape(a.shape)[::-1]
  out+=.045*(a-out)
  if 'Cinematic' in name:
   light=np.maximum(out-.83,0)
   for size in [4,13,34]:out+=gaussian_filter(light,[size,size,0])*1.45
   y,x=np.indices(a.shape[:2]);vignette=(x/im.width-.5)**2+(y/im.height-.5)**2
   out*=1-.97*vignette[:,:,None]
  Image.fromarray(np.uint8(np.clip(out*255,0,255))).save(name)
