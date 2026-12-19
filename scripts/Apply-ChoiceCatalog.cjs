// Apply to an expendable unpacked copy. Validate every target before writing.
const fs=require('fs'), path=require('path');
const root=process.argv[2];
const catalogPath=process.argv[3] || path.join(__dirname,'../translation/goto02-ca01-choices.json');
if(!root) throw Error('Usage: node scripts/Apply-ChoiceCatalog.cjs <scenario-directory> [catalog.json]');
const catalog=JSON.parse(fs.readFileSync(catalogPath,'utf8'));
const cache=new Map();
function load(file){if(!cache.has(file))cache.set(file,JSON.parse(fs.readFileSync(path.join(root,file),'utf8')));return cache.get(file)}
const list=load('scenelist.scn.m.json');
let choices=0,prompts=0; const seen=new Set();
function setLanguage(v,text,speaker){
 if(!v || typeof v.text!=='string' || typeof v.searchtext!=='string' || typeof v.speechtext!=='string') throw Error('Unexpected language structure');
 v.text=text; if(typeof v.textlength==='number')v.textlength=text.length; v.searchtext=text.replace(/\\n/g,' '); v.speechtext=v.searchtext;
 if(speaker && typeof v.disp==='string')v.disp=speaker;
}
for(const row of catalog){
 if(!/^(?:ca01_(?:[0-9]{2}|mv[1-6]_0[1-3])|ca02_(?:[0-9]{2}|mv[1-4]_0[1-3]|mv5_0[1-5])|ca0[3456]_(?:[0-9]{2}|mv[1-6]_0[1-3])|tu_01|gr_(?:01_02|03_01|06_03))$/.test(row.file))throw Error('Invalid file '+row.file);
 const file=row.file+'.txt.scn.m.json',scene=load(file).scenes[row.scene];
 if(!scene||scene.label!==row.label||!Array.isArray(scene.selects)||scene.selects.length!==row.choices.length)throw Error('Scene mismatch '+row.file+':'+row.scene);
 const key=row.file+':'+row.label;if(seen.has(key))throw Error('Duplicate block '+key);seen.add(key);
 const entries=list.list.filter(x=>x.storage===row.file+'.txt'&&x.target===row.label);
 if(entries.length!==1 || !Array.isArray(entries[0].selects)||entries[0].selects.length!==row.choices.length)throw Error('Catalog mismatch '+key);
 row.choices.forEach((text,i)=>{
  const a=scene.selects[i],b=entries[0].selects[i];
  if(!a.storage||a.storage!==b.storage||a.target!==b.target||a.selidx!==b.selidx||a.language?.[1]?.text!==b.language?.[1]?.text)throw Error('Choice mismatch '+key+':'+i);
  if(typeof text!=='string'||!text.trim())throw Error('Empty choice '+key+':'+i);
  setLanguage(a.language[1],text);setLanguage(b.language[1],text);choices++;
 });
 if(row.prompt){setLanguage(scene.selectInfo?.language?.[1],row.prompt.translation,row.prompt.speaker);prompts++;}
}
for(const [file,doc] of cache) fs.writeFileSync(path.join(root,file),JSON.stringify(doc,null,2)+'\n');
console.log(`Applied ${choices} choices and ${prompts} prompts; matched ${choices} scenelist entries.`);
