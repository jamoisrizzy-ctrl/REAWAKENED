// Run from the city directory with Node 20+ and pngjs 7.
// node build.cjs [--unpack]     node build.cjs --unpack-only
const fs = require('node:fs');
const { PNG } = require('pngjs');
const { materials } = require('./manifest.json');
const read = path => PNG.sync.read(fs.readFileSync(path));
const clamp = (n, lo=0, hi=1) => Math.min(hi, Math.max(lo,n));
const mix = (a,b,t) => a+(b-a)*t;
const smooth = (a,b,x) => {
  const t = clamp((x-a)/(b-a));
  return t*t*(3-2*t);
};
const N = 256;
const at = (x,y) => (x&255)+((y&255)<<8);
const field = fn => Float64Array.from({length:N*N}, (_,i)=>fn(i,i&255,i>>8));
function write(path, pixel, size=N, gray=false){
  const img = new PNG({width:size,height:size});
  for(let i=0;i<size*size;i++){
    const rgb = pixel(i,i%size,Math.floor(i/size));
    for(let k=0;k<3;k++) img.data[i*4+k] = clamp(Math.round(rgb[k]),0,255);
    img.data[i*4+3]=255;
  }
  fs.writeFileSync(path,PNG.sync.write(img,{colorType:gray?0:2,deflateStrategy:0}));
}

