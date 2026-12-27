import sys,oidn as o,numpy as np
from PIL import Image
d=o.NewDevice();o.CommitDevice(d)
for file in sys.argv[1:]:
    image=Image.open(file).convert('RGB')
    a=np.array(image,dtype=np.float32)/255
    b=np.empty_like(a)
    f=o.NewFilter(d,'RT')
    for key,arr in [('color',a),('output',b)]:o.SetSharedFilterImage(f,key,arr,o.FORMAT_FLOAT3,*image.size)
    o.CommitFilter(f);o.ExecuteFilter(f)
    assert not o.GetDeviceError(d)
    Image.fromarray((np.clip(.96*b+.04*a,0,1)*255).astype('uint8')).save(file)
    o.ReleaseFilter(f)
o.ReleaseDevice(d)
