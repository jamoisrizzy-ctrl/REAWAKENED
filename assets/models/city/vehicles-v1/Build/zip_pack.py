from pathlib import Path
import csv,io,hashlib
from zipfile import ZipFile,ZIP_DEFLATED
import json,struct,sys
from PIL import Image
def read(path):
    raw=path.read_bytes()
    ln=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+ln])
    buf=raw[28+ln:]
    return g,[buf[v['byteOffset']:v['byteOffset']+v['byteLength']] for v in g['bufferViews']]
def bundle(name,files):
    dest=Path('..')/(name+'.zip')
    with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=6) as f:
        for path in sorted(files):f.write(path,name+'/'+str(path))
        if name.endswith('StudioUV'):
            report=json.load(open('Optimization.json'))
            report['title']+=' / external Studio maps'
            report['images'].pop('Metro512_ORM')
            with open('Optimization.csv') as tab: csvrows=list(csv.DictReader(tab))
            for row,obj in zip(csvrows,report['assets']):
                fname=row['file'].replace('GLB/','StudioUV/')
                payload=Path(fname).read_bytes()
                obj['file']=row['file']=fname
                obj['glb_bytes']=row['glb_bytes']=len(payload)
                obj['sha256']=hashlib.sha256(payload).hexdigest()
            buf=io.StringIO()
            writer=csv.DictWriter(buf,fieldnames=csvrows[0].keys())
            writer.writeheader();writer.writerows(csvrows)
            f.writestr(name+'/Optimization.json',json.dumps(report,indent=2))
            f.writestr(name+'/Optimization.csv',buf.getvalue())
    with ZipFile(dest) as f:
        assert f.testzip() is None
        print(dest,len(f.namelist()),dest.stat().st_size,'bytes')
if 'studio' in sys.argv:
    models=list(Path('StudioUV').glob('*/*.glb'))
    assert len(models)==30
    for path in models:
        g,buf=read(path)
        orig,data=read(Path('GLB')/path.parent.name/path.name)
        assert g['nodes']==orig['nodes'] and g['meshes']==orig['meshes'] and data[2:]==buf and 'images' not in g
    bundle('REAWAKENED_V1_StudioUV',models+[p for p in Path('Textures').glob('*.png') if 'ORM' not in p.name]+[Path('STUDIO.md')])
if 'full' in sys.argv:
    files=[]
    for d,ext,n in [('Source','blend',3),('Textures','png',4),('Previews','png',21),('GLB','glb',30)]:
        paths=list(Path(d).rglob('*.'+ext))
        assert len(paths)==n
        if ext=='png':
            for img in paths:Image.open(img).verify()
        files.extend(paths)
    files.extend(p for p in Path('Build').glob('*') if p.suffix in ('.json','.py','.cjs'))
    files.extend(p for p in Path('.').glob('*') if p.suffix in ('.md','.csv','.json','.jpg'))
    bundle('REAWAKENED_Vehicle_Pack_V1',files)