// Quilt a 64 px overlap through similar texels. The second cut is a
// closed path so it also preserves continuity of the first one.
function quilt(path){
  const {width:w,height:h,data} = read(path);
  if(w!==320||h!==320) throw Error('Expected 320 px square source');
  let pixels = Array.from({length:w*h},(_,i)=>Array.from(data.subarray(i*4,i*4+3)));
  for(const rows of [320,256]){
    const error = (x,y) => {
      const a=pixels[y*w+x], b=pixels[y*w+N+x];
      return a.reduce((e,v,c)=>e+Math.abs(v-b[c]),0);
    };
    const path = new Int16Array(rows), prev = new Int16Array(rows*64);
    let costs = new Float64Array(64);
    for(let y=0;y<rows;y++){
      const next = new Float64Array(64).fill(Infinity);
      for(let x=4;x<60;x++){
        if(rows===N && y===0 && x!==32) continue;
        let from=x;
        for(const s of [x-1,x+1]) if(costs[s]+2<costs[from]) from=s;
        prev[y*64+x]=from;
        next[x]=error(x,y)+costs[from]+2*Math.abs(x-from);
      }
      costs=next;
    }
    let x=rows===N?32:costs.indexOf(Math.min(...costs));
    for(let y=rows-1;y>=0;y--){path[y]=x; x=prev[y*64+x];}
    const result = [];
    for(let y=0;y<rows;y++) for(let x=0;x<N;x++){
      const a=pixels[y*w+x], b=pixels[y*w+x+N];
      const t=smooth(-2,2,x-path[y]);
      result[x*rows+y] = t===1?a:a.map((v,k)=>mix(b[k],v,t));
    }
    pixels=result;
  }
  return pixels;
}
function blur(input,r,ry=r){
  for(const axis of [0,1]){
    const a = input;
    if(axis) r=ry;
    input=field((i,x,y)=>{
      let total=0;
      for(let d=-r;d<=r;d++) total+=a[axis?at(x,y+d):at(x+d,y)];
      return total/(2*r+1);
    });
  }
  return input;
}
function random(x,y,seed){
  let z=Math.imul(x,1597334677)^Math.imul(y,3812015801)^Math.imul(seed,2798796415);
  z=Math.imul(z^(z>>>16),2246822507);
  z=Math.imul(z^(z>>>13),3266489909);
  return ((z^(z>>>16))>>>0)/2147483648-1;
}
// target sRGB, detail gain, broad variation retained, micro relief, roughness
const recipes = [
  [[146,144,138],1.01,.47,.013,203],
  [[78,77,74],1.02,.34,.014,191],
  [[134,72,56],.72,.29,.012,208],
  [[188,164,132],1.16,.30,.018,213],
  [[210,209,203],1.24,.72,.015,188],
  [[54,59,65],1.27,.45,.004,112],
  [[184,188,190],.91,.50,.002,116],
  [[137,131,120],.88,.39,.012,221],
  [[209,203,188],1.32,.75,.004,78],
  [[105,134,154],.97,.34,.012,176],
  [[158,151,140],.71,.33,.008,180],
  [[161,166,168],1.25,.54,.003,134]
];
function build({id,source,maps}){
  const [tint,gain,broad,relief,baseRough] = recipes[id-1];
  let surface = quilt(source);
  // Disperse isolated marks with decorrelated samples from the same torus.
  const weights = {2:.38,3:.50,4:.32,6:.24,8:.22,10:.34,11:.46};
  if(weights[id]){
    const s=surface;
    surface = s.map((rgb,i)=>{
      const x=i&255,y=i>>8;
      const b=s[at(177-x,y+113)], c=s[at(x+85,57-y)];
      return rgb.map((a,k)=>mix(a,.58*b[k]+.42*c[k],weights[id]));
    });
  }
  const mean = tint.map((_,c)=>surface.reduce((sum,rgb)=>sum+rgb[c],0)/N/N);
  const luma = field(i=>surface[i].reduce((s,v,c)=>s+(v-mean[c])*[.26,.63,.11][c],0));
  const fine = blur(luma,1), local=blur(luma,4), macro=blur(blur(luma,12),10);
  const grain = field((_,x,y)=>random(x,y,id));
  const wear = blur(grain,1);
  const run = blur(grain,1,24), streak=blur(run,1,14);
  const shifted = field((i,x,y)=>luma[at(x+77,y+143)]);
  const height = new Float64Array(N*N), cavity=height.slice(), rough=height.slice(), metal=height.slice();
  write(maps.baseColor,(i,x,y)=>{
    const v=luma[i], hi=v-fine[i], mid=fine[i]-local[i], g=grain[i], w=wear[i];
    let delta=gain*(v-(1-broad)*macro[i])+hi*.12;
    if(id===2) delta+=115*streak[i]+39*run[i]-.54*(local[i]-macro[i]);
    if(id===4) delta+=.34*shifted[i]-.48*(local[i]-macro[i]);
    if(id===3||id===11) delta+=.46*shifted[i]+5*g;
    if(id===6) delta+=26*run[i];
    let rgb=tint.map((t,c)=>t+delta+.83*(surface[i][c]-mean[c]-v));
    let h=relief*(hi+mid*.82+.25*(local[i]-macro[i]));
    let r=baseRough-.38*hi-.7*mid-.6*local[i]+g*4, m=0, occ=0;
    const adjust = value=>{rgb=rgb.map(c=>c+value);};
    const blend = (color,t)=>{rgb=rgb.map((c,k)=>mix(c,color[k],t));};
    if([1,2,4,5,8].includes(id)){
      const pit=smooth(18,56,-hi-mid);
      h-=.38*pit;
      r+=17*pit;
      occ+=27*pit;
      if(id===5){
        const flake=smooth(13,39,-v);
        h-=.38*flake;
        r+=22*flake;
      }
    }
    if(id===10){
      // Lost blue pigment exposes warmer, recessed undercoat.
      const chip=smooth(-39,-14,surface[i][0]-surface[i][2]);
      adjust(-12*chip);
      h-=.42*chip;
      r+=39*chip;
      occ+=14*chip;
    }
    if([3,6,9,11].includes(id)){
      const brick=id===3, panel=id===6, tile=id===9;
      const cols=brick?6:tile?8:panel?4:3;
      const rows=brick?16:tile?8:panel?2:6;
      const row=(y+5.5)*rows/N, j=Math.floor(row);
      const col=(x+9.5)*cols/N+(brick?(j%2)*.5:0), k=Math.floor(col);
      const a=random(k%cols,j%rows,31), b=random(k%cols,j%rows,17);
      const dx=(.5-Math.abs(col-k-.5))*N/cols;
      const dy=(.5-Math.abs(row-j-.5))*N/rows;
      let d=Math.min(dx,dy);
      if(brick){
        d+=.31*g+.74*w+.009*hi-.35*Math.max(0,1-Math.abs(dx-dy));
        const joint=smooth(1.76,.49,d);
        adjust(12*a+3*b);
        rgb[0]+=6*b;
        rgb[2]-=4*b;
        blend([116+12*g+16*w,108+12*g+16*w,97+12*g+16*w],joint);
        h=mix(h+.18*a,-1.48+.21*g+.28*w,smooth(2.52,.34,d));
        r=mix(r,221+12*g,joint); occ=joint*52;
      }else if(panel){
        const joint=smooth(1.52,.4,d);
        adjust(1.3*a);
        blend([24,26,28],joint);
        h+=.08*a-1.35*smooth(2.62,.1,d);
        r+=a*8+joint*57;
        occ=joint*102;
        // Powder coat is a dielectric. Expose metal only at scuffs.
        m=230*smooth(15,35,hi)*(1-joint);
      }else{
        d+=tile? .13*w:.2*g+.23*w;
        const joint=smooth(tile?1.15:1.22,tile? .12:.16,d);
        const dirt=smooth(4,.5,d)*clamp(.48+.8*w-.032*mid+.16*g);
        adjust((tile?5:6)*a-dirt*(tile?38:19));
        const grout=(tile?126:84)+11*g+16*w;
        blend([grout+3,grout,grout-7],joint);
        h=mix(h+.12*a,-(tile? .73:1.01)+.1*g,smooth(tile?2.1:1.84,.02,d));
        r=mix(r+a*9+dirt*38,211+14*g,joint);
        occ=joint*(tile?47:78);
      }
    }
    if(id===7){
      m=245-65*smooth(23,60,-v);
      r+=-.55*v+19*w;
    }
    if(id===12){
      const phase=2*Math.PI*(x+.5)/32;
      const trough=(1-Math.cos(phase))/2;
      const rust=smooth(-2,32,surface[i][0]-surface[i][2]);
      h+=3.95*Math.cos(phase)-.2*rust;
      m=mix(224,0,rust);
      r+=63*rust+14*trough;
      occ+=26*trough;
      blend([133,77,41],rust*.53);
      adjust(-5*trough);
    }
    height[i]=h; rough[i]=clamp(r,39,246); metal[i]=m; cavity[i]=occ;
    return rgb;
  });
  const wide=blur(height,2);
  write(maps.normal,(i,x,y)=>{
    // Image y increases down the page, tangent +Y points up.
    const dx=(height[at(x-1,y)]-height[at(x+1,y)])*.5;
    const dy=(height[at(x,y+1)]-height[at(x,y-1)])*.5;
    const s=127.5/Math.hypot(dx,dy,1);
    return [127.5+dx*s,127.5+dy*s,127.5+s];
  });
  write(maps.orm,i=>[255-cavity[i]-Math.max(0,wide[i]-height[i])*54,rough[i],metal[i]]);
}

for(const mat of materials){
  if(!process.argv.includes('--unpack-only')) build(mat);
  if(process.argv.includes('--unpack')||process.argv.includes('--unpack-only')){
    const {data}=read(mat.maps.orm);
    for(const [k,name] of [[1,'roughness'],[2,'metalness']]){
      if(k===2&&!data.some((v,i)=>i%4===2&&v)) continue;
      fs.mkdirSync('roblox',{recursive:true});
      write('roblox/'+mat.slug+'-'+name+'.png',i=>Array(3).fill(data[i*4+k]),N,true);
    }
  }
}
