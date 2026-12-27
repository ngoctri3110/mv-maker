// Continuous time lets the same glyphs survive cuts between narration cues.
function paint(canvas,data,index,t){
 const g=canvas.getContext('2d'),W=1280,H=720
 const {words,ids,labels:L}=data
 const ivory='#f9f5e9',dim='#afb8c8',c=['#73cbff','#ffd575','#89e1bf','#f297ac'],gold=c[1]
 const clamp=x=>Math.max(0,Math.min(1,x)),s=(a,d=.7)=>{const p=clamp((t-a)/d);return p*p*p*(10-15*p+6*p*p)},mix=(a,b,p)=>a+(b-a)*p
 const span=(a,b,d=.48)=>s(a,d)*(1-s(b,d))
 function layer(alpha,fn){if(alpha<=0)return;g.save();g.globalAlpha*=alpha;fn();g.restore()}
 function text(x,y,z,size,col=ivory,font='Georgia',max=1150){
  g.font=size+'px '+font;g.textAlign='center';g.textBaseline='middle';g.fillStyle=col;g.fillText(z,x,y,max)
 }
 function line(x,y,X,Y,col,w=2){
  g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.strokeStyle=col;g.lineWidth=w;g.stroke()
 }
 function dot(x,y,r,col){g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fillStyle=col;g.fill()}
 function glow(x,y,r,col){const grad=g.createRadialGradient(x,y,0,x,y,r);grad.addColorStop(0,col);grad.addColorStop(1,col.slice(0,7)+'00');g.fillStyle=grad;g.fillRect(x-r,y-r,r*2,r*2)}
 function bracket(x,y,w,p,col){
  if(p<=0)return
  g.beginPath();g.moveTo(x-w*p,y-12*p);g.lineTo(x-w*p,y);g.lineTo(x+w*p,y);g.lineTo(x+w*p,y-12*p);g.strokeStyle=col;g.lineWidth=2.5;g.stroke()
 }
 function curve(x,y,X,Y,p,col){
  if(p<=0)return
  const point=v=>[mix(x,X,v*v*(3-2*v)),mix(y,Y,v)]
  g.beginPath();g.moveTo(x,y);for(let i=1;i<=60;i++)g.lineTo(...point(i*p/60));g.strokeStyle=col;g.lineWidth=2;g.stroke()
  const [a,b]=point(p);glow(a,b,22,col+'68');dot(a,b,4,col)
 }
 g.fillStyle='#080a0f';g.fillRect(0,0,W,H);g.lineCap='round'
 glow(640,281,705,'#27334a53')
 const x0=[347,575,821,958],x1=[222,530,836,1074],x2=[196,640,963,1145]
 const rise=s(.5,1.38),zoom=s(6.83,.96),back=s(13.03,1.24),select=s(15.85,1.54)*(1-s(19.36,1.2))
 const split=s(9.32,.88),space=s(11.12,.72),tail=s(12.99,.65)
 layer(span(-.5,.71),()=>text(640,186,L[0],26,dim,'VN'))
 layer(span(1.53,6.36),()=>{
  text(640,112,'Token',50,ivory,'Georgia')
  for(let i=0;i<4;i++)curve(595+30*i,164,x1[i],248,s(1.76+i*.12,.83),c[i])
 })
 layer(span(3,6.77),()=>text(640,520,L[1],28,dim,'VN'))
 layer(span(5.62,7.08),()=>{line(470,553,810,553,gold);text(640,593,L[2]+'  →',24,gold,'VN')})
 const mainY=327-142*zoom+8*back
 for(let i=0;i<4;i++){
  const x=mix(mix(mix(x0[i],x1[i],rise),[135,640,1020,1200][i],zoom*(1-back)),x2[i],select)
  const size=9*span(2.84+i*.67,3.5+i*.67,.29)+98-18*rise+22*zoom*(1-back)+(i===1?26:-22)*select
  const a=(i===1?1:1-zoom+back)*(i===1?1:1-.7*select)
  const beat=span(2.84+i*.67,3.5+i*.67,.29);layer(a*(1-.57*span(2.84,5.51,.29)*(1-beat)),()=>{
   const reveal=s(.47+.21*i,.78)
   glow(x,mainY,168,c[i]+'0c')
   if(reveal<1)layer(1-reveal,()=>text(x,mainY,words[i],size))
   layer(reveal,()=>text(x,mainY,words[i],size,c[i]))
   bracket(x,mainY+size*.72,[88,126,110,48][i]*size/80,reveal,c[i])
   layer(span(3.05+i*.62,3.55+i*.62,.23),()=>{dot(x,mainY+103,6,c[i]);text(x,mainY+139,'0'+(i+1),21,c[i],'Consolas')})
  })
 }
 layer(zoom*(1-tail),()=>{
  const y=443,unit=1-s(9.07,.43)
  layer(unit,()=>{
   curve(640,269,640,378,s(7.8,.72),gold)
   layer(s(8.11,.4),()=>{text(640,y,words[1],76,gold);text(640,549,L[3],26,dim,'VN')})
  })
  layer(split,()=>{
   const parts=[words[1].slice(0,3),words[1].slice(3)]
   const gap=119+38*space
   for(let j=0;j<2;j++){
    let x=640+(2*j-1)*gap
    curve(640,269,x,373,split,j?c[2]:gold)
    text(x,y,parts[j],78,j?c[2]:gold);bracket(x,497,70,split,j?c[2]:gold)
   }
   text(640,552,L[4],24,dim,'VN')
   layer(space,()=>{
    for(let j=0;j<2;j++){
     let x=j?1041:239,col=j?c[3]:c[0]
     if(j)text(x,425,'?',90,col)
     else bracket(x,452,33,1,col)
     text(x,552,L[5+j],23,col,'VN')
    }
   })
  })
 })
 layer(back,()=>{
  layer(1-select,()=>text(640,80,L[7],25,dim,'VN'))
  for(let i=0;i<4;i++){
   const x=mix(x1[i],x2[i],select),col=c[i],q=s(14.14+i*.21,.62)
   layer(i===1?1:1-.7*select,()=>{
    const h=i===1?20*select:-16*select
    curve(x,263+h,x,359-h,q,col)
    layer(s(14.52+i*.21,.52),()=>{
     text(x,429,ids[i],79+h*1.28,col,'Consolas')
    })
   })
  }
  layer(s(17.04,.7)*(1-s(19.12,.51)),()=>{
   const middle=640
   for(let i=-2;i<=2;i++){
    const x=middle+i*110
    line(x,538,x,555,gold,i===0?4:1.4)
    if(i)text(x,581,ids[1]+i,23,dim,'Consolas')
   }
   line(365,545,915,545,gold,1.4);dot(640,545,7,gold);text(640,581,ids[1],27,gold,'Consolas')
   glow(640,415,196,'#ffc45613')
  })
  layer(s(19.66,.7),()=>{line(484,514,796,514,'#536073',1);text(640,560,L[8],26,ivory,'VN')})
 })
}
