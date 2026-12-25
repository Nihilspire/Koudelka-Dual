// tools/sizzle: every "go to a room" call in every room's script, read off the player's own disc: node doors.js OUT.json   (KDROOT = the source folder)
// {doors: [{from, id, args, pos}], base: {room: {len, data, spare}}}: pos = where each argument sits in the script's section (negative: pushed as a minus),
// data = where the script's data begins, spare = [at, length] of the longest text in it, which states.py writes a door's name over in memory.
// What it writes is the disc's: it stays in KD_SHOOT, out of the source.
const fs=require('fs'),os=require('os'),A=process.env.KDROOT+'/app/assets',W=process.env.KOUDELKA_WORK||os.homedir()+'/koudelka-work',RH=require(A+'/menu/rahash.js'),KD=require(A+'/link/kdart.js'),KM=require(A+'/link/kdmap.js');
const M=JSON.parse(fs.readFileSync(process.env.KD_MAP||W+'/map.json')).rooms, u32=(b,p)=>(b[p]|b[p+1]<<8|b[p+2]<<16|b[p+3]<<24)>>>0;
(async()=>{const fd=fs.openSync(W+'/disc/disc1.chd','r'),size=fs.fstatSync(fd).size;
 const rd=async(o,l)=>{const b=Buffer.alloc(l),n=fs.readSync(fd,b,0,l,o);return new Uint8Array(b.buffer,b.byteOffset,n)};
 const d=await KD.iso((await RH.open(rd,size)).sec), doors=[], base={}, plain=(s,p)=>{let t='';while(s[p]&&t.length<60)t+=String.fromCharCode(s[p++]);return t};
 const all=Object.keys(d.files).filter(n=>/^MDT\//.test(n)).sort();
 for(const id in M){const nm=all.find(n=>n.split('/').pop().startsWith(M[id].file)); if(!nm)continue;
  const b=await d.read(nm), S=KM.sections(b), sec=b.subarray(S[2][0],S[2][0]+S[2][1]), sc=KM.script(sec); if(!sc)continue;
  const data=28+u32(sec,20), dl=u32(sec,24+u32(sec,20)); let spare=[0,0]; for(let p=data,q;p<data+dl;p=q+1){q=p;while(q<data+dl&&sec[q])q++;if(q-p>spare[1])spare=[p,q-p]}
  base[id]={len:sec.length,data,spare};
  for(const f of sc.fns)for(const it of f.items)if(it.k==='b'&&[12,13,14,15].includes(it.id)){
   let p=it.at+24, ok=1; const pos=[]; const back=v=>{ if(v&&v.s!==undefined){p-=5;ok=ok&&sec[p]===0x24;pos.unshift(p+1)} else if(typeof v==='number'){ if(sec[p-1]===0x30&&sec[p-6]===0x17&&(u32(sec,p-5)|0)===-v){p-=6;pos.unshift(-(p+1))} else {p-=5;ok=ok&&sec[p]===0x17&&(u32(sec,p+1)|0)===v;pos.unshift(p+1)} } else ok=0; };
   back(it.id); pos.length=0; for(let i=it.a.length-1;i>=0&&ok;i--)back(it.a[i]);
   doors.push({from:+id,id:it.id,args:it.a.map(v=>v&&v.s!==undefined?plain(sec,v.s):v),pos:ok?pos:null});}
 }
 fs.writeFileSync(process.argv[2],JSON.stringify({doors,base})); console.log(doors.length,'calls,',doors.filter(d=>!d.pos).length,'not placed');
})().catch(e=>{console.log(e);process.exit(1)});
