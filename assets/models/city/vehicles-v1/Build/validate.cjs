const fs = require('fs'),validator=require('gltf-validator');
(async()=>{
const verified={};
for(const lod of ['LOD0','LOD1']){
  const base='GLB/'+lod+'/';
  for (const file of fs.readdirSync(base).filter(f=>f.endsWith('.glb')).sort()){
    const result=await validator.validateBytes(new Uint8Array(fs.readFileSync(base+file)));
    const {numErrors,numWarnings,numInfos,numHints,messages}=result.issues;
    verified[base+file]={numErrors,numWarnings,numInfos,numHints};
    if(numErrors||numWarnings)console.log(file,numErrors,numWarnings,messages.slice(0,1));
  }
}
fs.writeFileSync('Validation.json',JSON.stringify({version:validator.version(),reports:verified},null,2))
})();
