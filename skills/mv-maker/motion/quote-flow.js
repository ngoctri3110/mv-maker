// A worked example. All timing is measured from the narration.
function paint(canvas,data,i,t){
 const g=canvas.getContext('2d'),L=data.labels, u=t-data.scenes[i][1]
 const white='#f7f4ee',blue='#87d2ff',gold='#ffd076',sea='#68e1bf',red='#ff837c',muted='#a5b4c8',ink='#080a11'
 const {sin,cos,PI}=Math,clamp=x=>Math.min(1,Math.max(0,x)),ease=x=>{x=clamp(x);return x*x*x*(10-15*x+6*x*x)}
 const E=(s,d=.7)=>ease((u-s)/d),between=(s,e)=>E(s,.38)*(1-E(e,.38))
 function at(x,y,k,fn,rot=0,alpha=1){if(k<=0||alpha<=0)return;g.save();g.translate(x,y);g.rotate(rot);g.scale(k,k);g.globalAlpha*=alpha;fn();g.restore()}
 function text(x,y,z,size,col=white,f='Georgia',w=1180){if(f==='Georgia'&&/[^\x00-\x7F]/.test(z)&&size<70){f='VN';size*=.88}g.font=size+'px '+f;g.textAlign='center';g.textBaseline='middle';g.fillStyle=col;g.fillText(z,x,y,w)}
 const small=(x,y,z,col=muted,size=24,w=1000)=>text(x,y,z,size,col,'VN',w)
 function line(a,c=white,w=2,fill){g.beginPath();for(let j=0;j<a.length;j+=2)g.lineTo(a[j],a[j+1]);if(fill){g.fillStyle=fill;g.fill()}g.lineWidth=w;g.strokeStyle=c;g.stroke()}
 function dot(x,y,r,c){g.beginPath();g.arc(x,y,r,0,2*PI);g.fillStyle=c;g.fill()}
 function halo(x,y,r,c){const gr=g.createRadialGradient(x,y,0,x,y,r);gr.addColorStop(0,c);gr.addColorStop(1,c.slice(0,7)+'00');g.fillStyle=gr;g.fillRect(x-r,y-r,r*2,r*2)}
 function trace(x,y,X,Y,p,c){
  if(p<=0)return
  let A,B;g.beginPath();for(let j=0;j<=60;j++){let q=j/60*p;A=x+(X-x)*q;B=y+(Y-y)*ease(q);g.lineTo(A,B)}
  g.strokeStyle=c;g.lineWidth=2;g.stroke();halo(A,B,21,c+'60');dot(A,B,4,c)
 }
 function mail(x,y,k,c,open){
  at(x,y,k,()=>{
   line([-97,-55,0,-55-open*69,97,-55,97,61,-97,61,-97,-55],c,3,'#131d2c')
   at(0,-open*54,open,()=>{line([-78,50,-78,-53,78,-53,78,50],c,2,'#202838');for(let j=0;j<3;j++)line([-53,-28+j*18,45-j*16,-28+j*18],c,3)})
   line([-97,-55,0,9,97,-55,97,61,-97,61,-97,-55],c,3,'#182535');line([-97,61,-21,-4,0,9,21,-4,97,61],c,2)
  })
 }
 function shirt(x,y,k,c,a=1){
  at(x,y,k,()=>{line([-18,-39,-47,-25,-38,-3,-25,-9,-25,40,25,40,25,-9,38,-3,47,-25,18,-39,9,-32,-9,-32,-18,-39],c,2.6,c+'29')
   line([-16,-37,-10,-25,0,-22,10,-25,16,-37],c,2.3);line([-19,33,19,33],c,1.5)
  },0,a)
 }
 function star(x,y,k,c){
  at(x,y,k,()=>{halo(0,0,135,c+'38')
   for(let j=0;j<6;j++)at(0,0,1,()=>{g.beginPath();g.ellipse(32,0,49,18,0,0,2*PI);g.strokeStyle=c;g.lineWidth=2.2;g.stroke();dot(81,0,4,c)},j*PI/3+t*.47)
   dot(0,0,7,white)
  })
 }
 function date(x,y,k,col,ts){at(x,y,k,()=>{
  for(let j=0;j<60;j++){const a=j*PI/30;line([cos(a)*100,sin(a)*100,cos(a)*(j%5?96:88),sin(a)*(j%5?96:88)],col,j%5?1.3:3)}
  line([0,-76,0,0,-48,ts==="21:00"?0:28],col,4);dot(0,0,6,col)
  at(0,0,1,()=>line([0,10,0,-83],red,2),t*.6)
  text(0,137,ts,32,col,'Consolas')
 })}
 function draft(p,checks,warn){
   mail(284,331,1.27,blue,p)
   at(782,326,p,()=>{
    small(0,-163,L[2],blue);line([-247,-125,247,-125],'#465265',1.4)
    for(let j=0;j<3;j++){
     let y=-76+j*77; text(-13,y,L[[3,5,7][j]],40,j===2&&warn?red:white)
     if(j<2)at(225,y,checks[j],()=>line([-13,0,-4,10,12,-11],sea,5))
     else at(225,y,warn,()=>text(0,0,'?',52,red))
    }
    line([-247,123,247,123],'#465265',1.4)
   })
 }
 g.lineCap='round';g.lineJoin='round';g.fillStyle=ink;g.fillRect(0,0,1280,720)
 halo(620,320,660,'#2c3c5a53')
 g.save()
 if(i===0){
  const q=E(2.28,.97)
  at(640-466*q,300-231*q,1-.84*q,()=>{
   text(0,0,'2027',230,gold);line([-276,137,276,137],gold,2)
   small(0,187,L[1],white,37)
  },0,1-q)
  at(640,82,1,()=>small(0,0,L[0]+'   /   2027',gold,22),0,E(-.3,.8))
  at(0,0,1,()=>draft(E(2.84,.88),[0,0],0),0,q)
  at(782,548,E(3.8),()=>{line([-78,0,78,0],blue,55);small(0,0,L[6],ink,26)})
  at(975-149*E(4.25,1),624-72*E(4.25,1),E(4.15),()=>line([0,0,9,40,17,28,30,46,36,41,24,24,40,20,0,0],ink,2,white))
 }else if(i===1){
  draft(1,[E(0,.39),E(.7,.39)],E(1.69))
  at(782,548,1-E(1.44),()=>small(0,0,L[6],blue,27))
  at(640,555,E(2.47),()=>text(0,0,data.copy[1][0],61,gold))
 }else if(i===2){
  small(640,83,L[30],sea)
  at(640,182,1.32-.32*E(.48,1.69),()=>text(0,0,'ChatGPT',73,white))
  star(640,360,.86+.22*E(1.45),gold)
  at(640,510,E(2),()=>small(0,0,L[9],gold))
  at(260,360,E(3.55,.67),()=>{
   for(let j=0;j<22;j++){let h=10+68*Math.abs(sin(j*4.21+t)*sin(j*PI/22));line([j*9-94,-h,j*9-94,h],blue,4)}
   small(0,150,L[8],blue)
  })
  trace(385,360,533,360,E(4.25,.86),blue)
  trace(747,360,895,360,E(5.27,.82),sea)
  mail(1015,360,E(5.78),sea,E(6.15))
  at(1015,510,E(6.24),()=>small(0,0,L[2],sea))
 }else if(i===3){
  small(640,95,L[0]+'   /   2027',gold)
  const q=E(0,1);star(640-445*q,336,1.08-.32*q,gold)
  trace(276,336,383,336,E(.91,.91),gold)
  const a=data.copy[3][1].split('. ')[1].split(', ')
  at(774,287,1,()=>{text(0,0,a[0],50,white,'Georgia',744);at(0,103,E(3.14,.58),()=>text(0,0,a[1],49,gold))},0,E(1.36))
  line([663,438,663+235*E(3.54),438],gold,3)
 }else if(i===4){
  mail(264,320,1.28,blue,E(0,.8));small(264,484,L[3],blue)
  trace(416,325,555,325,E(.63,.75),blue)
  shirt(735,318,E(1.18)*2.84,gold)
  at(989,318,E(1.58),()=>text(0,0,'× 150',83,gold))
  at(886,517,E(2.97),()=>small(0,0,L[12],white,35))
 }else if(i===5){
  const x=[237,626,1023]
  ;['150','100.000','15.000.000'].forEach((n,j)=>at(x[j],344,E([-.6,.25,1.84][j]),()=>{
   text(0,0,n,60,j===2?sea:gold,'Consolas');small(0,-112,L[13+j]);if(j)small(0,87,'VND',muted,19)
  }))
  for(let j=0;j<2;j++)at(415+j*377,344,E(.12+1.36*j),()=>text(0,0,j?'=':'×',54))
  line([857,391,857+332*E(2.35),391],sea,2)
 }else if(i===6||i===7||i===8){
  const f=i===6?0:i===7?E(1.28,1.59):1
  const r=i===8?E(.71,1.3):0
  const b=i===8?E(3.47,1):0
  const a=i===6?E(.06,.89):1
  at(209,285,a,()=>{
   date(0,0,.81,f?blue:muted,i===6?'21:00':'08:00')
   small(0,172,L[i===6?16:17],white)
  })
  text(790,108,i===8?L[35]:L[27],42)
  for(let j=0;j<18;j++){
   const x=516+j%6*109,y=214+Math.floor(j/6)*102
   const k=i===6?E(.31+j*.07,.42):1
   if(j<12)shirt(x,y,k*.8,sea)
   else{
    const v=clamp(f*6-(j-12)),need=j<15?r:0
    shirt(x,y,.8*k,need?red:gold,need?.95:1-.89*v)
    if(v>0&&need===0)at(x,y,v,()=>line([-31,31,31,-31],red,3),0,1-r)
    if(need>0)at(x,y,need,()=>text(0,0,'?',31,white,'VN'))
   }
  }
  if(i!==8){
   at(792,531,i===6?E(1.49):1,()=>{
    text(0,0,i===6?'180':u<2.82?'180  −  60':'180  −  60  =  120',53,i===6?gold:sea,'Consolas')
   })
   small(780,602,L[40],muted,19)
  }else{
   text(784,520,u<1.58?'150  −  120  =  ?':'150  −  120  =  30',50,red,'Consolas')
   at(640,605,b,()=>small(0,0,L[21]+'   /   120      +      '+L[22]+'   /   30     ·     '+L[38],gold,24))
  }
 }else if(i===9){
  small(640,81,L[24],red)
  date(251,310,.99,muted,'21:00');small(251,514,L[16])
  trace(375,310,550,310,E(.42),muted)
  mail(768,318,1.24,blue,E(1.19))
  at(860,510,E(1.93),()=>text(0,0,L[34],41))
  at(1035,329,E(3.08),()=>{text(0,0,'150',65,red,'Consolas');line([-68,17,68,-16],red,4);text(0,76,'120',47,sea,'Consolas')})
 }else{
  const q=E(2.69,1.12)
  at(640,273-153*q,1-.57*q,()=>{text(0,0,'2027',154,gold)})
  at(640,468,1,()=>text(0,0,data.copy[0][0],58),0,1-q)
  at(640,313,1,()=>text(0,0,L[25],59),0,E(3.25))
  at(640,430,1,()=>text(0,0,L[26],58,blue),0,E(5.42))
  line([396,491,396+488*E(6.05),491],blue,2)
  at(640,561,1,()=>small(0,0,L[37],gold),0,E(6.64))
 }
 g.restore()
}
