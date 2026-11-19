#!/usr/bin/env node
/*
把 export_deck.py 导出的每页 PNG 装成 PPTX：每页一张全幅图，讲稿进备注。字体和排版与 PDF 完全一致，页面上的字不能直接改。

用法：
  node png_to_pptx.js <PNG 目录> <输出.pptx> [讲稿.md] [标题] [作者]

PNG 目录里取所有 *_pNN.png，按页号排序。讲稿按 "P1｜标题" 起头分页（后面可跟"（40 秒）"），该行以下到下一个 P 之前的文字进第 1 页备注。
需要 pptxgenjs（沙箱已预装；本机 npm i pptxgenjs）。生成后可用 pptx skill 的 scripts/office/validate.py 校验。
*/
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const [dir, out, notesFile, title, author] = process.argv.slice(2);
if (!dir || !out) { console.error('用法：node png_to_pptx.js <PNG 目录> <输出.pptx> [讲稿.md] [标题] [作者]'); process.exit(1); }

const pages = fs.readdirSync(dir)
  .map(f => ({ f, m: f.match(/_p(\d+)\.png$/) }))
  .filter(x => x.m)
  .map(x => ({ file: path.join(dir, x.f), n: parseInt(x.m[1], 10) }))
  .sort((a, b) => a.n - b.n);
if (!pages.length) { console.error('目录里没有 *_pNN.png'); process.exit(1); }

const notes = {};
if (notesFile && fs.existsSync(notesFile)) {
  const txt = fs.readFileSync(notesFile, 'utf8');
  const re = /^P(\d+)｜[^\n]*\n([\s\S]*?)(?=^P\d+｜|^#|(?![\s\S]))/gm;
  let m;
  while ((m = re.exec(txt))) notes[parseInt(m[1], 10)] = m[2].trim();
}

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
if (title) pres.title = title;
if (author) pres.author = author;
for (const p of pages) {
  const s = pres.addSlide();
  s.background = { color: '0B0E11' };
  s.addImage({ path: p.file, x: 0, y: 0, w: 13.333, h: 7.5 });
  if (notes[p.n]) s.addNotes(notes[p.n]);
}
pres.writeFile({ fileName: out }).then(() =>
  console.log(`已写出 ${out}：${pages.length} 页，${Object.keys(notes).length} 页有备注`));
