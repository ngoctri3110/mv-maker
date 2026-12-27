// Render an exact excerpt of a saved public article at the publisher's layout.
// Only archived HTML and styles are served. No site JS, network, cookies or local-file URLs.
import fs from 'node:fs';
import path from 'node:path';
import {chromium} from 'playwright-core';

const root = path.resolve(process.argv[2]);
const jobs = JSON.parse(fs.readFileSync(path.join(root,'excerpts.json'),'utf8'));
const chrome = [process.env.CHROME_PATH, chromium.executablePath(),
  ...['ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'].flatMap(k =>
    ['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'].map(p=>path.join(process.env[k]||'',p))),
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium'
].find(f=>f && fs.existsSync(f));
if (!chrome) throw Error('Set CHROME_PATH to an installed Chromium executable.');
const browser = await chromium.launch({executablePath:chrome, headless:true, args:['--disable-background-networking']});
try {
  for (const [id,{archive,quote,width=1080,context=0}] of Object.entries(jobs)) {
    if (![id,archive].every(k=>/^[a-z0-9_-]+$/i.test(k))) throw Error('Invalid excerpt id');
    const doc = JSON.parse(fs.readFileSync(path.join(root,archive+'.json'),'utf8'));
    const url = new URL(doc.url);
    if(url.protocol !== 'https:') throw Error('Use an HTTPS article URL');
    const page = await browser.newPage({javaScriptEnabled:false, serviceWorkers:'block',
      viewport:{width,height:900},deviceScaleFactor:3});
    await page.route('**/*',route=>{
      const req=route.request();
      if(req.url()===url.href && req.isNavigationRequest() && req.frame()===page.mainFrame())
        return route.fulfill({body:fs.readFileSync(path.join(root,archive+'.html')),contentType:'text/html; charset=utf-8',
          headers:{'Content-Security-Policy':"default-src 'none'; style-src https: 'unsafe-inline'; frame-src 'none'; script-src 'none'"}});
      if(req.resourceType()==='stylesheet' && Object.hasOwn(doc.styles,req.url()))
        return route.fulfill({body:doc.styles[req.url()],contentType:'text/css'});
      return route.abort();
    });
    await page.goto(url.href);
    const box=await page.evaluate(needle=>{
      const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
      for(let node; (node=walker.nextNode());) {
        const pos=node.data.indexOf(needle);
        if(pos<0) continue;
        const range=document.createRange();
        range.setStart(node,pos);range.setEnd(node,pos+needle.length);
        const r=range.getBoundingClientRect();
        if(r.width<4 || r.height<5 || r.left<0 || r.right>innerWidth) continue;
        return {x:r.left,y:r.top+scrollY,w:r.width,h:r.height,
          lines:Array.from(range.getClientRects(),b=>[b.left-r.left,b.top-r.top,b.width,b.height])};
      }
    },quote);
    if(!box) throw Error(id+': exact visible text not found');
    const pad=Math.min(320,Math.max(0,context));
    const clip={x:Math.max(0,Math.floor(box.x-pad)),y:Math.max(0,Math.floor(box.y-pad))};
    clip.width=Math.min(width-clip.x,Math.ceil(box.x+box.w+pad-clip.x));
    clip.height=Math.ceil(box.y+box.h+pad-clip.y);
    const png=await page.screenshot({clip,fullPage:true,animations:'disabled'});
    const target=path.join(root,id);
    fs.writeFileSync(target+'.png',png,{flag:'wx'});
    fs.writeFileSync(target+'.source.json',JSON.stringify({url:url.href,quote,lines:box.lines.map(row=>
      row.map((n,i)=>(n+(i===0?box.x-clip.x:i===1?box.y-clip.y:0))*3))},null,2),{flag:'wx'});
    console.log(id,clip.width,clip.height);
    await page.close();
  }
} finally {await browser.close();}
