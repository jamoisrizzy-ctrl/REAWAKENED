// Compare wrap discontinuities against ordinary adjacent lines of texels.
// This tests value continuity, not how conspicuous a repeated motif is.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { PNG } = require('pngjs');
const { materials } = require('./manifest.json');
const decode = file => PNG.sync.read(fs.readFileSync(file));
const seen = new Set();
const results = [];
for(const material of materials){
  let maxError=0;
  for(const [key,file] of Object.entries(material.maps)){
    const {width,height,depth,colorType,data}=decode(file);
    assert.deepEqual([width,height,depth,colorType],[256,256,8,2],file);
    assert(!seen.has(file));
    seen.add(file);
    const diffs=[new Float64Array(256),new Float64Array(256)];
    for(let i=0;i<65536;i++){
      const x=i&255, y=i>>8;
      const j=4*i;
      if(key==='normal'){
        assert(data[j+2]>127);
        const length=Math.hypot(data[j]-127.5,data[j+1]-127.5,data[j+2]-127.5)/127.5;
        maxError=Math.max(maxError,Math.abs(1-length));
        assert(maxError<.007,file);
      }
      for(let c=0;c<3;c++){
        const a=data[j+c];
        diffs[0][x]+=Math.abs(a-data[4*(256*y+((x-1)&255))+c]);
        diffs[1][y]+=Math.abs(a-data[4*(256*((y-1)&255)+x)+c]);
      }
    }
    const ratios=diffs.map(vals=>{
      const mean=vals.slice(1).reduce((a,b)=>a+b,0)/255;
      return +(vals[0]/(mean||1)).toFixed(3);
    });
    results.push({file,...{across:ratios[0],down:ratios[1]},normalError:key==='normal'?maxError.toFixed(5):''});
  }
  const preview=decode(material.preview);
  assert.equal(preview.width,preview.height);
  assert.equal(preview.width%10,0);
  const tile=preview.width/10;
  for(let y=0;y<preview.height;y++) for(let x=0;x<preview.width;x++){
    const p=(y*preview.width+x)*4, q=((y%tile)*preview.width+x%tile)*4;
    assert.equal(preview.data.readUInt32BE(p),preview.data.readUInt32BE(q));
  }
}
console.table(results);
assert.equal(seen.size,36);
for(const {maps,roblox} of materials){
  const orm=decode(maps.orm);
  for(const [k,file] of [[1,roblox.roughness],[2,roblox.metalness]]){
    const split=file?decode(file):null;
    if(split) assert.deepEqual([split.width,split.height,split.depth,split.colorType],[256,256,8,0]);
    for(let i=0;i<65536;i++) assert.equal(split?split.data[4*i]:0,orm.data[4*i+k],file||maps.orm);
  }
}
