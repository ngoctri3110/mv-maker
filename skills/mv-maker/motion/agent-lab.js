// Reflow the same conceptual illustration on horizontal and vertical canvases.
function paint(canvas,data,i,t){
 const g=canvas.getContext('2d'),W=canvas.width,H=canvas.height,V=H>W,X=V?337:640
 const row=data.rows[i],{kind:k,title,detail:a}=row,st=data.scenes[i][1],u=t-st,p=u/((data.scenes[i+1]?.[1]??data.duration)-st)
 const {sin,cos,PI}=Math,cl=x=>Math.min(1,Math.max(0,x)),E=x=>{x=cl(x);return x*x*(3-2*x)},step=(j)=>E((p-.025-j*.275)*5.1),tau=PI*2
 const dark='#080d18',paper='#faf5e8',cool='#8dd9ff',amber='#ffcf71',green='#76ebc5',scarlet='#ff837b',sub='#b7c8e2',rule='#394960'
 const palette=[cool,amber,green],accent=palette[i%3]
 const R=j=>{let x=sin(j*428.14)*1975;return x-Math.floor(x)}
 function at(x,y,s,fn,r=0,f=1){if(s<=0||f<=0)return;g.save();g.translate(x,y);g.rotate(r);g.scale(s,s);g.globalAlpha*=cl(f);fn();g.restore()}
 function txt(x,y,z,size=34,c=paper,w=W*.85,font='VN'){
  g.font=size+'px '+font;let l=g.measureText(z).width;if(l>w)g.font=Math.floor(size*w/l)+'px '+font
  g.textBaseline='middle';g.textAlign='center';g.fillStyle=c;g.fillText(z,x,y,w)
 }
 function box(x,y,w,h,c,r=9,b=null){g.beginPath();g.roundRect(x-w/2,y-h/2,w,h,r);g.fillStyle=c;g.fill();if(b){g.strokeStyle=b;g.lineWidth=2;g.stroke()}}
 function dot(x,y,r,c){g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,tau);g.fill()}
 function glow(x,y,r,c,op='4a'){let a=g.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,c+op);a.addColorStop(1,c+'00');g.fillStyle=a;g.fillRect(x-r,y-r,r*2,r*2)}
 function ln(pts,c=rule,w=2,fill){g.beginPath();for(let j=0;j<pts.length;j+=2)g.lineTo(pts[j],pts[j+1]);g.lineWidth=w;g.strokeStyle=c;if(fill){g.fillStyle=fill;g.fill()}g.stroke()}
 function ring(x,y,r,c,w=2,ang=tau,off=-PI/2){g.beginPath();g.arc(x,y,r,off,off+ang);g.lineWidth=w;g.strokeStyle=c;g.stroke()}
 function beam(x,y,A,B,q,c){let m=x+(A-x)*q,n=y+(B-y)*q;ln([x,y,m,n],c,2);glow(m,n,28,c);dot(m,n,5,c)}
 function ico(j,c){
  if(j===0){box(0,0,89,63,dark,5,c);ln([-42,-29,0,8,42,-29],c,3);ln([-42,28,-9,1],c);ln([42,28,9,1],c)}
  else if(j===1){ring(-7,-8,34,c,5);ln([17,16,42,41],c,7);ln([-19,-6,-10,3,6,-15],c,3)}
  else if(j===2){ring(0,0,44,c,3);ln([-18,0,-4,14,22,-15],c,6)}
  else if(j===3){ring(0,-16,22,c,6,PI,PI);box(0,14,64,51,dark,7,c);dot(0,10,7,c);ln([0,11,0,26],c,4)}
  else {ln([-47,-4,-13,-8,-35,-39,-22,-39,11,-6,42,-4,54,1,43,7,10,7,-21,42,-34,42,-12,8,-47,5,-55,14,-61,14,-57,0,-61,-14,-55,-14,-47,-4],c,2,c)}
 }
 function globe(x,y,r,c){at(x,y,r/100,()=>{
  glow(0,0,157,c,'39')
  for(let j=0;j<13;j++)for(let m=0;m<22;m++){const angle=tau*m/22+j*.16,lat=(j-6)*.227,z=cos(angle)*cos(lat),h=1+z*.23
   dot(sin(angle)*cos(lat)*98*h,sin(lat)*98*h,1.1+1.45*(1+z),c+(z<0?'55':'ef'))}
  dot(0,0,5,paper)
 },.37)}
 function city(){
  let ramp=g.createLinearGradient(0,-191,0,201);ramp.addColorStop(0,'#0b142700');ramp.addColorStop(.58,'#2b4060');ramp.addColorStop(1,'#090e19')
  box(0,0,V?648:1240,402,ramp,16)
  let day=k==='city'||(k==='night'&&a[0].includes('38'))
  dot(137,day?-67-43*p:-108,54,day?amber:paper);if(!day)dot(119,-125,54,'#112037')
  glow(136,-82,183,day?amber:cool)
  let w=V?313:602
  for(let q=0;q<2;q++)for(let j=0;j<40;j++){
   let X=-w+((j*41+90+2*w)%(w*2)),h=35+R(j+q*67)*132
   if(V&&j>14||!V&&j>28)continue
   box(X,133-h/2,37,h,q?'#101829':'#223552',1)
   for(let b=0;b<12;b++)if(R(b+j*70)>.56&&Math.floor(b/3)*19+16<h)box(X-11+(b%3)*10,143-h+Math.floor(b/3)*19,5,8,(j+b)%3?amber:cool,1)
  }
  for(let n=0;n<66;n++)box(-w+R(n)*w*2,140+R(70+n)*44,8+12*R(n+3),2,n%2?'#ffc67065':'#709ec86a',1)
 }
 g.setTransform(1,0,0,1,0,0);g.lineCap='round';g.lineJoin='round'
 g.fillStyle=dark;g.fillRect(0,0,W,H);glow(X,H*.38,565,'#344c74','59')
 const isTitle=k==='title', large=V?54:52
 if(!isTitle){
  if(V&&title.length>21){
   let parts=title.split(' '),j=1
   for(let z=2;z<parts.length;z++)if(Math.abs(parts.slice(0,z).join(' ').length-title.length/2)<Math.abs(parts.slice(0,j).join(' ').length-title.length/2))j=z
   txt(X,214,parts.slice(0,j).join(' '),52,paper,574);txt(X,278,parts.slice(j).join(' '),52,accent,574)
  }else txt(X,V?232:112,title,large,paper,V?584:1120)
 }
 at(X,V?552:382,1,()=>{
  if(isTitle){
   glow(0,-45,240,accent,'27')
   txt(0,-68,title,62,paper,1110)
   for(let j=0;j<3;j++)at((j-1)*342,65,step(j),()=>{txt(0,0,a[j],29,palette[j],310)})
  }else if(['night','city'].includes(k)){
   city()
   let h=k==='city'?'07:00':a[0].includes('38')?'07:00':a[0].includes('23:')?'23:00':'03:00'
   if(a[0].includes('23:'))h=p<.33?'23:00':p<.71?'03:00':'06:00'
   at(-57,-92,1,()=>txt(0,0,h,97,paper,345,'Consolas'))
   if(!V)txt(0,255,a[Math.min(2,Math.floor(p*3))],33,accent)
  }else if(k==='ticket'){
   const w=V?560:792
   at(0,0,1,()=>{
    box(0,0,w,338,'#e9f6f3',22);box(0,-130,w-14,66,'#bde3e4',13)
    txt(-w*.29,-128,'SGN',30,inkColor());txt(w*.29,-128,'HAN',30,inkColor())
    at(0,-130,.55,()=>ico(4,dark))
    txt(0,-45,a[0],43,dark,w-40)
    txt(0,27,a[1],46,'#075858',w-40)
    for(let j=0;j<60;j++)box((j-30)*6,108,1+3*R(j),45,dark,0)
    for(let j of [-1,1])dot(w*.5*j,66,16,dark)
   },0)
   if(!V)at(0,245,step(2),()=>txt(0,0,a[2],32,amber))
  }else if(k==='bars'){
   const values=row.values||[1,2,3],max=Math.max(...values)
   for(let j=0;j<3;j++){
    const c=palette[j],q=step(j),length=(V?480:827)*(values[j]/max)*q
    let y=(j-1)*132
    txt(0,y-22,a[j],V?30:38,c,V?540:850)
    box(0,y+28,V?480:827,14,rule,5)
    if(length>.1)box(-(V?480:827)/2+length/2,y+28,length,14,c,5)
    if(!V)numTag(-493,y,j+1,c)
   }
  }else if(k==='stock'){
   const lost=i===22
   for(let j=0;j<18;j++){
    if(i===18&&j>=15)continue;const x=(j%6-2.5)*93,y=(Math.floor(j/6)-1)*101
    let color=lost&&j>=12?(j<15?scarlet:rule):j>=15?amber:green
    at(x,y,.87*E((p-j*.018)*4.6),()=>{ln([-14,-30,-41,-18,-30,1,-22,-5,-22,34,22,34,22,-5,30,1,41,-18,14,-30,6,-23,-6,-23,-14,-30],color,3,color+'33');if(lost&&j>=12)txt(0,6,'×',32,scarlet)})
   }
  }else if(k==='code'||k==='browser'){
   at(0,0,1,()=>{
    box(0,-9,925,340,'#09121f',15,rule);for(let j=0;j<3;j++)dot(-424+j*23,-145,6,[scarlet,amber,green][j])
    ln([-461,-113,461,-113],rule,1)
    for(let j=0;j<3;j++)at(0,-64+j*84,1,()=>{
     txt(-385,0,'0'+(j+1),25,mutedColor(),70,'Consolas');txt(0,0,a[j],35,palette[j],646)
     if(p>.25+j*.27)at(377,0,.31,()=>ico(2,green))
    },0,step(j))
   })
  }else if(k==='chat'){
   for(let j=0;j<3;j++){
    let x=(j===1?1:-1)*(V?48:166),y=(j-1)*124, c=palette[j],q=step(j)
    at(x,y+24*(1-q),1,()=>{box(0,0,V?430:640,97,c+'22',32,c);txt(0,1,a[j],V?32:37,c,V?399:590)
     dot((j===1?-1:1)*(V?244:356),0,9,c)
    },0,.22+.78*q)
   }
  }else if(k==='timer'||k==='clock'){
   const n=V?1:3
   for(let j=0;j<n;j++){
    const r=V?163:123,x=(j-1)*(V?0:367),q=step(j),c=palette[j]
    at(x,-23,1,()=>{
     for(let b=0;b<60;b++)at(0,0,1,()=>ln([0,-r,0,-r+(b%5?7:16)],b%5?rule:c,b%5?2:4),tau*b/60)
     if(V){txt(0,-7,'09:10',61,scarlet,254,'Consolas');txt(0,65,'+10',34,amber)}
     else{txt(0,0,a[j],30,c,196);numTag(0,185,j+1,c)}
    },0,.36+.64*q)
   }
  }else if(k==='timeline'){
   ln([-501,0,501,0],rule,3);beam(-500,0,500,0,E(p),goldColor())
   for(let j=0;j<3;j++)at((j-1)*385,0,1,()=>{dot(0,0,13,palette[j]);ln([0,0,0,j===1?83:-83],palette[j],2);txt(0,j===1?123:-122,a[j],32,palette[j],360)},0,.36+step(j))
   if(row.source)txt(0,221,row.source,23,sub)
  }else if(k==='compare'){
   let w=V?251:438
   for(let j=0;j<2;j++)at((j-.5)*(w+45),-43,1,()=>{
    const c=j?green:amber;ring(0,-35,V?69:89,c,2,tau*step(j))
    at(0,-35,.94,()=>ico((i+j)%3,c))
    txt(0,107,a[j],V?27:36,c,w)
   },0,.4+.6*step(j))
   if(!V)at(0,192,step(2),()=>{txt(0,0,a[2],36)})
  }else if(['orbit','orb','loop'].includes(k)){
   globe(0,0,111,amber)
   for(let j=0;j<3;j++){
    let angle=j*tau/3-PI/2
    let x=(V?206:387)*cos(angle),y=(V?170:138)*sin(angle)
    beam(0,0,x,y,step(j),palette[j])
    if(V)at(x,y,.62,()=>{dot(0,0,68,dark);ico(j,palette[j])})
    else{box(x,y,320,75,dark,35,palette[j]);txt(x,y,a[j],28,palette[j],290)}
   }
  }else{
   if(V&&['office','server','plane','map','pay','laptop'].includes(k)){
    if(k==='office')city()
    if(k==='map'){
     let m=540-Math.round(90*E((p-.15)*1.32))
     ring(0,-4,168,rule,3);ring(0,-4,168,amber,7,-0+tau*cl(p*1.2))
     for(let j=0;j<60;j++)at(0,-4,1,()=>ln([0,-158,0,j%5?-151:-139],j%5?rule:cool,3),j*tau/60)
     txt(0,-6,String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0'),71,paper,268,'Consolas')
    }else if(k==='plane'){
     const f=E(p);ln([-225,68,225,68],rule);for(let j=0;j<70;j++){let z=j/70;dot(-225+450*z,68-180*sin(z*PI),2,z<f?amber:rule)}
     at(-225+450*f,68-180*sin(f*PI),.83,()=>ico(4,amber),-.75*cos(f*PI))
     txt(-205,138,'SGN',34);txt(205,138,'HAN',34)
    }else if(k==='server'){globe(0,-84,91,amber);for(let j=0;j<3;j++){box(0,47+55*j,352,47,rule,6,cool);for(let b=0;b<8;b++)dot(-137+b*22,47+55*j,4,sin(t*5+b)>0?green:dark)}}
    else if(k==='pay'){box(0,0,460,266,'#18395d',24,cool);box(0,-73,455,35,dark);at(0,35,1.22,()=>ico(3,amber))}
    else{box(0,0,442,259,dark,14,cool);box(0,140,515,16,sub);if(k==='laptop'){txt(0,-34,'SGN → HAN',40);box(0,53,265,67,green);txt(0,53,a[2],28,dark)}}
    return
   }
   for(let j=0;j<3;j++){
    let x=V?0:(j-1)*395,y=V?(j-1)*140:-39,c=palette[j],f=step(j)
    if(j<2)beam(x+(V?0:91),y+(V?52:0),x+(V?0:304),y+(V?89:0),step(j+1),c)
    at(x,y,V?.66:1,()=>{dot(0,0,83,dark);ring(0,0,84,c,3,tau*(.15+.85*f));at(0,0,1,()=>ico(i===25?3:(i+j)%4,c));if(!V)txt(0,163,a[j],31,c,340)},0,.38+.62*f)
   }
  }
 })
 if(V){
  let j=Math.min(2,Math.floor(p*3))
  if(k==='clock')j=1; if(k==='stock')txt(X,739,'1 × 10',28,sub)
  txt(X,812,a[j],36,accent,565)
 }
 function numTag(x,y,v,c){txt(x,y,'0'+v,25,c,80,'Consolas')}
 function goldColor(){return amber}
 function inkColor(){return dark}
 function mutedColor(){return sub}
}
