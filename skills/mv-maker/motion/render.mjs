// The browser sees only our modules, fonts and JSON. Never execute project HTML or scripts.
import {chromium} from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {openTemplate} from './explainer.mjs';

const root = path.dirname(fileURLToPath(import.meta.url));
const files = new Map([
  ['/scenes.js', 'scenes.js'], ['/diorama.js', 'diorama.js'], ['/stage.js', 'stage.js'],
  ['/cast.js', 'cast.js'], ['/tech-night.js', 'tech-night.js'], ['/character.js', 'character.js'], ['/vendor/motion.js', 'vendor/motion.js'],
  ['/three.js', 'node_modules/three/build/three.module.js']
]);
const font = path.resolve(root, '../fonts/BeVietnamPro-ExtraBold.ttf');
if (fs.existsSync(font)) files.set('/face.ttf', font);

const chrome = [
  process.env.CHROME_PATH, chromium.executablePath(),
  ...['ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'].flatMap(key =>
    ['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe']
      .map(p => path.join(process.env[key] || '', p))),
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'
].find(p => p && fs.existsSync(p));
if (!chrome) throw Error('Install Chrome or Edge, or set CHROME_PATH to a Chromium executable.');

const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const browser = await chromium.launch({executablePath:chrome, headless:true,
  args:['--enable-unsafe-swiftshader','--disable-background-networking']});
try {
  const local = await browser.newPage();
  const localErrors = [];
  local.on('pageerror', e => localErrors.push(e.message));
  await local.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.origin !== 'https://mv.local') return route.abort();
    if (url.pathname === '/') return route.fulfill({contentType:'text/html',
      body:'<!doctype html><meta charset="utf-8"><canvas></canvas>'});
    const file = files.get(url.pathname);
    return file ? route.fulfill({path:path.resolve(root,file),
      contentType:file.endsWith('.js') ? 'text/javascript' : 'font/ttf'}) : route.abort();
  });
  await local.goto('https://mv.local/');
  await local.evaluate(async hasFont => {
    if (hasFont) document.fonts.add(await new FontFace('MV','url(/face.ttf)', {weight:'800'}).load());
    window.scenes = await import('/scenes.js');
  }, files.has('/face.ttf'));
  async function encode(job, page, errors) {
    const {out, fps, frames, width, height, poster} = job;
    let encoder, closed, code;
    if (!poster) {
      encoder = spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate',
        String(fps),'-vcodec','mjpeg','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast',
        '-crf','14','-pix_fmt','yuv420p',out],{stdio:['pipe','ignore','inherit'], windowsHide:true});
      closed = once(encoder,'close');
      encoder.stdin.on('error', e => errors.push(e.message));
    }
    try {
      for (let i=0; i<frames; i++) {
        const data = await page.evaluate(index => window.paint(index), i);
        if (errors.length) throw Error(errors.join('\n'));
        const jpg = Buffer.from(data,'base64');
        if (poster) fs.writeFileSync(out,jpg);
        else await new Promise((resolve,reject) =>
          encoder.stdin.write(jpg, err => err ? reject(err) : resolve()));
      }
    } finally {
      if (encoder) {
        encoder.stdin.end();
        [code] = await closed;
      }
    }
    // Preserve the original layout / browser error when no frames reached FFmpeg.
    if (encoder && code !== 0) throw Error('FFmpeg failed encoding '+width+'x'+height);
    if (job.inspect) fs.writeFileSync(job.inspect,JSON.stringify(await page.evaluate(()=>[...window.mvLabels])));
  }
  const found = [];
  for (const job of jobs) {
    if (job.check) {
      // A layout error stops its own scene only, so one run reports every scene that needs work.
      try {
        await local.evaluate(async config => {
          const paint = await window.scenes.prepare(config);
          for (let i=0; i<config.frames; i++) paint(i);
        }, job);
      } catch (e) {
        found.push({number:job.number, message:e.message.split('\n')[0].replace(/^.*?Error: /,'')});
      }
      fs.writeFileSync(job.out,JSON.stringify(found));
      continue;
    }
    if (job.scene.style.startsWith('explainer:')) {
      const {page,errors} = await openTemplate(browser,job);
      try { await encode(job,page,errors); }
      finally { await page.close(); }
    } else {
      await local.evaluate(async config => {
        window.paint = await window.scenes.prepare(config);
      }, job);
      await encode(job,local,localErrors);
    }
  }
} finally {
  await browser.close();
}
