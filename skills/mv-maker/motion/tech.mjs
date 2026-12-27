// Render a JSON scene sequence as local source clips for MV Maker.
import {chromium} from 'playwright-core'
import fs from 'node:fs'
import path from 'node:path'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
const root=path.resolve(process.argv[2])
const data=JSON.parse(fs.readFileSync(path.join(root,'tech.json'),'utf8'))
const executablePath=[process.env.CHROME_PATH,chromium.executablePath(),...['ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'].flatMap(k=>['Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'].map(f=>path.join(process.env[k]||'',f))),'/usr/bin/chromium','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p=>p&&fs.existsSync(p))
const browser=await chromium.launch({executablePath})
try{
 const page=await browser.newPage()
 await page.route('**/*',r=>r.abort())
 await page.addScriptTag({path:path.join(import.meta.dirname,data.style==='agent-lab'?'agent-lab.js':data.style==='morning-flight'?'morning-flight.js':data.style==='quote-flow'?'quote-flow.js':data.style==='token-dark'?'token-dark.js':'tech.js')})
 if(data.style==='morning-flight' && data.dawn===true)await page.addScriptTag({path:path.join(import.meta.dirname,'dawn.js')})
 await page.evaluate(async ([font,data])=>{
  const face=new FontFace('VN','url(data:font/ttf;base64,'+font+')',{weight:'800'})
  document.fonts.add(await face.load())
  const c=document.createElement('canvas');const vertical=data.style==="agent-lab" && data.portrait===true;c.width=vertical?720:1280;c.height=vertical?1280:720
  window.sample=(i,t)=>{paint(c,data,i,t);return c.toDataURL('image/jpeg',.955).split(',')[1]}
 },[fs.readFileSync(new URL('../fonts/BeVietnamPro-Bold.ttf',import.meta.url)).toString('base64'),data])
 const fps=24
 for(let i=0;i<data.scenes.length;i++){
  const id='M'+String(i+1).padStart(3,'0')
  if(process.argv.length>3&&!process.argv.slice(3).includes(id))continue
  const first=Math.round(data.scenes[i][1]*fps),end=Math.round((data.scenes[i+1]?.[1]??data.duration??90)*fps)
  if(!(end>first))throw Error('Invalid range '+id)
  const dest=path.join(root,'sources',id+'.mp4')
  const enc=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','24','-c:v','mjpeg','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','14',dest+'.part.mp4'],{stdio:['pipe','ignore','inherit']})
  const finished=once(enc,'close')
  for(let j=first;j<end+2;j++){
   const frame=await page.evaluate(([i,t])=>window.sample(i,t),[i,Math.min(j,end-1)/fps])
   if(!enc.stdin.write(Buffer.from(frame,'base64')))await once(enc.stdin,'drain')
  }
  enc.stdin.end()
  if((await finished)[0]!==0)throw Error('Encoding failed '+id)
  fs.renameSync(dest+'.part.mp4',dest);console.log(id)
 }
}finally{await browser.close()}
