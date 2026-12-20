// Render the two silent listing templates with MV Maker's local Three.js and Playwright.
// Only the repository template runs. Parse the listing's scene data as JSON.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {pipeline} from 'node:stream/promises';

const root = fileURLToPath(new URL('../', import.meta.url));
const motion = path.resolve(root, '../skills/mv-maker/motion');
const require = createRequire(path.join(motion, 'package.json'));
const {chromium} = require('playwright-core');
const three = path.join(motion, 'node_modules/three');
const [kind, dir, output, ffmpeg] = process.argv.slice(2);
if (!['area3d', 'city3d'].includes(kind)) throw Error('Unknown map');
const template = fs.readFileSync(path.join(root, kind, 'template.html'), 'utf8');
const moduleText = template.split('<script type="module">')[1].split('</script>')[0];
const fonts = template.match(/@font-face\s*\{[^}]+\}/g).join('\n');
function data(name) {
  const text = fs.readFileSync(path.join(dir, 'assets', name + '.js'), 'utf8');
  return JSON.parse(text.slice(text.indexOf('=') + 1).trim().replace(/;$/, ''));
}
const show = data('show');
const frames = Math.round(show.dur * 30);
if (!(frames > 0 && frames <= 18000)) throw Error('Invalid scene duration');
const executablePath = [
  process.env.CHROME_PATH, chromium.executablePath(),
  ...['ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'].flatMap(k =>
    ['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'].map(
      p => path.join(process.env[k] || '', p))),
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'
].find(p => p && fs.existsSync(p));
if (!executablePath) throw Error('Set CHROME_PATH to Chrome or Edge');
const browser = await chromium.launch({executablePath, headless:true, args:['--enable-unsafe-swiftshader']});
let encoder;
try {
  const page = await browser.newPage();
  let renderError;
  page.on('pageerror', e => {renderError = e;});
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.origin !== 'https://mv.local') return route.abort();
    if (url.pathname === '/') return route.fulfill({contentType:'text/html',body:
      `<!doctype html><meta charset="utf-8"><style>${fonts}</style>
      <script type="importmap">{"imports":{"three":"/build/three.module.js","three/addons/":"/examples/jsm/"}}</script>
      <canvas id="stage" width="1080" height="1920"></canvas>`});
    if (!/^\/(build|examples\/jsm)\/[\w./-]+\.js$/.test(url.pathname)) return route.abort();
    return route.fulfill({path:path.join(three,url.pathname),contentType:'text/javascript'});
  });
  await page.goto('https://mv.local/');
  await page.evaluate(({show,area}) => {window.SHOW=show; window.AREA=area;},
                      {show,area:kind==='area3d'?data('area'):null});
  await page.addScriptTag({type:'module',content:moduleText});
  await page.waitForFunction(k => !!window.__hf?.buildReady?.[k],kind);
  await page.evaluate(k => window.__hf.buildReady[k],kind);
  encoder = spawn(ffmpeg, ['-v','error','-y','-f','image2pipe','-framerate','30','-c:v','mjpeg',
    '-i','pipe:0','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p',output],
    {stdio:['pipe','ignore','inherit'],windowsHide:true});
  async function* images() {
    for (let i=0;i<frames;i++) {
      const jpeg = await page.evaluate(time => {
        const canvas = document.querySelector('#stage');
        const gl = canvas.getContext('webgl2');
        if (!gl || gl.isContextLost()) throw Error('WebGL context lost during map render');
        window.dispatchEvent(new CustomEvent('hf-seek',{detail:{time}}));
        return canvas.toDataURL('image/jpeg',0.97).split(',')[1];
      },i/30);
      if (renderError) throw renderError;
      yield Buffer.from(jpeg,'base64');
      if (i%60===0) console.log(kind,i,'/',frames);
    }
  }
  const [[code]] = await Promise.all([once(encoder,'close'),pipeline(images(),encoder.stdin)]);
  if (code!==0) throw Error('FFmpeg failed');
} finally {
  if (encoder && encoder.exitCode===null) encoder.kill();
  await browser.close();
}
