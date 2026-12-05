// 在底图上排两行标题（底图任意分辨率，按 1280x720 坐标排版，DSF=3 输出 3840x2160）
// 用法: DSF=3 STROKE=2.2 node title.js <bg.png> <out.png> <13|14>
// 13 = 蓝色标题框版式，14 = 黑色撕纸标题框版式（第 8 期定稿用 14）。标题文字在下面 HTML 里改。
const {chromium}=require('playwright');
const path=require('path');
const FONTDIR=path.resolve(__dirname,'../node_modules/@fontsource/noto-sans-sc/files');
const [,,bg,out,mode]=process.argv;
const cfg={
 '13':{w:900,size1:100,size2:92,ls1:14,ls2:2,y1:462,y2:572,cx:640},
 'clean':{w:900,size1:88,size2:90,ls1:20,ls2:8,y1:500,y2:592,cx:640,stroke:2.2},
 '14':{w:900,size1:84,size2:86,ls1:22,ls2:8,y1:505,y2:590,cx:640}}[mode];
const html=`<html><head><style>
@font-face{font-family:N;src:url(file://${FONTDIR}/noto-sans-sc-chinese-simplified-${cfg.w}-normal.woff2)}
body{margin:0;width:1280px;height:720px;background:url(file://${path.resolve(bg)}) 0 0/1280px 720px}
.l{position:absolute;left:0;width:1280px;text-align:center;font-family:N;font-weight:${cfg.w};color:#fff;white-space:nowrap;line-height:1;
 text-shadow:0 4px 6px rgba(0,0,0,.55);-webkit-text-stroke:\${cfg.stroke||0}px currentColor;paint-order:stroke fill}
.r{color:#FE351E}
.ex{margin-left:-.1em;margin-right:-.42em}
</style></head><body>
<div class=l style="top:${cfg.y1}px;font-size:${cfg.size1}px;letter-spacing:${cfg.ls1}px;text-indent:${cfg.ls1}px">决战二十一大</div>
<div class=l style="top:${cfg.y2}px;font-size:${cfg.size2}px;letter-spacing:${cfg.ls2}px">习近平的<span class=r>钢铁雄心<span class=ex>！</span></span></div>
</body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720},deviceScaleFactor:Number(process.env.DSF||1)});
require('fs').writeFileSync(path.resolve(path.dirname(out),'_title_'+mode+'.html'),html);await p.goto('file://'+path.resolve(path.dirname(out),'_title_'+mode+'.html'),{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);console.log(await p.evaluate(()=>[...document.fonts].map(f=>f.status).join(',')));
await p.screenshot({path:out});await b.close();})();
