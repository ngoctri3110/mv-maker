// Deterministic canvas scenes. Episode text and timing are data.
function paint(canvas,config,n,t) {
 const g=canvas.getContext('2d'),{scenes,chapters,brand}=config
 const [kind,start,title,...a]=scenes[n],u=t-start
 const ink='#11294b',blue='#2359e8',sky='#dceaff',teal='#008172',mint='#a8efd8',gold='#ffad4e',red='#ef563f',white='#fff',bg='#fbfaf4'
 const {sin,cos,PI}=Math, clamp=x=>Math.max(0,Math.min(1,x)),E=(s,d=.55)=>{let k=clamp((u-s)/d);return k*k*(3-2*k)}
 function at(x,y,s,f,r=0){if(s<=0)return;g.save();g.translate(x,y);g.rotate(r);g.scale(s,s);f();g.restore()}
 function fill(c,b,w=3){if(c){g.fillStyle=c;g.fill()}if(b){g.lineWidth=w;g.strokeStyle=b;g.stroke()}}
 function box(x,y,w,h,c,r=12,b,z){g.beginPath();g.roundRect(x-w/2,y-h/2,w,h,r);fill(c,b,z)}
 function oval(x,y,w,h,c,b,z){g.beginPath();g.ellipse(x,y,w,h,0,0,PI*2);fill(c,b,z)}
 function dot(x,y,r,c,b,z){oval(x,y,r,r,c,b,z)}
 function path(p,c=ink,w=3,f){g.beginPath();for(let i=0;i<p.length;i+=2)g.lineTo(p[i],p[i+1]);fill(f,c,w)}
 function txt(x,y,v,s=26,c=ink,max=890,b=800){g.font=b+' '+s+'px VN';g.fillStyle=c;g.textAlign='center';g.textBaseline='middle';g.fillText(String(v),x,y,max)}
 function chip(x,y,v,c=blue,w=156,h=46,s=22){box(x,y,w,h,c,h/2);txt(x,y,v,s,white,w-18)}
 function rays(x,y,r){for(let i=-1;i<=1;i++)at(x,y,1,()=>path([r,0,r+12+4*sin(12*t),0],red,4),i*.56-1)}
 function arrow(x,y,w,c=blue){path([x,y,x+w,y],c,3);path([x+w-8,y-6,x+w,y,x+w-8,y+6],c)}
 function cursor(x,y,s){at(x,y,s,()=>path([0,0,9,43,17,32,27,50,36,45,26,27,40,26,0,0],white,2,ink))}
 function mouse(x,y,s,bite=0){at(x,y,s,()=>{
  oval(-12,50,126,9,'#14336c20')
  path(Array.from({length:60},(_,j)=>[-53-j*1.7,23+14*sin(j*.11+t*4)]).flat(),ink,4)
  for(let k of [-42,33])oval(k,43,19,8,'#ff9991',ink)
  oval(-17,0,72,44,'#95bdfa',ink)
  oval(-28,-14,40,20,'#aeceff')
  at(32,-4+3*sin(14*t),1,()=>{
   dot(17,-32,23,'#75a2ed',ink)
   path([-11,-40,18,-40,67,9,39,36,0,42],ink,3,'#95bdfa')
   oval(9,0,35,40,'#95bdfa')
   dot(-9,-36,29,'#b9d7ff',ink);dot(-9,-36,19,'#ff9f9c')
   dot(28,-7,6,ink);dot(30,-9,2,white);dot(65,9,6,ink)
   oval(18,9,9,5,'#f69e98')
   for(let i of [-1,1])path([43,17,73,18+i*6],ink,1.6)
  })
  if(bite){at(120,25,1,()=>{dot(0,0,32,gold,ink);for(let j=0;j<7;j++)dot(20*cos(j*4),20*sin(j*4),4,'#89421f');dot(0,0,5,ink)
   for(let j=0;j<6;j++){let f=(t*2+j/6)%1;dot(-26-21*f,8+22*f*f,2.8,gold)}
  },t*.7)}
 })}
 function device(x,y,s){at(x,y,s,()=>{
  oval(5,58,88,9,'#14336c20')
  box(0,3,113,134,ink,54);box(0,-5,110,128,white,51,ink)
  box(-23,-33,36,41,sky,16);path([0,-68,0,-4]);path([-55,-5,55,-5])
  box(0,-30,15,32,gold,7,ink);dot(0,30,5,red)
 })}
 function net(x,y,s){at(x,y,s,()=>{
  let layers=[3,5,5,3].map((q,i)=>Array.from({length:q},(_,j)=>{
   let z=(j-(q-1)/2)*37,theta=t*.85+i*.24
   return [(i-1.5)*54+sin(theta)*z*.34,z+cos(theta)*12+(i-1.5)*6]
  }))
  layers.slice(1).forEach((row,i)=>row.forEach(p=>layers[i].forEach(q=>{path([...q,...p],'#9abbed',1.4);let f=(t*1.4+i*.3)%1;if(q[1]>0)dot(q[0]+f*(p[0]-q[0]),q[1]+f*(p[1]-q[1]),2.8,teal)})))
  layers.forEach((row,i)=>row.forEach(([X,Y],j)=>{dot(X,Y,10,ink);dot(X,Y-2,9,i===3?gold:i===0?mint:blue,ink,1);dot(X-3,Y-5,2,white)}))
 })}
 function panel(x,y,w,h){box(x+5,y+7,w,h,ink,19);box(x,y,w,h,white,19,ink);path([x-w/2,y-h/2+33,x+w/2,y-h/2+33],ink,2);[red,gold,teal].forEach((c,i)=>dot(x-w/2+19+17*i,y-h/2+17,5,c))}
 function sheet(x,y,s){at(x,y,s,()=>{box(5,7,126,150,sky,14,ink);box(0,0,126,150,white,14,ink);for(let i=0;i<5;i++)box(i===4?-14:0,-46+i*23,i===4?58:88,9,i===0?blue:ink,5)})}
 g.setTransform(canvas.width/960,0,0,canvas.height/540,0,0);g.lineCap='round';g.lineJoin='round'
 box(480,270,960,540,bg,0)
 for(let x=0;x<960;x+=24)for(let y=65;y<474;y+=24)dot(x,y,.85,'#dae1eb')
 const chapter=n===0?0:n<4?1:n<8?2:n<10?3:4
 box(46,30,24,24,blue,7);path([40,35,40,25,40,30,52,30,52,35,52,25],white,2.5)
 txt(156,31,brand,16,ink,174);txt(793,31,'0'+(chapter+1)+'    /    '+chapters[chapter],15,blue,245)
 path([34,54,926,54],'#ccd6e2',1.5)
 function heading(){txt(480,109+10*(1-E(0)),title,38,ink,875)}
 if(kind==='prompt'){
  at(480,183-26*E(2),.82+.18*E(0),()=>{txt(0,0,title,40);box(0,34,295*E(.25),6,gold,3)})
  at(480,293,E(.6)*(1+.105*E(2.8,1.75)),()=>{
   box(4,7,784,125,ink,24);box(0,0,784,125,white,24,ink)
   txt(-118,0,a[0].slice(0,Math.ceil(a[0].length*E(.9,1.9))),50,blue,437)
   for(let j of [0,1]){let x=168+j*118;box(x,0,103,80,sky,15);txt(x,4+4*sin(4*t+j),a[1],48,E(3+j*.4)?blue:sky)}
  });cursor(780-100*E(2,1.2)+84*E(3.8,.85),419-88*E(2,1.2),.88)
 }else if(kind==='kitchen'||kind==='desktop'){
  let k=kind==='kitchen',f=E(k?3.65:3.12)
  heading()
  at(480,302,1+.045*E(1,4),()=>{
   box(0,71,782,15,ink,6);box(0,66,782,11,k?gold:blue,5,ink)
   if(k){
    for(let i=0;i<2;i++)at(-295+i*104,57,E(.2+i*.22),()=>{
     let h=125-i*30;box(0,-h/2,88,h,white,15,ink);box(0,-h*.28,78,h*.48,i?sky:'#ffe4b3',10)
     box(0,-h,92,19,i?blue:red,5,ink);txt(0,-h*.47,a[i+1],15)
    })
    mouse(731-670*E(1.15,2.4),-6,1.31,1);rays(220,-46,24)
   }else{
    at(-120,0,1,()=>{box(0,31,51,57,sky,3,ink);box(0,53,131,12,ink,6);box(0,-67,305,179,white,15,ink);box(0,-70,284,151,sky,8);cursor(-96+126*E(0,1.3),-110+27*E(.3,1),.88);if(u>1.5)rays(34,-87,22)})
    device(147,-11,1.18)
    const match=E(0,.63)
    at(226-79*match,27-73*match,1-match,()=>{dot(0,0,44,gold,ink);for(let j=0;j<7;j++)dot(27*cos(j*4),27*sin(j*4),6,'#89421f')},match*2)
    at(279,-38,f*(1+.23*sin(PI*E(3.75,1.8))),()=>{box(0,0,82,42,white,7,ink);box(45,0,8,20,ink,3);box(-32,0,8,31,red,3);txt(6,1,a[1],19,red)})
   }
  });at(480,430,f,()=>chip(0,0,a[0],k?teal:blue,201,53,29))
 }else if(kind==='contrast'){
  heading()
  for(let j of [0,1]){
   let x=228+504*j,r=E(2.4+j*.38)
   at(x,266,r,()=>{oval(0,0,171,99,j?sky:'#ffebc9');j?device(0,0,1):mouse(-15,-4,.84,1);txt(0,-108,a[j],22);chip(0,142,a[3+j],j?blue:teal)})
   if(r)at(j?582:378,268,r,()=>arrow(0,0,25,j?blue:teal),j?0:PI)
  }
  at(480,268,1.6-.6*E(1.7),()=>chip(0,0,a[2],ink,192,63,28))
 }
 else if(kind==='send'){
  heading();panel(480,294,737,276)
  let f=E(2.3,.42),h=E(4.2)
  box(459,233,597,62,sky,22);txt(458,234,a[0].slice(0,Math.ceil(a[0].length*E(0,1.6))),25,ink,563)
  if(f && !h){for(let i=0;i<3;i++)dot(215+23*i,340+6*sin(t*8+i),8,blue)}
  at(304,340,h,()=>chip(0,0,a[1],teal,248,62,30))
  at(755,368,1-.15*sin(PI*f),()=>chip(0,0,a[2],blue,108,50))
  cursor(599+169*E(1.1,1.2),412-33*E(1.1,1.2),.73)
  if(f>0&&f<1)oval(755,368,56+26*f,28+26*f,null,blue,2)
 }else if(kind==='journey'){
  heading();sheet(196,264,E(0));net(480,264,E(1.92,1))
  for(let i=0;i<3;i++)at(196+i*284,390,E(i*1.94),()=>txt(0,0,a[i],24))
  for(let i=0;i<2;i++){let q=E(1.1+i*2,1);if(q)arrow(273+316*i,264,100*q)}
  at(764,264,E(3.8),()=>{box(0,0,176,110,mint,25,ink);path([-46,0,-13,29,49,-31],teal,10)})
  at(480,410,E(5.23),()=>chip(0,0,a[3],ink,765,70,27))
 }else if(kind==='split'){
  heading();let q=E(.53,1.36)
  at(480-205*q,278,1,()=>{panel(0,0,328,206);box(50,-24,175,33,sky);box(-47,31,182,33,mint);txt(0,-86,a[2],16);if(u>2.2)txt(0,143,a[0],27,blue);cursor(84,19,.6)})
  at(480+205*q,272,q,()=>{net(0,14,1.06);if(u>4.45)txt(0,149,a[1],27,teal)})
  if(u>2.48)txt(325,254,a[4],14,ink,152)
  if(u>4.4){arrow(450,267,61);dot(450+61*((u*1.7)%1),267,6,gold)}
  if(u>6.2)chip(685,154,a[3],teal,165,38,18)
 }else if(kind==='context'){
  heading();let q=E(0,.85)
  for(let i=0;i<3;i++)at(323,285+E(1.7,.85)*[108,-90,9][i],E([0,3.22,5.2][i]),()=>{
   box(3,4,473,81,ink,15);box(0,0,473,81,[sky,'#ffe5bb',mint][i],15,ink)
   txt(-137,0,a[i*2],17,ink,166);path([-46,-24,-46,24],ink,1.3);txt(90,0,a[i*2+1],22,ink,255)
  })
  at(685+67*q,286-2*q,1,()=>{net(0,0,1.06-.08*q);if(u>5.8)txt(0,136,a[6],23,teal);if(q>.9)arrow(-175,0,56)})
 }else if(kind==='tokens'){
  heading();let q=E(.6,1.4)
  for(let i=0;i<4;i++){
   let x=[304,435,577,665][i]*(1-q)+(186+196*i)*q
   at(x,263,1,()=>{
    if(q>.66)box(0,0,155+24*q,75+19*q,[sky,mint,'#ffe4bf',sky][i],15,ink,2.5)
    txt(0,0,a[i],39)
    if(u>3&&u<5.9&&Math.floor((u-3)*1.4)===i)box(0,60,150,6,blue)
   })
  }
  if(u>2)chip(480,400,u<5.55?a[5]:a[4],u<5.55?blue:ink,371,52,23)
 }else if(kind==='pieces'){
  heading()
  let q=E(1.88,.85),r=E(3.65,.8)
  at(480,253,1,()=>{
   if(q===0){box(0,0,252,104,mint,16,ink);txt(0,0,a[0],46)}
   else for(let i of [0,1]){let x=(i*2-1)*(61+34*q);box(x,0,121+50*q,104,i?sky:mint,16,ink);txt(x,0,a[i+1],46)}
   for(let i of [0,1])at((i*2-1)*280,0,r,()=>{box(0,0,112,104,'#ffe5bb',16,ink);if(i)txt(0,-4,'?',48);else path([-20,0,-20,13,20,13,20,0],ink,4);txt(0,86,a[i+3],21)})
  });txt(480,420,a[5],20,teal)
 }else if(kind==='ids'){
  heading();let q=E(1.5,.85),focus=E(2.24,1.58)-E(5.08,1.29)
  for(let i=0;i<4;i++)at(186+i*196+([-30,87,97,84][i])*focus,208,i===1?1+.25*focus:1-.39*focus,()=>{
   box(0,0,174,75,i===1?mint:sky,15,ink);txt(0,0,a[0][i],32)
   at(0,117-9*focus,E(.27+.19*i)*(i===1?1+.18*q:1-.18*q),()=>{
    path([0,-67,0,-40],ink,2);box(0,0,145,72,i===1?blue:white,15,ink);txt(0,0,a[1][i],38,i===1?white:ink)
   })
  })
  at(480,426,.86+.21*E(4.88,1.24),()=>chip(0,0,a[2],ink,362,45,20))
 }else if(kind==='seats'){
  heading()
  for(let i=0;i<2;i++){
   let x=296+368*i
   at(x,301,E(.32+i*.55),()=>{
    box(0,0,197,155,i?blue:teal,32,ink);box(0,56,226,58,ink,22)
    for(let j of [-1,1])box(103*j,36,33,74,gold,15,ink)
    if(i)txt(0,56,a[i],38,white)
    at(0,-56,E(1.42+i*.53),()=>{
     oval(0,53,66,36,i?mint:sky,ink);dot(0,-3,45,'#ffca9e',ink)
     oval(0,-33,43,19,ink);for(let j of [-1,1])dot(17*j,-4,4,ink)
     path([-8,14,0,17,8,14],ink,3)
    })
    at(i?178:-178,-105,E(2.35+i*.51),()=>{
     dot(0,0,43,white,ink)
     if(i){dot(0,0,28,white,ink);for(let j=0;j<5;j++)at(0,0,1,()=>path([0,0,0,27],ink,3),j*PI*.4+t);dot(0,0,12,ink)}
     else {path([-13,13,-13,-13,14,-20,14,7],blue,6);oval(-20,13,10,7,blue);oval(7,7,10,7,blue)}
     txt(0,66,a[2+i],19)
    })
   })
  }
  const link=E(0,.9)
  box(382-86*link,325+32*link,171+5*link,85-34*link,link===1?ink:blue,14,ink)
  txt(382-86*link,325+32*link,a[0],45-7*link,white)
  at(480,433,E(4.2),()=>chip(0,0,a[4],ink,635,53,23))
 }else throw Error('Unknown scene '+kind)
 box(480,507,960,66,ink,0);box(t/(config.duration||90)*480,475,t/(config.duration||90)*960,4,gold,0)
}
