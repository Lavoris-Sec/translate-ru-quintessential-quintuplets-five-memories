'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const sha=x=>typeof x==='string'?crypto.createHash('sha256').update(x,'utf8').digest('hex'):null;
const root=process.argv[2];if(!root)throw Error('Usage: node Apply-ConfessionChoices.cjs <isolated unpacked scenario directory>');
const scenePath=path.join(root,'op_01_01.txt.scn.m.json'),listPath=path.join(root,'scenelist.scn.m.json');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''));
const doc=read(scenePath),list=read(listPath),scene=doc.scenes[2];
const entries=list.list.filter(e=>e.storage?.toLowerCase()==='op_01_01.txt'&&e.target==='*dummyselect1');
const jp=["052bca3a5e3c5b875315543712878c771b5380690be14653dbce0375710a68f1","27b7dc76c6288791840452bd4eeeb9e3f83ae628184893049a3d2d16ca1df6e2","04755c1bf6b8de2396a44c33f8b510c4bd9f2e6ab5c141621931a3164a95da8b","6975a67873c5896ea949865a1f1a9197bc90aa079c6f4fe48578ba85c5feca15","9d9aababc779c8a274196dc883032eb2cb7567a451e5f1588cc046bb666fb54b","2416483cccf7a21b660b4686d6bb4d7aa9838b5b55e19203aaf72b4be0f7701a"];
const en=["ee07c73b9427279118873e2f834a94a714660fd3c167f92bb1a089c10b28f84a","9ab9e0d5c7431434cdbbb207e6779b6fa60015f18cf3990fb0cab1d11695e84c","26e42b6112d15bfc7f936e44ceb2515e60c78f266a8c1c358aab3f6e0a880a67","d1c872a4a6be1ea3bc6da88064617f386f7fcbff8fc25736fca0ad3fc8b2713b","35c081785a3752389157a07275c5572b4bcc41e7b73a9f156a310468ff3b4c99","6f410f41d8f5d06311875355e8faf3fada90f3b4ac70f3506250fd87783486af"];
const ru=['Признаться Итике','Признаться Нино','Признаться Мику','Признаться Ёцубе','Признаться Ицуки','Никому не признаваться'];
if(scene.label!=='*dummyselect1'||scene.selectInfo?.type!=='kokuhaku'||entries.length!==1||scene.selects.length!==6||entries[0].selects.length!==6)throw Error('Unexpected confession layout');
for(const set of [scene.selects,entries[0].selects])set.forEach((v,i)=>{
 if(sha(v.text)!==jp[i]||v.exp!=='f.select_heroine='+(i+1)||v.render!==1||v.selidx!==i||v.storage||v.target)throw Error('Confession metadata mismatch '+i);
 const l=v.language?.[1];if(!l||!['text','speechtext','searchtext'].every(k=>sha(l[k])===en[i]||l[k]===ru[i]))throw Error('Confession language fields mismatch '+i);
 for(const k of ['text','speechtext','searchtext'])l[k]=ru[i];l.textlength=ru[i].length;
});
for(const [f,d] of [[scenePath,doc],[listPath,list]])fs.writeFileSync(f,JSON.stringify(d,null,2)+'\n');
console.log('Updated six confession choices in scene and scenelist.');
