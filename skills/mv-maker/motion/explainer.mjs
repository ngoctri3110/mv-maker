// Original templates run only from the pinned source catalog, never from project paths or URLs.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const vendor = path.resolve(root, '../../../vendor/explainer-video');
const three = new Set([
  'build/three.module.js', 'examples/jsm/environments/RoomEnvironment.js',
  'examples/jsm/geometries/RoundedBoxGeometry.js', 'examples/jsm/objects/MarchingCubes.js',
  'examples/jsm/utils/BufferGeometryUtils.js'
]);
let manifest;
const verified = new Map();
function source(file) {
  if (verified.has(file)) return verified.get(file);
  if (!Object.hasOwn(manifest.files, file)) throw Error('Unlisted module '+file);
  const bytes = fs.readFileSync(path.join(vendor,file));
  if (createHash('sha256').update(bytes).digest('hex') !== manifest.files[file])
    throw Error('Source digest mismatch: '+file);
  const text = bytes.toString('utf8');
  verified.set(file,text);
  return text;
}

export async function openTemplate(browser, job) {
  manifest ??= JSON.parse(fs.readFileSync(path.join(vendor,'catalog.json'),'utf8'));
  const cfg = job.scene;
  const id = cfg.style.slice('explainer:'.length);
  const entry = manifest.styles.find(s => s.id === id);
  if (!entry) throw Error('Unknown Explainer template '+id);
  const file = 'styles/'+id+'/demo/index.html';
  let html = source(file);
  // Shot-specific plates for the morning-flight preview. No project code is loaded.
  const laptop = id === 'macbook-3d-showcase' && ['sleep','booking'].includes(job.laptopPlate);
  if (laptop) {
    if (job.laptopPlate === 'booking' && (!Array.isArray(cfg.items) || cfg.items.length !== 3))
      throw Error('Booking display needs a title, date and button label');
    const marker = 'laptop.updateScreen((g,w,h)=>drawScreen(g,w,h,t));';
    if (!html.includes(marker)) throw Error('Laptop screen adapter out of date');
    html = html.replace(marker, 'laptop.updateScreen((g,w,h)=>window.flightDisplay(g,w,h,t));')
      .replace('#ECEAE6','#10192B').replace('#F5F3EF','#101A2B').replace('#E7E5E0','#1B2A41')
      .replace(/const wideShift = [^;]+;/,'const wideShift = 0.03;')
      .replace('if (act===1) return;', 'if (window.flightDisplay) return;');
  }
  if (id === 'aviation-design-chronicle' && job.cabinSky === true) {
    if (!html.includes('g.drawImage(crags,')) throw Error('Cabin adapter out of date');
    html = html.replace(/g\.drawImage\(crags,[^;]*;/g,'');
  }
  if (cfg.prediction) {
    // Substitute fixed expressions in the reviewed source. All user copy/numbers stay in structured data.
    const edits = [
      ['const words = ["The", "river", "broke", "its"];','const words = window.mvPrediction.tokens;'],
      ['const outcomes = ["banks", "dam", "record", "levee"];','const outcomes = window.mvPrediction.outcomes;'],
      ['const logits = [2.89, 1.25, 0.81, 0.22];','const logits = window.mvPrediction.weights.map(Math.log);'],
      ['label("The river",','label(words.slice(0,2).join(" "),'],
      ['label("broke its",','label(words.slice(2).join(" "),'],
      ['label("banks",','label(outcomes[0],'],
      ['["“its”", "draws context from", "“river”"]','[words[3], "draws context from", words[1]]']
    ];
    for (const [old,next] of edits) {
      if (!html.includes(old)) throw Error('Prediction adapter out of date for '+id);
      html=html.replace(old,next);
    }
  }
  if (cfg.palette) {
    const lookup = new Map(entry.palette.map((color,i) => [color.toLowerCase(),cfg.palette[i]]));
    html = html.replace(/#[0-9a-f]{6}\b/gi, color => {
      const next = lookup.get(color.toLowerCase());
      return /^#[0-9a-f]{6}$/i.test(next) ? next : color;
    });
  }
  const portrait = job.height > job.width;
  const page = await browser.newPage({viewport:portrait ? {width:1080,height:1920} : {width:1920,height:1080},
    serviceWorkers:'block'});
  const errors = [];
  page.on('pageerror', e=>errors.push(e.message));
  try {
    if (laptop) {
      await page.addInitScript(({mode,labels})=>{
        window.flightDisplay=(g,w,h,t)=>{
          g.save();g.scale(w/1000,h/610);
          const ramp=g.createLinearGradient(0,0,820,620);
          ramp.addColorStop(0,'#182C47');ramp.addColorStop(1,'#03060C');
          g.fillStyle=ramp;g.fillRect(0,0,1000,610);
          if(mode==='booking'){
            g.textBaseline='middle';g.textAlign='left';
            const label=(x,y,text,size,color='#ffffff')=>{
              g.font='bold '+size+'px Arial';g.fillStyle=color;g.fillText(text,x,y,850);
            };
            for(let j=0;j<3;j++){
              g.fillStyle=['#f9837d','#ffc654','#63e4ce'][j];
              g.beginPath();g.arc(48+j*28,38,8,0,2*Math.PI);g.fill();
            }
            label(63,144,labels[0],44);
            g.fillStyle='#253C57';g.fillRect(63,212,860,111);
            label(100,269,'SGN',55);label(413,269,'→',50,'#82D2FF');label(724,269,'HAN',55);
            g.strokeStyle='#78C6ED';g.lineWidth=3;g.strokeRect(63,369,454,94);
            const n=Math.min(labels[1].length,Math.max(0,Math.floor((t-5.63)*7)));
            label(91,419,labels[1].slice(0,n)+'|',36);
            g.fillStyle=t>7.08?'#FFC56F':'#76E7CF';g.fillRect(554,369,369,94);
            label(657,419,labels[2],35,'#07152A');
            const x=388+362*Math.min(1,Math.max(0,(t-6.38)*1.5));
            g.beginPath();g.moveTo(x,441);g.lineTo(x+13,499);g.lineTo(x+23,470);g.lineTo(x+50,468);g.closePath();
            g.fillStyle='#fff';g.fill();g.strokeStyle='#0B1528';g.stroke();
          }
          g.restore();
        };
      },{mode:job.laptopPlate,labels:cfg.items||[]});
    }
    if (cfg.prediction) await page.addInitScript(data=>{window.mvPrediction=data;}, cfg.prediction);
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== 'https://mv.local') return route.abort();
      const name = url.pathname.slice(1);
      if (name === file) return route.fulfill({contentType:'text/html; charset=utf-8', body:html,
        headers:{'Content-Security-Policy':"default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src 'self' data:; connect-src 'none'"}});
      if (name.startsWith('core/runtime/') && Object.hasOwn(manifest.files,name)) {
        try { return route.fulfill({contentType:'text/javascript',body:source(name)}); }
        catch (err) { errors.push(err.message); return route.abort(); }
      }
      const prefix = 'node_modules/three/';
      if (name.startsWith(prefix) && three.has(name.slice(prefix.length)))
        return route.fulfill({path:path.join(root,name),contentType:'text/javascript'});
      if (name === 'face.ttf' && fs.existsSync(path.resolve(root,'../fonts/BeVietnamPro-ExtraBold.ttf')))
        return route.fulfill({path:path.resolve(root,'../fonts/BeVietnamPro-ExtraBold.ttf'),contentType:'font/ttf'});
      errors.push('Unlisted request '+name);
      return route.abort();
    });
    if (cfg.mode === 'adapt' || cfg.replace) {
      await page.addInitScript(({adapt, replacements})=>{
        const p = CanvasRenderingContext2D.prototype;
        for (const method of ['fillText','strokeText','measureText']) {
          const native = p[method];
          p[method] = function(text,...args) {
            if (adapt && method !== 'measureText' && this.canvas.id !== 'mv-overlay') return;
            const key = String(text);
            const changed = replacements && Object.hasOwn(replacements,key);
            return native.call(this,changed ? replacements[key] : text,...args);
          };
        }
      }, {adapt:cfg.mode==='adapt', replacements:cfg.replace});
    }
    const query = new URLSearchParams({capture:'1',aspect:portrait?'9:16':'16:9'});
    if (cfg.payload) query.set('payload',Buffer.from(JSON.stringify(cfg.payload)).toString('base64url'));
    await page.goto('https://mv.local/'+file+'?'+query,{waitUntil:'load',timeout:30000});
    if (errors.length) throw Error(errors.join(', '));
    await page.waitForFunction(()=>window.READY && window.STAGE && window.seekTo, null, {timeout:15000});
    await page.evaluate(prepare, {...job, hasFont:fs.existsSync(path.resolve(root,'../fonts/BeVietnamPro-ExtraBold.ttf'))});
    return {page,errors};
  } catch (e) {
    await page.close();
    throw Error(id+': '+e.message+' '+errors.join('; '));
  }
}

