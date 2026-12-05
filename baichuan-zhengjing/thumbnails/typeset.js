// 用法：node typeset.js <底图.png> <A|B> <输出.png> [字体文件] [高亮色] [加粗像素，默认 2.5]
const { chromium } = require('playwright'); const path = require('path');
(async () => {
  const [bg, layout, out, font, hl, stroke] = process.argv.slice(2);
  const p = new URLSearchParams({ bg: 'file://' + path.resolve(bg), layout,
    l1: '决战二十一大', l2a: '习近平的', l2b: '钢铁雄心',
    hl: hl || (layout === 'B' ? '#E3201B' : '#FFD21F'), stroke: stroke || '2.5' });
  if (font) p.set('font', 'file://' + path.resolve(font));
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await pg.goto('file://' + path.resolve('templates/title_overlay.html') + '?' + p.toString());
  await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(500);
  await pg.screenshot({ path: out }); await b.close();
})();
