// An illustrated morning, a constraint problem and a tool loop.
function paint(canvas,data,i,t){
 const g=canvas.getContext('2d'),L=data.labels,T=data.copy[i][0]
 const u=t-data.scenes[i][1],d=(data.scenes[i+1]?.[1]??120)-data.scenes[i][1],p=u/d
 const {sin,cos,PI}=Math,tau=2*PI,cl=x=>Math.min(1,Math.max(0,x)),e=x=>{x=cl(x);return x*x*x*(10+x*(6*x-15))},E=(a,b=.68)=>e((u-a)/b),mix=(a,b,q)=>a+(b-a)*q
 const bg='#070911',ink='#0b111d',paper='#f8f5e9',sky='#81caff',gold='#ffd077',mint='#73e5c0',red='#ff827b',muted='#a4b4cc',steel='#36465c'
 function at(x,y,k,fn,r=0,a=1){if(k<=0||a<=0)return;g.save();g.globalAlpha*=cl(a);g.translate(x,y);g.rotate(r);g.scale(k,k);fn();g.restore()}
 const fade=(a,fn)=>at(0,0,1,fn,0,a)
 function text(x,y,v,size=32,c=paper,font='VN',w=1150){g.font=size+'px '+font;g.fillStyle=c;g.textAlign='center';g.textBaseline='middle';g.fillText(v,x,y,w)}
 const num=(x,y,n,s,c=paper)=>text(x,y,n,s,c,'Consolas')
 function line(points,c=steel,w=2,f){g.beginPath();for(let j=0;j<points.length;j+=2)g.lineTo(points[j],points[j+1]);if(f){g.fillStyle=f;g.fill()}g.strokeStyle=c;g.lineWidth=w;g.stroke()}
 function box(x,y,w,h,c=steel,f=ink,r=9,z=2){g.beginPath();g.roundRect(x-w/2,y-h/2,w,h,r);if(f){g.fillStyle=f;g.fill()}g.lineWidth=z;g.strokeStyle=c;g.stroke()}
 function dot(x,y,r,c){g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,tau);g.fill()}
 function light(x,y,r,c,a='38'){let gradient=g.createRadialGradient(x,y,0,x,y,r);gradient.addColorStop(0,c+a);gradient.addColorStop(1,c+'00');g.fillStyle=gradient;g.fillRect(x-r,y-r,2*r,2*r)}
 function pulse(x,y,c){light(x,y,36,c,'65');dot(x,y,6,c);dot(x,y,2,paper)}
 function arc(x,y,r,a,b,c,w=2){g.beginPath();g.arc(x,y,r,a,b);g.strokeStyle=c;g.lineWidth=w;g.stroke()}
 function track(x,y,X,Y,v,c=sky,h=0,plane=false){
  if(v<=0)return
  let A,B;g.beginPath();for(let j=0;j<=60;j++){let q=v*j/60;A=mix(x,X,q);B=mix(y,Y,e(q))-4*h*q*(1-q);g.lineTo(A,B)}
  g.strokeStyle=c;g.lineWidth=2;g.stroke()
  if(plane)jet(A,B,.81,c,Math.atan2(4*h*(2*v-1),X-x));else pulse(A,B,c)
 }
 function jet(x,y,k,c,r=0){at(x,y,k,()=>{line([54,0,41,-6,12,-7,-19,-49,-29,-49,-14,-7,-40,-5,-50,-18,-56,-18,-51,0,-56,18,-50,18,-40,5,-14,7,-29,49,-19,49,12,7,41,6,54,0],c,2,c);line([11,0,-40,0],ink,1.5)},r)}
 function check(x,y,k,c=mint){at(x,y,k,()=>line([-15,0,-5,10,16,-13],c,5))}
 function arrow(x,y,a,c){at(x,y,1,()=>line([-10,-6,0,0,-10,6],c,3),a)}
 function label(x,y,s,c=muted){text(x,y,s,24,c)}
 function heading(s,c=paper){text(640,105,s,48,c,'VN',1100)}
 function mail(x,y,k,c){at(x,y,k,()=>{box(0,0,132,88,c,ink,6,3);line([-64,-41,0,9,64,-41],c,3);line([-62,40,-16,-3],c);line([62,40,16,-3],c)})}
 function pointer(x,y,k=1){at(x,y,k,()=>line([0,0,5,41,14,31,24,49,33,44,22,27,38,26,0,0],ink,2,paper))}
 function clock(x,y,k,hour,min,c=gold){at(x,y,k,()=>{
  for(let j=0;j<60;j++)at(0,0,1,()=>line([0,-105,0,j%5?-98:-89],j%5?steel:c,j%5?2:4),tau*j/60)
  at(0,0,1,()=>line([0,0,0,-61],c,6),tau*(hour+min/60)/12)
  at(0,0,1,()=>line([0,0,0,-85],paper,3),tau*min/60)
  dot(0,0,7,c)
 })}
 function orb(x,y,k,c=gold){
  at(x,y,k,()=>{
   light(0,0,182,c,'32')
   const pts=[]
   for(let j=0;j<9;j++)for(let a=0;a<32;a++){
    let v=(a+.5*(j%2))*tau/32+t*.41,lat=(j-4)*.305,r=96*cos(lat),X=r*cos(v),Y=96*sin(lat),Z=r*sin(v)
    let rot=.43*sin(t*.65)+.24
    pts.push([X,Y*cos(rot)-Z*sin(rot),Y*sin(rot)+Z*cos(rot)])
   }
   pts.sort((a,b)=>a[2]-b[2]);for(let [a,b,z] of pts){let f=380/(380-z);fade(.22+.76*cl(.5+z/191),()=>dot(a*f,b*f,2.35*f,c))}
   pulse(0,0,c)
  })
 }
 function trip(y,q=1){text(230,y+65,L[13],32);text(1050,y+65,L[14],32);line([230,y,1050,y],steel,1);pulse(230,y,sky);pulse(1050,y,gold);track(230,y,1050,y,q,gold,146,true)}
 function price(x,y,j,k,a=1,active=false){
  const col=active?gold:sky
  at(x,y,k,()=>{
   box(0,0,283,264,col,'#0b1321',15)
   jet(-94,-93,.34,col);num(51,-91,'SGN → HAN',22,col)
   num(0,-20,['09:10','08:10','06:55'][j],60,active?gold:paper)
   g.setLineDash([6,8]);line([-134,37,134,37],steel);g.setLineDash([])
   text(0,84,L[24+j],29,col)
  },0,a)
 }
 g.fillStyle=bg;g.fillRect(0,0,1280,720);g.lineJoin='round';g.lineCap='round'
 light(628+100*cos(.44*t),291,694,'#243c58','54')
 if(data.dawn===true && drawDawn({g,data,i,t,u,d,p,L,T,E,e,cl,mix,at,fade,text,num,line,box,dot,light,pulse,arc,track,jet,check,label,heading,mail,pointer,clock,orb,trip,price,bg,ink,paper,sky,gold,mint,red,muted,steel}))return
 const z=1
 g.save();g.translate(640,342);g.scale(z,z);g.translate(-640,-342)
 if(i===0){
  const a=E(0,1.14),q=E(2.31,1.32)
  const y=354-126*q
  fade(1-q,()=>{light(640,409,474,gold,'28');for(let j=0;j<121;j++)at(640,362,1,()=>line([0,-303,0,j%5?-295:-285],j%5?steel:gold,2),-PI/2+PI*j/120)})
  text(640,42,L[0],22,muted)
  at(640,y,.88+.12*a-.36*q,()=>{num(-165,0,'07',216,gold);num(165,0,'00',216,gold);fade(.7+.3*sin(t*8),()=>{dot(0,-49,13,gold);dot(0,21,13,gold)})})
  at(640,483+59*q,E(.8),()=>text(0,0,L[1],27,sky))
  at(640,391,q,()=>text(0,0,'2027',159,paper,'Georgia'))
 }else if(i===1){
  const a=E(.2,2.94)
  for(let j=0;j<38;j++){
   let col=j%8,row=Math.floor(j/8),x=136+83*col,y=182+83*row
   let q=cl(38*a-j)
   mail(x,y,.47,q===1?mint:steel)
   if(q>0)pulse(x,y-26*sin(q*PI),mint)
  }
  num(968,313,Math.round(38*a),172,mint);text(968,441,L[2],36)
  line([784,142,784,562],steel,1)
 }else if(i===2){
  label(268,126,L[3]);label(896,126,L[4])
  for(let j=0;j<6;j++){
   let y=200+58*j;num(233,y,'#'+(1832+j),30,muted)
   check(353,y,E(.1+.24*j,.39));track(409,y,649,519-[81,137,97,202,235,294][j],E(.54+.23*j,.71),sky)
  }
  line([641,520,1135,520],steel)
  let pts=[]
  for(let j=0;j<6;j++){let x=697+j*78,h=[81,137,97,202,235,294][j]*E(1.22+j*.28)
   if(h>1)box(x,517-h*.5,41,h,sky,'#214160',3)
   pts.push(x,491-h)
  }
  line(pts,gold,3);pulse(1087,pts.at(-1),gold)
  fade(E(2.83),()=>label(889,580,L[5],mint))
 }else if(i===3){
  const q=E(1.27,1)
  at(640-306*q,321,1-.23*q,()=>{
   for(let j=0;j<3;j++){let y=(j-1)*98,f=E(.04+j*.31,.5)
    num(-223,y,'0'+(j+1),31,steel);text(-15,y,L[76+j],34,f===1?mint:red)
    line([193,y-13,219,y+13],red,4);line([193,y+13,219,y-13],red,4)
    if(f){dot(206,y,28,ink);check(206,y,f)}
   }
  })
  at(916,336,q,()=>{clock(0,-54,1.16,14,0);num(0,112,'14:00',43,gold);label(0,170,L[7])})
 }else if(i===4){
  let q=E(.15,1.67)
  for(let j=0;j<4;j++){
   let x=mix(190+j*300,640,q),y=319+91*sin(q*PI)*(j%2?1:-1)
   track(x,y,640,319,1,steel)
   at(x,y,1-q,()=>{text(0,0,['@','↗','</>','14:00'][j],61,sky,'Consolas');label(0,79,L[[82,55,84,83][j]])})
  }
  orb(640,297,q*.8);fade(E(1.02),()=>text(640,493,L[53],45))
 }else if(i===5){
  const a=E(.07,3.82)
  at(640,325,1.18-.25*a,()=>{
   for(let j=0;j<44;j++){let x=j*24-516,h=40+((j*111)%168);box(x,35-h/2,22,h,'#17273c','#17273c',0);for(let k=0;k<5;k++)if((k+j)%4===0)dot(x,21-24*k,1.9,gold)}
   for(let j=-2;j<=2;j++)line([j*219,-202,j*219,46],steel,7)
   line([-545,38,545,38],muted,4)
   box(0,93,1110,108,ink,ink,1);box(0,127,1050,12,steel,steel,1)
   for(let j of [-1,1]){
    box(j*240,79,22,79,steel,ink);box(j*240,15,279,162,muted,bg,8,3)
    box(j*240,15,258,141,steel,bg,4)
    dot(j*240+112,87,3,red)
    box(j*375,193,166,175,steel,'#101727',26)
   }
   at(0,-245,1,()=>text(0,0,u<2.13?L[9]:L[54],26,muted))
  })
 }else if(i===6){
  const q=E(1.44,1.41)
  for(let j=0;j<5;j++){
   let y=205+j*72
   at(640-367*q,y,1-.23*q,()=>{
    box(0,0,335,52,steel,'#101d2e',6);for(let k=0;k<15;k++)line([-145+k*8,-10,-145+k*8,10],muted,2)
    for(let k=0;k<4;k++)dot(66+k*19,0,4,sin(t*9+k+j)>0?mint:steel)
   })
   track(409,y,772,333,E(1.91+j*.13,.92),sky)
  }
  label(640-367*q,557,L[10]);orb(882,327,1.16*q)
  fade(E(2.88),()=>{text(878,532,'AI Agent',64,gold,'Georgia');label(878,599,L[11])})
 }else if(i===7){
  at(640,268,1-.34*E(.17,1.42),()=>orb(0,0,1.61))
  fade(E(.21),()=>text(640,474,'2027',110,paper,'Georgia'))
  fade(E(1.39),()=>text(640,589,L[12],38,gold))
 }else if(i===8){
  fade(1-E(2.29),()=>{for(let j=0;j<3;j++)at(249+j*391,278,E(j*.44),()=>{num(0,0,'0'+(j+1),92,[sky,mint,gold][j]);text(0,105,L[56+j],31)})})
  fade(E(2.21),()=>{heading(L[79]);trip(425,E(2.6,2.58))})
 }
 else if(i===9){
  orb(640,231,.96,sky)
  label(640,403,'01    /    Chatbot',sky)
  fade(E(1.91),()=>text(640,519,L[16],57))
 }else if(i===10){
  let q=E(1.87,.91)
  at(640-252*q,326,1-.36*q,()=>{
   orb(0,-33,1,sky)
   for(let j of [-1,1])at(j*343,9,E(j<0?.07:.85),()=>{num(0,-61,j<0?'₫':'07:00',58,sky);label(0,28,L[j<0?17:18])})
  })
  at(930,339,q,()=>{
   for(let j=2;j>=0;j--){let x=22*j,y=24*j;box(x,y,406,260,muted,ink);line([x-201,y-85,x+201,y-85],steel);for(let k=0;k<3;k++)dot(x-182+18*k,y-107,4,[red,gold,mint][k])}
   jet(-106,-26,.45,gold);num(36,-26,'SGN → HAN',31);box(0,53,300,54,steel);fade(E(3.51),()=>label(0,53,L[60],mint));pointer(121-59*E(3.05),142-72*E(3.05))
   text(0,231,L[19],29,sky)
  })
 }else if(i===11){
  label(640,92,'02    /    '+L[57],mint)
  trip(383,E(.1,2.21))
  for(let j=0;j<2;j++)at(390+j*500,543,E(2.55+1.14*j),()=>{text(0,0,L[20+j],32,j?gold:sky);line([-171,36,171,36],j?gold:sky)})
 }else if(i===12||i===13||i===17){
  let f=i===12?0:i===13?E(.16,1):E(1.81,.85)
  let winner=i===17?2:0
  if(i===17){
   at(640,109,1,()=>{num(0,0,'≤ 07:30',58,gold);label(0,63,L[29])})
  }else{heading(i===12?L[57]:L[16]);label(640,180,L[22]+'    /    '+L[23])}
  for(let j=0;j<3;j++){
   let k=i===12?E(.27+j*.68,.96):1,x=277+j*363
   price(x,367,j,k*(j===winner?1+.14*f:1-.11*f),j===winner?1:1-.74*f,j===winner&&f>.42)
   if(i===17&&j!==winner)fade(f,()=>line([x-117,382,x+117,307],red,4))
   if(i===12&&u>2.76)check(x,550,E(2.82+j*.31))
  }
  if(i!==12)fade(f,()=>text(640,582,i===17?L[64]:L[27]+'  ?',31,i===17?mint:gold))
  label(640,630,L[15])
 }else if(i===14){
  let q=E(2.19,1)
  at(640-274*q,296,1,()=>{clock(0,0,1.23,9,0);num(0,184,'09:00',54);label(0,246,L[28],gold)})
  at(914,296,q,()=>{clock(0,0,1.23,9,10*E(2.56),red);num(0,184,'09:10',54,red);label(0,246,L[29])})
  at(640,307,E(3.3),()=>{line([-95,0,95,0],red,3);arrow(95,0,0,red);text(0,-42,L[30],27,red)})
 }else if(i===15){
  label(640,78,'03    /    AI Agent',gold);const q=E(1.44,1.68)
  orb(640-340*q,287,1.39-.57*q)
  track(410,289,840,289,E(2.24,1.52),gold,80)
  at(968,289,E(2.87,1.03),()=>{clock(0,-12,.83,9,0);num(0,112,'09:00',35,gold)})
  fade(E(.27),()=>label(640,472,L[93],mint))
  fade(E(2.21),()=>text(640,568,L[31],47))
 }else if(i===16){
  let q=E(2.16,2.23)
  label(639,108,L[91])
  track(1023,397,253,397,q,sky,142)
  clock(1023,396,.78,9,0,gold)
  num(1023,536,'09:00',45,gold);label(1023,595,L[75])
  fade(E(.54),()=>{jet(253,386,1.17,sky);label(253,595,L[74]);num(253,536,q>.985?'07:30':'— : —',45,sky)})
  at(638,391,E(2.42),()=>text(0,0,'− '+L[35],42,sky))
 }else if(i===18){
  const q=E(1.73,1.04)
  jet(235,302,1.06,mint);text(235,451,L[38],32);check(235,517,E(.82))
  track(344,302,612,302,q,mint)
  at(638,299,E(2.13),()=>{line([0,-75,0,75],red,6);box(0,0,67,61,gold,ink,9,3);arc(0,-28,22,PI,2*PI,gold,4);dot(0,0,7,gold)})
  at(1008,299,E(2.26),()=>{box(0,0,206,137,muted,ink,14,3);line([-100,-27,100,-27],muted,16);num(-20,24,'••••  2027',25);text(0,151,L[39],32);label(0,217,L[88],red)})
  fade(E(3.31),()=>text(640,602,L[40],34,gold))
 }else if(i>=19&&i<=21){
  const a=i===19?E(.43,2.21):1,step=i===19?-1:i===20?(u<2.78?0:1):2
  
  const ang=j=>-PI/2+tau*j/3
  const x=j=>640+296*cos(ang(j)),y=j=>361+202*sin(ang(j))
  for(let j=0;j<3;j++){
   const b=cl(3*a-j)
   if(!b)continue
   const X=x(j),Y=y(j),A=x(j+1),B=y(j+1)
   const col=[gold,sky,mint][j]
   line([X,Y,mix(X,A,b),mix(Y,B,b)],steel,2)
   const f=i===19?b:step===j?(u*.58)%1:.54
   if(step===j||i===19)pulse(mix(X,A,f),mix(Y,B,f),col)
   arrow(mix(X,A,.61*b),mix(Y,B,.61*b),Math.atan2(B-Y,A-X),col)
  }
  for(let j=0;j<3;j++)at(x(j),y(j),cl(a*3-j),()=>{
   const col=[gold,sky,mint][j];dot(0,0,49,ink);arc(0,0,47,0,tau,col,2)
   if(step===j)arc(0,0,60,t,t+4.6,col,4)
   num(0,0,'0'+(j+1),41,col);text(0,j===0?-78:95,L[41+j],27,col)
  })
  if(i===19)orb(640,358,.61)
  else if(i===20)at(640,336,1,()=>{if(step===0){jet(0,-15,.57,gold);label(0,55,L[80])}else{num(0,-14,'SGN → HAN',31,sky);label(0,43,L[44])}})
  else{num(640,307,'06:55',43);fade(E(1.81),()=>text(640,366,L[45],30,red));const rr=E(2.28,2.25)
   if(rr>0){let a=2.58+rr*1.43
    arc(640,348,365,2.58,2.58+rr*1.43,gold,2.7)
    pulse(640+365*cos(a),348+365*sin(a),gold)}
   fade(E(3.19),()=>text(640,645,L[46]+'  ↻',28,gold))}
 }else if(i===22){
  heading(L[47])
  for(let j=0;j<3;j++)at(280+j*360,325,E(j*.38),()=>{num(0,0,['09:10','08:10','06:55'][j],61,muted);line([-96,21,96,-15],red,4);label(0,78,j===2?L[45]:'> 07:30',red)})
  fade(E(2.68),()=>text(640,567,L[68],40,gold))
 }else if(i===23){
  orb(640,234,.78)
  for(let j=0;j<2;j++){const X=338+j*604,c=j?sky:gold;track(640,330,X,433,E(j*.99),c);at(X,505,E(.45+j*.99),()=>text(0,0,L[48+j],40,c))}
  fade(E(3.4),()=>label(640,613,L[50],mint))
 }else{
  let q=E(1.08,1.84)
  for(let j=0;j<4;j++){
   let x=640+441*cos(tau*j/4+.35+t*.14),y=309+178*sin(tau*j/4+.35+t*.14)
   track(640,309,x,y,q,steel)
   at(x,y,q,()=>orb(0,0,.53,[sky,mint,gold,red][j]))
  }
  orb(640,309,1.21-.45*q)
  fade(E(2.83),()=>text(640,592,L[51],40))
 }
 g.restore()
}