// Runs in the isolated document. Capture the GL layer and canvas together, at the requested resolution.
async function prepare(job) {
  const {scene:cfg, width, height, fps, frames, features, lines, start} = job;
  const stage = window.STAGE;
  const {W,H} = stage;
  const out = document.createElement('canvas');
  out.id='mv-overlay';
  out.width=width; out.height=height;
  const ctx = out.getContext('2d', {alpha:false});
  const fill = Math.max(width/W,height/H);
  const dw = W*fill, dh = H*fill;
  const [from,to] = cfg.source_range || [0,window.DUR];
  if (from<0 || from>=to || to>window.DUR+.001) throw Error('Invalid source_range for '+window.DUR+'s template');
  const layers = [...stage.wrapper.querySelectorAll('canvas')];
  const camera = cfg.camera || {};
  const adapt = cfg.mode === 'adapt';
  if (adapt && job.hasFont) document.fonts.add(await new FontFace('MV','url(/face.ttf)', {weight:'800'}).load());
  const base = 1080/Math.min(width,height);
  const w = width*base, h = height*base;
  function label(copy,x,y,limit,maxH,size,color) {
    if (!copy) return;
    const words=String(copy).trim().split(/\s+/);
    for (;size>=22;size-=2) {
      ctx.font='800 '+size+'px MV, Arial, sans-serif';
      const rows=[''];
      for (const word of words) {
        const k=rows.length-1;
        const row=(rows[k]+' '+word).trim();
        if (rows[k] && ctx.measureText(row).width>limit) rows.push(word);
        else rows[k]=row;
      }
      if (rows.length*size*1.3>maxH || rows.some(s=>ctx.measureText(s).width>limit)) continue;
      ctx.fillStyle=color;
      rows.forEach((row,i)=>ctx.fillText(row,x,y+(i-(rows.length-1)/2)*size*1.3));
      return;
    }
    throw Error('Text does not fit '+cfg.style+'; shorten the copy or split the scene');
  }
  const nativeText = new Set();
  window.mvLabels = nativeText;
  window.paint = i => {
    const t = i/fps;
    const p = job.inspect ? (i+.5)/frames : job.poster ? (job.position ?? .4) :
      Math.min(1, (t+(job.offset||0))/(job.span||frames/fps));
    window.seekTo(Math.min(window.DUR-.001,from + p*(to-from)));
    if (job.inspect) for (const box of stage.frameTexts) nativeText.add(box.text);
    const [beat,bass] = features[i];
    const pulse = cfg.react==='beat' ? beat : cfg.react==='bass' ? bass : 0;
    const [a,b] = camera.zoom || [1,1];
    const z = a+(b-a)*p+.025*pulse;
    const [dx,dy]=camera.pan || [0,0];
    ctx.setTransform(1,0,0,1,0,0);
    ctx.fillStyle=stage.meta.bg || '#101217';
    ctx.fillRect(0,0,width,height);
    for (const layer of layers) {
      const x = (width-dw*z)*(.5+dx*(p-.5)), y = (height-dh*z)*(.5+dy*(p-.5));
      ctx.drawImage(layer,x,y,dw*z,dh*z);
    }
    if (adapt) {
      const cue=lines.find(l=>l.start<=start+t && start+t<l.end);
      const word=cue?.words?.find(o=>o[1]<=start+t && start+t<o[2]);
      const title=word?.[0] || cue?.text || cfg.title;
      const items=cfg.items || [];
      const band=items.length ? .62 : .69;
      const accent=cfg.accent || '#92F5CD';
      ctx.setTransform(1/base,0,0,1/base,0,0);
      const gradient=ctx.createLinearGradient(0,h*(band-.18),0,h);
      gradient.addColorStop(0,'rgba(6,10,20,0)');
      gradient.addColorStop(.46,'rgba(6,10,20,.92)');
      gradient.addColorStop(1,'#060a14');
      ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h);
      ctx.textAlign='left';ctx.textBaseline='middle';
      const x=.073*w;
      const enter=1-Math.pow(1-Math.min(1,t*4.5),3);
      const y=h*(band+.056)+14*(1-enter);
      if (cfg.kicker) label(cfg.kicker,x,y-h*.087,w*.84,h*.052,32,accent);
      label(title,x,y,w*.85,h*.118,78+Math.round(5*pulse),'#ffffff');
      label(cfg.detail,x,y+h*.111,w*.85,h*.09,38,'#e3e8f0');
      if (items.length) {
        const seg=w*.85/items.length;
        const max=Math.max(...(cfg.values||[]),1);
        items.forEach((v,k)=>{
          const xx=x+k*seg;
          const text=cfg.values ? v+' · '+cfg.values[k] : v;
          label(text,xx,h*.861,seg*.91,.066*h,31,k<=p*items.length?accent:'#cfdae8');
          ctx.fillStyle=accent;
          const amount=cfg.values ? cfg.values[k]/max : Math.max(0,Math.min(1,p*items.length-k));
          ctx.fillRect(xx,h*.908,seg*.91*amount,7);
        });
      } else {
        ctx.fillStyle=accent;
        ctx.fillRect(x,h*.91,w*.85*p,6);
      }
    }
    return out.toDataURL('image/jpeg',job.poster ? .84 : .965).split(',')[1];
  };
}
