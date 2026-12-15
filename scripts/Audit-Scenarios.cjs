const fs = require('fs');
const path = require('path');
const root = process.argv[2] || 'work/scenario/scenario';
const patchRoot = process.argv[3] || 'translation';
const rows = [], groups = {}, seen = new Set();
const patches = new Map();
for (const file of fs.readdirSync(patchRoot).filter(x => x.endsWith('.json'))) {
  const m = file.match(/^goto02-((?:op|ca|tu|ed|gr)[a-z0-9_]+?)(?:-part[0-9]+)?\.json$/);
  if (!m) continue;
  for (const p of JSON.parse(fs.readFileSync(path.join(patchRoot,file),'utf8'))) {
    const key = `${m[1]}:${p.scene}:${p.text}`;
    if (patches.has(key)) throw new Error(`Duplicate patch ${key}`);
    patches.set(key,p);
  }
}
const english = s => typeof s === 'string' && /[A-Za-z]/.test(s.replace(/%[^;]*;/g,''));
for (const file of fs.readdirSync(root).filter(x=>x.endsWith('.txt.scn.m.json')).sort()) {
  const base = file.replace('.txt.scn.m.json','');
  const group = base.match(/^(ca\d\d)/)?.[1] || base.match(/^[a-z]+/)?.[0] || 'other';
  const doc = JSON.parse(fs.readFileSync(path.join(root,file),'utf8'));
  let dialogue=0, englishDialogue=0, translated=0, englishTranslated=0, japaneseOnly=0, japaneseOnlyTranslated=0, selectEntries=0, choiceEntries=0, prompts=0, scenes=0;
  for (const [i,s] of (doc.scenes || []).entries()) {
    scenes++;
    if (english(s.selectInfo?.language?.[1]?.text)) prompts++;
    for (const item of s.selects || []) {
      if (english(item.language?.[1]?.text)) {
        selectEntries++;
        if (item.storage && item.language[1].text !== '{UNTRANSLATED}dummy') choiceEntries++;
      }
    }
    for (const [j,t] of (s.texts || []).entries()) {
      const v=t?.[1]?.[1];
      if (typeof v?.[1] !== 'string' || !v[1]) {
        const jp=t?.[1]?.[0]?.[1], key=`${base}:${i}:${j}`;
        if (typeof jp === 'string' && jp) {
          japaneseOnly++;
          if (patches.get(key)?.createEnglishSlot === true) { japaneseOnlyTranslated++; seen.add(key); }
        }
        continue;
      }
      dialogue++; if (english(v[1])) englishDialogue++;
      const key=`${base}:${i}:${j}`;
      if (patches.has(key)) { translated++; if(english(v[1])) englishTranslated++; seen.add(key); }
    }
  }
  const r={file:base,scenes,dialogue,englishDialogue,translated,englishTranslated,japaneseOnly,japaneseOnlyTranslated,choiceEntries,selectEntries,prompts}; rows.push(r);
  const g=groups[group] ||= {files:0,scenes:0,dialogue:0,englishDialogue:0,translated:0,englishTranslated:0,japaneseOnly:0,japaneseOnlyTranslated:0,choiceEntries:0,selectEntries:0,prompts:0};
  g.files++; for (const key of Object.keys(g).filter(x=>x!=='files')) g[key]+=r[key];
}
const unmatched=[...patches.keys()].filter(k=>!seen.has(k));
console.log(JSON.stringify({groups,totals:Object.values(groups).reduce((a,g)=>{for(const [k,v] of Object.entries(g))a[k]=(a[k]||0)+v;return a;},{}),unmatched,files:rows},null,2));
if(unmatched.length)process.exitCode=1;
