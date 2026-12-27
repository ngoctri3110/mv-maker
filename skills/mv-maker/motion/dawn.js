// Additional illustration passes for the narrated morning-flight episode.
function drawDawn({g,data,i,t,u,d,p,L,T,E,e,cl,mix,at,fade,text,num,line,box,dot,light,pulse,arc,track,jet,check,label,heading,mail,pointer,clock,orb,trip,price,bg,ink,paper,sky,gold,mint,red,muted,steel}){
 const A=data.art,{PI,sin,cos}=Math,R=j=>{const v=sin(j*47.993+43)*19983;return v-Math.floor(v)}
 const rect=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)}
 const poly=(q,c)=>line([...q,q[0],q[1]],c,.7,c)
 function grad(y,h,...cols){let b=g.createLinearGradient(0,y,0,y+h);cols.forEach((c,j)=>b.addColorStop(j/(cols.length-1),c));return b}
 function oval(x,y,w,h,c,r=0){g.beginPath();g.ellipse(x,y,w,h,r,0,PI*2);g.fillStyle=c;g.fill()}
 function skyline(day=true){
  rect(0,0,1280,720,day?grad(0,506,'#101633','#333466','#b56072','#ffae68','#ffe19a'):grad(0,530,'#060f23','#1f3154','#63617b'))
  for(let j=0;j<62;j++)dot(R(j)*1280,R(j+89)*230,R(36+j)*1.4,'#fff9de8a')
  let sunY=332-106*e(u/2.2)
  if(day){light(861,sunY,390,'#ffd585','c3');dot(861,sunY,81,'#fff2bb')}
  for(let j=0;j<37;j++)oval((R(j+45)*1520+13*t)%1520-110,114+R(j+34)*226,25+R(j)*165,1+R(j+23)*5,'#ffe2b02e')
  for(let l=0;l<3;l++){
   let x=-170-t*(l+1)*4%70
   for(let j=0;x<1300;j++){
    let s=j+117*l,w=19+R(s)*51,h=(53+R(s+1)*152)*(1-.19*l),y=436-h+l*13
    rect(x,y,w,500-y,['#835267','#443654','#192440'][l])
    rect(x,y,w*.25,500-y,'#091a392b')
    if(j%3===0)line([x+10,y,x+10,y-24],steel,1)
    for(let k=0;k<13;k++)if(R(s*23+k)>.51)rect(x+6+Math.floor(k/5)*6,y+10+k%5*12,3,5,'#ffe5a390')
    x+=w+2
   }
  }
  at(294-9*u,465,1,()=>{
   for(let j=0;j<5;j++){let h=[221,276,351,303,248][j],x=-58+j*23;rect(x,-h,24,h,'#1c2544');rect(x,-h,5,h,'#80596a');for(let n=8;n<h;n+=7)rect(x+7,-n,15,1,'#9890aa70')}
   line([0,-349,0,-417],'#273351',3);dot(0,-418,2,red)
  })
  rect(0,463,1280,257,grad(463,230,'#4d4c6a','#1b314f','#091322'))
  for(let j=0;j<395;j++){let y=R(j+8)*248;rect((R(j)*1310+sin(t*1.9+j)*13)%1310,463+y,5+R(j+46)*69,1.5,'#9fbada40');if(j<96)rect(852+sin(j*8)*y*.62+sin(j+t)*11,463+y,4+R(j)*41,1.8,'#ffc3839c')}
  for(let j=0;j<2;j++){
   const x=470+573*j
   for(let k=-9;k<=9;k++)line([x,323+Math.abs(k)*5,x+k*26,472],'#302940',1.7)
   poly([x-22,487,x-4,305,x+4,305,x+22,487,x+10,487,x,364,x-11,487],'#151934')
  }
  rect(0,470,1280,11,'#101729')
  for(let n=0;n<20;n++){let x=(n*91+88*t)%1350;rect(x,466,9,4,gold)}
  for(let j=0;j<6;j++){let x=(125*t+53*j)%1500-90,y=97+26*sin(j)+13*sin(t*3+j);line([x-13,y-5*sin(t*6+j),x,y,x+13,y-7*sin(t*6+j)],'#27243c',2)}
 }
 function blinds(q){
  for(let side of [-1,1])at(side<0?0:1280,0,1,()=>{g.scale(-side,1);let w=700-602*q;poly([0,0,w,0,w-81*q,720,0,720],'#10162b');for(let j=0;j<9;j++)poly([w*(j+.1)/10,0,w*(j+.64)/10,0,(w-81*q)*(j+.4)/10,720,(w-81*q)*j/10,720],'#19213a')})
 }
 function alarm(x,y,k){
  at(x,y,k,()=>{
   oval(0,115,305,32,'#050b17ae')
   for(let a of [-1,1])box(157*a,106,49,23,ink,'#17152a',5)
   box(0,-107,113,26,'#ffb483','#ab686b',7)
   box(0,0,473,218,'#ffcd98',grad(-112,220,'#cd896e','#543752','#1f1f37'),38,3)
   box(0,3,439,183,'#623b51','#101124',29,4)
   light(0,0,203,'#ff794a','2d')
   for(let j=0;j<4;j++){
    const b=[-188,-104,34,118][j]
    for(let [a,v,h,w] of [[0,-63,68,0],[0,63,68,0],[0,-59,0,54],[0,6,0,54],[68,-59,0,54],[68,6,0,54],[0,0,68,0]]){
     const on=j===1?(a===68||v===-63):v!==0
     line([b+a,v,b+a+h,v+w],on?'#ffbb73':'#2a1b2b',9)
    }
   }
   if(t%1<.66){dot(0,-24,7,gold);dot(0,24,7,gold)}
  })
 }
 function plant(x,y,k){at(x,y,k,()=>{
  for(let j=-3;j<=3;j++){let X=j*27,Y=-137+Math.abs(j)*19;line([0,-32,X,Y],mint,2);oval(X,Y,16,46,j%2?'#388281':'#1c5664',j*.3+.09*sin(t+j))}
  poly([-54,-63,54,-63,36,0,-36,0],'#b56951');rect(-57,-68,114,16,'#eb9b67')
 })}
 if(i===0){
  skyline()
  if(u<1.87){
   rect(0,0,1280,720,grad(0,520,'#101532c0','#26113906'))
   at(640,145,.97+.06*E(.06,1.74),()=>text(0,0,A[19],65,paper))
   text(640,613,L[0]+'   /   2027',25,paper)
  }else{
   const q=E(1.88,1.24)
   blinds(.68+.32*q)
   rect(0,541,1280,179,grad(541,175,'#8c5c55','#382332','#121324'))
   plant(165,560,1.23)
   at(1060,510,1,()=>{box(0,0,282,52,ink,'#344965',8);box(7,-53,251,51,ink,'#b57962',6);rect(-110,-70,220,28,'#ffdaa6');box(-4,-89,185,21,ink,'#101125',9);line([-68,-100,50,-100],sky,2)})
   alarm(626,419,1.14+.145*q)
   fade(E(2.37),()=>{text(650,117,L[1],23,gold);text(650,191,'2027',87,paper,'Georgia')})
   for(let j=0;j<4;j++){let a=E(3.58+j*.22,.99);if(a>0)mail(1050-860*a,394-245*sin(PI*a)-180*a,.13+.34*a,sky)}
   fade(1-q,()=>rect(0,0,1280,720,'#ffca913b'))
  }
 }else if(i===1){
  const n=Math.floor(38*E(.2,2.95))
  text(640,93,A[0],40)
  for(let j=0;j<38;j++){
   let k=cl((n-j)/3),a=j*.73+t*.37,r=219+j*8
   const x=mix(640+cos(a)*r,640,k),y=mix(354+.47*r*sin(a),354,k)
   if(k<1)at(x,y,.23+.19*R(j),()=>mail(0,0,1,j%3?sky:gold),.27*sin(a),1-k)
  }
  dot(640,354,157,bg);arc(640,354,158,0,PI*2,steel);arc(640,354,158,-PI/2,-PI/2+PI*2*E(.2,2.95),mint,5)
  text(640,352,n,126,mint,'Georgia')
  text(640,590,n<38?L[59]:A[1],33)
 }
 else if(i===3){
  const q=E(1.36,1)
  at(640-294*q,346,1-.25*q,()=>{
   box(0,0,681,400,steel,ink,20)
   for(let j=0;j<3;j++)dot(-295+j*26,-161,7,[red,gold,mint][j])
   line([-338,-124,338,-124],steel)
   num(165,-161,'</>',33,sky)
   for(let j=0;j<3;j++){
    let y=-51+83*j,k=E(j*.31,.4)
    num(-267,y,112+j,24,muted)
    text(-78,y,L[76+j],30,k===1?mint:paper)
    for(let b=0;b<5;b++)rect(62+b*28,y-5,20,10,b/5<k?mint:steel)
    if(!k)text(254,y,'×',43,red)
    check(254,y,k)
   }
  })
  at(909,334,q,()=>{
   box(0,0,335,344,sky,ink,24)
   for(let j of [-1,1])box(93*j,-171,20,49,gold,gold,10)
   clock(0,-31,.86,14,0);num(0,113,'14:00',46,gold);text(0,224,L[7],30)
  })
 }else if(i===5){
  skyline(false);rect(0,0,1280,720,'#020f2e6e')
  at(640,410,1.04,()=>{
   for(let x=-630;x<=640;x+=210)rect(x,-430,13,635,'#121833')
   rect(-720,-68,1440,10,ink);rect(-720,23,1440,7,ink)
   for(let j of [-1,1]){
    let x=238*j
    rect(x-17,30,34,99,'#212e47');box(x,111,117,10,muted,ink)
    box(x,0,344,191,steel,bg,9,5);rect(x-160,-84,320,164,grad(-76,166,'#1a2540','#080e1a'))
    poly([x-160,-84,x-29,-84,x-143,80,x-160,80],'#3343694a')
    dot(x+154,87,2,red)
   }
   plant(12,115,.81)
   rect(-720,114,1440,26,'#b57054');rect(-720,124,1440,23,'#201b2a')
   for(let x of [-338,338]){
    box(x,250,24,150,steel,ink)
    box(x,168,186,147,steel,'#101629',41,4);box(x,138,129,9,steel,ink)
   }
  })
  fade(E(.25)*(1-E(2.1)),()=>text(640,112,A[5],44))
  fade(E(2.4),()=>{text(640,107,L[54],34);pulse(1040,504,red)})
 }else if(i===6){
  const q=E(1.36,1.68)
  at(640-314*q,408,.84+.13*q,()=>{
   const panel=(x,y,c)=>at(x,y,1,()=>{
    poly([-168,0,0,-76,168,0,0,77],c)
    poly([-168,0,0,77,0,122,-168,46],'#193353')
    poly([168,0,0,77,0,122,168,46],'#10243b')
    line([-166,1,0,78,167,1],sky,2)
    for(let k=0;k<9;k++)line([-139+k*8,28+k*3.6,-139+k*8,43+k*3.6],muted,2)
    for(let k=0;k<5;k++)dot(37+k*22,83-k*10,sin(t*7+k)>0?4:2,mint)
   })
   for(let j=0;j<4;j++)panel(0,-j*(59+12*q)-23*E(.05+j*.21),j===3?'#2a5581':'#16335c')
   const a=(t*1.4)%1
   for(let k=0;k<3;k++){const h=-188-33*k-43*a;fade(q*(1-a),()=>line([-91,h,0,h-43,91,h,0,h+43,-91,h],sky,2))}
  })
  label(640-314*q,598,L[10])
  for(let j=-1;j<=1;j++)track(480,326+j*77,767,315,E(1.93+j*.14,1.45),j?sky:mint)
  orb(913,312,1.58*q)
  fade(E(2.83),()=>{text(913,531,'AI Agent',66,gold,'Georgia');label(913,596,L[11])})
 }else if(i===7){
  const offset=E(.05,1.09)
  for(let j=0;j<6;j++){
   let angle=j*PI/3+.21*t
   const x=640+500*cos(angle),y=303+218*sin(angle)
   line([640,303,x,y],'#34415c',1.5)
   at(x,y,.79*offset,()=>{
    dot(0,0,58,ink);arc(0,0,58,0,2*PI,j%2?sky:mint)
    if(j%3===0)mail(0,0,.5,mint);else if(j%3===1)clock(0,0,.39,7,0);else num(0,0,'</>',29,sky)
   })
  }
  dot(640,303,181,bg);orb(640,303,1.82,gold)
  fade(E(1),()=>{rect(0,510,1280,210,grad(510,88,'#07091100',bg));text(640,594,L[12],42)})
 }else if(i===8){
  const q=E(1.97,1.37)
  fade(1-q,()=>{for(let j=0;j<3;j++)at(245+392*j,292,E(-.29+.54*j),()=>{orb(0,0,.86,[sky,mint,gold][j]);text(0,165,L[56+j],32)})})
  fade(q,()=>{
   rect(0,0,1280,720,grad(0,720,'#0a1230','#4e5682','#e88a76','#f9b371'))
   light(1007,368,280,gold,'b0');dot(1007,368,86,'#ffe0a4')
   for(let j=0;j<5;j++){let arr=[-140,780];for(let k=0;k<23;k++)arr.push(-140+84*k-(u*19*j)%84,451+j*53-R(k+j*66)*107);arr.push(1640,785);poly(arr,['#7c627f','#5f4e72','#423c64','#2b2c50','#171e3b'][j])}
   for(let j=0;j<38;j++)oval((R(j)*1510+1780-u*(89+j*3))%1510-120,133+R(j+37)*420,41+77*R(j),R(j+2)*6,'#ffe8cb55')
   at(140+996*E(2.33,3.14),463-193*E(2.47,2.98),1.22,()=>{
    poly([-221,-17,-257,-98,-225,-98,-149,-20,17,-16,-57,-98,-23,-98,83,-12,166,-9,203,6,223,26,192,36,-143,27,-219,4],paper)
    poly([-220,-16,-256,-98,-225,-98,-148,-20],mint)
    poly([-210,2,221,24,177,36,-140,26],sky)
    poly([172,0,201,7,211,16,166,11],ink)
    for(let k=0;k<28;k++)dot(-155+k*11,-2+k*.36,2.3,ink)
    poly([5,7,78,12,-75,99,-126,99],'#d7e9fe')
    box(-17,58,71,28,steel,'#63b4b4',10);oval(15,58,7,13,ink)
    line([-250,-32,-474,-36],paper,2)
   },-.11)
   text(640,109,L[13]+'   →   '+L[14],49)
  })
 }else if(i===11){
  const q=E(0,2.48)
  for(let j=0;j<10;j++){
   const arr=[]
   for(let k=0;k<=76;k++){let a=k/76*PI;arr.push(640-608*cos(a),622-sin(a)*(311-j*24))}
   line(arr,'#2c425e',1.4)
  }
  for(let j=-5;j<6;j++)line([640+104*j,619,640+44*j,332+2*j*j],steel,1)
  rect(0,531,1280,189,grad(531,63,'#07091100',ink))
  trip(408,q)
  text(640,95,'02    /    '+L[57],29,mint)
  for(let j=0;j<2;j++)at(389+502*j,587,E(2.24+j*1.06),()=>{text(0,0,L[20+j],31,j?gold:sky);line([-151,39,151,39],j?gold:sky,2)})
 }
 else if(i===14){
  const q=E(1.94,1.39)
  heading(u<2?L[28]:L[30],u<2?paper:red)
  for(let j=0;j<2;j++)at(j?911:640-270*q,341,j?q:1,()=>{
   const c=j?red:gold
   arc(0,0,147,0,2*PI,c,2)
   dot(0,0,134,ink);clock(0,0,1.2,9,j?10*E(2.39,1.44):0,c)
   if(j)arc(0,0,137,-PI/2,-PI/2+E(2.39,1.44)*PI/3,c,11)
   num(0,209,j?'09:10':'09:00',52,c);label(0,266,L[j?29:28])
  })
  at(640,346,E(3.16),()=>{text(0,0,'+10',56,red,'Consolas')})
 }else if(i===16){
  const q=E(1.5,2.93)
  at(640,367,1,()=>{
   for(let j=-3;j<=3;j++)for(let k=-3;k<=3;k++){
    let x=113*(j-k),y=53*(j+k)
    if(Math.abs(x)>598||Math.abs(y)>166)continue
    poly([x-97,y,x,y-45,x+97,y,x,y+45],'#152943')
    if(Math.abs(y)<62||Math.abs(x)>406)continue
    let h=23+R(j*9+k)*61
    poly([x-52,y-h,x,y-h-24,x+52,y-h,x,y-h+24],'#355878')
    poly([x-52,y-h,x,y-h+24,x,y+24,x-52,y],'#244365')
    poly([x+52,y-h,x,y-h+24,x,y+24,x+52,y],'#112239')
    for(let n=0;n<4;n++)line([x-43+n*10,y-h+10+n*4.6,x-43+n*10,y+n*4.6],n===1?gold:sky,2)
   }
   const path=[[-454,5],[-327,-57],[-207,2],[-80,-56],[161,55],[278,0],[362,39],[452,-4]]
   for(let j=1;j<path.length;j++)line([...path[j-1],...path[j]],steel,16)
   for(let j=1;j<path.length;j++){
    let a=cl(q*7-(j-1)),[X,Y]=path[j-1],[x,y]=path[j],xx=mix(X,x,a),yy=mix(Y,y,a)
    line([X,Y,xx,yy],mint,5)
    if(a>0&&a<1)at(xx,yy-12,1,()=>{box(0,0,64,31,ink,gold,9);rect(-11,-12,24,24,steel);rect(19,-10,5,20,paper);rect(-28,-10,4,20,red)},Math.atan2(y-Y,x-X))
   }
   for(let j of [-1,1])at(453*j,0,1,()=>{
    line([0,0,0,-84],j<0?sky:gold,3);dot(0,-95,52,ink);arc(0,-95,53,0,2*PI,j<0?sky:gold,3)
    if(j<0)jet(0,-95,.63,sky,-.81);else clock(0,-95,.39,9,0)
    text(0,84,j<0?A[7]:A[8],25)
    num(0,139,j<0?(q<.98?'--:--':'07:30'):'09:00',39,j<0?sky:gold)
   })
  })
  text(640,87,L[91],37)
  text(640,592,L[35],45,mint)
 }else if(i===18){
  const q=E(.55,1.54)
  at(400-65*E(2.67,1.61),346,.85+.15*q-.19*E(2.67,1.61),()=>{
   box(0,0,529,296,'#9cdce2','#d6f6ef',20)
   line([-260,-77,260,-77],ink,2)
   text(-100,-113,A[14],22,ink)
   jet(199,-109,.4,ink)
   num(-124,-13,'SGN',46,ink);num(124,-13,'HAN',46,ink)
   line([-58,-14,58,-14],steel,1);jet(0,-14,.36,ink)
   num(-135,85,'06:55',41,ink)
   for(let j=0;j<48;j++)rect(31+j*4,54,1+R(j)*2.8,54,ink)
  },-.075)
  at(942-85*E(2.67,1.61),337,E(1.61)*(1+.26*E(2.67,1.61)),()=>{
   box(0,0,335,210,steel,'#243559',19,3);rect(-166,-64,332,32,ink)
   box(-99,6,46,33,gold,'#dba453',6)
   num(-13,65,'••••  ••••  2027',26,muted)
   dot(0,0,67,ink);arc(0,0,66,0,2*PI*E(2.37,1.86),gold,3)
   arc(0,-12,22,PI,2*PI,gold,5);box(0,10,60,47,gold,ink,7);dot(0,9,6,gold)
  },.098)
  label(415,108,L[38],mint);fade(E(1.74),()=>label(947,108,L[39],gold))
  fade(E(2.84),()=>text(640,592,L[40],42,gold))
 }else if(i===24){
  let q=E(.79,2.17)
  for(let j=0;j<4;j++){
   let a=PI*.25+PI*.5*j+.09*u,x=640+504*cos(a),y=301+209*sin(a),c=[mint,sky,red,gold][j]
   track(640,300,x,y,q,c)
   at(x,y,q,()=>{
    light(0,0,136,c,'37');dot(0,0,83,ink);arc(0,0,83,0,2*PI,c,2)
    if(!j)mail(0,0,.72,c)
    if(j===1)clock(0,0,.6,14,0,c)
    if(j===2)num(0,0,'</>',46,c)
    if(j===3)jet(0,0,.94,c,-.58)
   })
  }
  dot(640,300,119,bg);orb(640,300,1.51-.55*q)
  fade(E(2.71),()=>text(640,601,L[51],41))
 }else return false
 return true
}
