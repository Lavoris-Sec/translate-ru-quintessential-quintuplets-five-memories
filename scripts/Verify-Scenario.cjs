const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const [src,dest]=process.argv.slice(2);
const files=d=>fs.readdirSync(d).filter(x=>x.endsWith(".scn.m.json")).sort();
const expected=files(src);
assert.equal(expected.length,360);
assert.deepEqual(files(dest),expected);
// PSB stores animation parameters as single precision. Keep strings and integer indices exact.
function read(file){
 return JSON.parse(fs.readFileSync(file,"utf8").replace(/^\uFEFF/,""),
   (k,v)=>typeof v==="number" && !Number.isInteger(v)?Math.fround(v):v);
}
for(const f of expected){
 assert.deepEqual(read(path.join(dest,f)),read(path.join(src,f)),f);
}
const narrow=read(path.join(__dirname,'rebuild/opening.json'));
const compact=s=>s.replace(/[А-Яа-яЁё](?=[а-яё])/gu,c=>narrow[c]||c);
const folder=path.join(__dirname,'../translation');
const docs=new Map(),seen=new Set();
let choices=0,prompts=0;
function scene(n,i){
 if(!docs.has(n)) docs.set(n,read(path.join(dest,n+'.txt.scn.m.json')).scenes);
 return docs.get(n)[i];
}
const list=read(path.join(dest,'scenelist.scn.m.json')).list;
function verifyChoices(n,s,values){
 const entries=list.filter(r=>r.storage===n+'.txt' && r.target===s.label);
 assert.equal(entries.length,1,n);
 for(const group of [s,entries[0]]){
  assert.equal(group.selects.length,values.length);
  group.selects.forEach((v,i)=>{
   const en=v.language[1];
   assert.equal(en.text,values[i],n);
   assert.equal(en.textlength,values[i].length,n);
   assert.equal(en.searchtext,values[i].replace(/\\n/g,' '),n);
   assert.equal(en.speechtext,en.searchtext,n);
  });
 }
 choices+=values.length;
}
for(const f of fs.readdirSync(folder).filter(f=>/^goto02-.*\.json$/.test(f))){
 for(const r of read(path.join(folder,f))){
  if(r.choices){
   const s=scene(r.file,r.scene);
   verifyChoices(r.file,s,r.choices);
   if(r.prompt){
    const l=s.selectInfo.language[1];
    if(r.file==='tu_01' && r.scene===1){
     assert.equal(l.searchtext,r.prompt.translation);
     assert.equal(l.speechtext,r.prompt.translation);
     assert.equal(l.text,compact(r.prompt.translation));
    }else assert.equal(l.text,r.prompt.translation);
    if(r.prompt.speaker)assert.equal(l.disp,r.prompt.speaker);
    prompts++;
   }
  }else{
   const n=f.split('-')[1].split('.')[0],id=[n,r.scene,r.text].join(':');
   assert(!seen.has(id),id);
   seen.add(id);
   const [speaker,text]=scene(n,r.scene).texts[r.text][1][1];
   assert.equal(text,id==='op_01_01:3:0'?compact(r.translation):r.translation,id);
   assert(text.trim(),id);
   if(r.speaker)assert.equal(speaker,r.speaker,id);
   assert(!/[а-яё][a-z]|[a-z][а-яё]/iu.test(text.replace(/\\n/g,' ')),id);
  }
 }
}
verifyChoices('op_01_01',scene('op_01_01',2),['Признаться Итике','Признаться Нино','Признаться Мику','Признаться Ёцубе','Признаться Ицуки','Никому не признаваться']);
assert.deepEqual([seen.size,choices,prompts],[21556,624,134]);
console.log("Verified",expected.length,"documents,",seen.size,"lines,",choices,"choices,",prompts,"prompts");
