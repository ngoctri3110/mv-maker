// Night-blue technology diagrams: a host on the left, glowing signals that travel when the narration names them.
// Pure data in, one canvas frame out. Times are seconds into the scene, resolved from the spoken words in Python.
import {TAU, clamp} from './vendor/motion.js';

const GOLD='#ffcf71', MINT='#76ebc5', ICE='#8dd9ff', RED='#ff837b', SUB='#b7c8e2', RULE='#45617a', DEEP='#0b1626';
const TONES={gold:GOLD, mint:MINT, ice:ICE, red:RED, white:'#fcfaf3'};
const ORDER=[ICE,GOLD,MINT,RED];
const ease=x=>{x=clamp(x);return x*x*(3-2*x);};

export async function loadPictures(images={}) {
  const out={};
  for (const [key,src] of Object.entries(images)) {
    const im=new Image();
    im.src=src;
    await im.decode();
    out[key]=im;
  }
  return out;
}

export function techNight({ctx:g,W,H,tall,label,scene,pictures}) {
  const {kind='title',title='',detail='',kicker='',items=[],nodes=[],events=[],cues=[],values=[],sign='',palette}=scene;
  const [bg,ink]=palette, host=pictures.host;
  // The host keeps a column of its own in landscape, a corner in portrait. The diagram never runs under it.
  const left=host && !tall ? .235*W : .05*W, right=.95*W, X=(left+right)/2, span=right-left;
  const top=tall ? .225*H : .235*H, bottom=tall ? .625*H : detail ? .725*H : .8*H, Y=(top+bottom)/2;

  const at=(x,y,s,fn,rot=0,alpha=1)=>{
    if (s<=.001 || alpha<=.001) return;
    g.save();g.translate(x,y);g.rotate(rot);g.scale(s,s);g.globalAlpha*=clamp(alpha);fn();g.restore();
  };
  const box=(x,y,w,h,r,fill,stroke,lw=3)=>{
    g.beginPath();g.roundRect(x-w/2,y-h/2,w,h,r);
    if (fill) {g.fillStyle=fill;g.fill();}
    if (stroke) {g.strokeStyle=stroke;g.lineWidth=lw;g.stroke();}
  };
  const dot=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,TAU);g.fill();};
  const ring=(x,y,r,c,lw=4,part=1)=>{g.beginPath();g.arc(x,y,r,-TAU/4,-TAU/4+TAU*part);g.strokeStyle=c;g.lineWidth=lw;g.stroke();};
  const line=(pts,c,lw=4)=>{g.beginPath();pts.forEach(([x,y])=>g.lineTo(x,y));g.strokeStyle=c;g.lineWidth=lw;g.stroke();};
  const glow=(x,y,r,c,op='4a')=>{
    const f=g.createRadialGradient(x,y,0,x,y,r);f.addColorStop(0,c+op);f.addColorStop(1,c+'00');
    g.fillStyle=f;g.fillRect(x-r,y-r,2*r,2*r);
  };
  const beam=(a,b,q,c)=>{
    if (q<=0) return;
    const x=a[0]+(b[0]-a[0])*q, y=a[1]+(b[1]-a[1])*q;
    line([a,[x,y]],c+'99',4);
    if (q<1) {glow(x,y,62,c,'bf');dot(x,y,13,c);}
  };

  // Icons share a 200-unit box centred on the origin.
  const ICONS={
    phone:c=>{box(0,0,108,186,20,DEEP,c,6);line([[-20,72],[20,72]],c,5);},
    laptop:c=>{box(0,-14,190,122,12,DEEP,c,6);line([[-110,62],[110,62]],c,10);},
    server:c=>{for (let i=-1;i<2;i++) {box(0,i*60,170,50,12,'#133442',c,4);dot(-58,i*60,7,c);line([[-28,i*60],[62,i*60]],c,5);}},
    database:c=>{
      for (let i=1;i>=-1;i--) {
        g.beginPath();g.ellipse(0,i*48+22,80,24,0,0,Math.PI);g.lineTo(-80,i*48-22);g.lineTo(80,i*48-22);g.closePath();
        g.fillStyle='#133442';g.fill();g.strokeStyle=c;g.lineWidth=5;g.stroke();
        g.beginPath();g.ellipse(0,i*48-22,80,24,0,0,TAU);g.fill();g.stroke();
      }
    },
    cache:c=>{for (let i=2;i>=0;i--) {
      const y=i*34-30;
      g.beginPath();g.moveTo(-88,y);g.lineTo(0,y-38);g.lineTo(88,y);g.lineTo(88,y+22);g.lineTo(0,y+60);g.lineTo(-88,y+22);g.closePath();
      g.fillStyle=c+'d9';g.fill();g.strokeStyle=DEEP;g.lineWidth=5;g.stroke();line([[-88,y],[0,y+38],[88,y]],DEEP,4);
    }},
    cloud:c=>{
      g.beginPath();g.arc(-46,18,42,TAU*.25,TAU*.72);g.arc(0,-22,54,TAU*.56,TAU*.94);g.arc(56,16,44,TAU*.75,TAU*.25);g.closePath();
      g.fillStyle='#133442';g.fill();g.strokeStyle=c;g.lineWidth=6;g.stroke();
    },
    user:c=>{dot(0,-42,38,c);g.beginPath();g.arc(0,76,74,Math.PI,0);g.closePath();g.fillStyle=c;g.fill();},
    robot:c=>{box(0,12,150,118,28,DEEP,c,6);line([[0,-47],[0,-78]],c,6);dot(0,-84,10,c);dot(-32,4,13,c);dot(32,4,13,c);line([[-26,42],[26,42]],c,6);},
    chat:c=>{box(0,-12,176,124,34,DEEP,c,6);line([[-44,50],[-60,86],[-12,50]],c,6);for (let i=-1;i<2;i++) dot(i*38,-12,10,c);},
    mail:c=>{box(0,0,176,120,12,DEEP,c,6);line([[-84,-54],[0,16],[84,-54]],c,6);},
    file:c=>{box(0,0,124,164,12,DEEP,c,6);for (let i=0;i<4;i++) line([[-38,-42+i*30],[i===3?6:38,-42+i*30]],c,6);},
    search:c=>{ring(-14,-14,58,c,11);line([[30,30],[76,76]],c,15);},
    check:c=>{ring(0,0,82,c,6);line([[-34,2],[-8,30],[42,-26]],c,12);},
    cross:c=>{ring(0,0,82,c,6);line([[-30,-30],[30,30]],c,12);line([[30,-30],[-30,30]],c,12);},
    lock:c=>{g.beginPath();g.arc(0,-26,38,Math.PI,0);g.strokeStyle=c;g.lineWidth=10;g.stroke();box(0,32,124,104,16,DEEP,c,6);dot(0,24,12,c);line([[0,28],[0,54]],c,8);},
    clock:c=>{ring(0,0,82,c,6);line([[0,-46],[0,0],[34,20]],c,9);},
    gear:c=>{for (let i=0;i<8;i++) at(0,0,1,()=>box(0,-72,28,34,5,c),i*TAU/8);ring(0,0,54,c,20);},
    brain:c=>{
      const pts=[[-62,-34],[-62,34],[0,-68],[0,0],[0,68],[62,-34],[62,34]];
      for (const a of pts) for (const b of pts) if (a[0]<b[0] && b[0]-a[0]<70) line([a,b],c+'70',3);
      for (const [x,y] of pts) dot(x,y,14,c);
    },
    money:c=>{ring(0,0,82,c,6);ring(0,0,62,c,3);line([[24,-30],[-8,-34],[-24,-14],[20,8],[16,30],[-24,30]],c,9);line([[0,-50],[0,48]],c,7);},
  };
  const picture=(im,size)=>{
    const k=Math.min(size/im.width,size/im.height);
    g.drawImage(im,-im.width*k/2,-im.height*k/2,im.width*k,im.height*k);
  };
  const icon=(node,x,y,s,c,i)=>at(x,y,s,()=>{
    if (pictures['node'+i]) picture(pictures['node'+i],200);
    else (ICONS[node.icon] || ICONS.file)(c);
  });
  const tone=(name,i)=>TONES[name] || ORDER[i%4];

  function flow(t,wide) {
    const n=nodes.length;
    // state so far: later events override earlier ones
    const state=nodes.map(d=>({tag:d.tag || '',tone:d.tone,since:-9})), sends=[];
    let note='', noteAt=0;
    for (const e of events) {
      if (t<e.at) break;
      if (e.send) sends.push(e);
      if (e.node!==undefined) Object.assign(state[e.node],{tag:e.tag ?? state[e.node].tag,tone:e.tone ?? state[e.node].tone,since:e.at});
      if (e.note!==undefined) {note=e.note;noteAt=e.at;}
    }
    const size=wide ? (tall ? 1.5 : 1.75) : tall ? Math.min(.95,(bottom-top)/n*.36/112) : (n>3 ? 1 : 1.22);
    const place=i=>tall && !wide ? [.27*W,top+(bottom-top)*(i+.5)/n] : [left+span*(i+.5)/n,wide ? Y-.04*H : Y-.02*H];
    const pad=112*size;
    if (!wide) for (let i=1;i<n;i++) {
      const [x,y]=place(i-1),[a,b]=place(i);
      line(tall ? [[x,y+pad],[a,b-pad]] : [[x+pad,y],[a-pad,b]],RULE,4);
    }
    for (const e of sends) {
      const [f,to]=e.send, a=place(f), b=place(to), d=Math.sign(to-f), q=ease((t-e.at)/(e.time || .9));
      if (t-e.at>(e.time || .9)+.35) continue;
      beam(tall ? [a[0],a[1]+d*pad] : [a[0]+d*pad,a[1]],tall ? [b[0],b[1]-d*pad] : [b[0]-d*pad,b[1]],q,tone(e.tone,f));
    }
    nodes.forEach((node,i)=>{
      const [x,y]=place(i), s=state[i], c=node.color ? tone(node.color,i) : ORDER[i%4], pop=ease((t-s.since)/.35);
      const shown=ease((t-.08*i)/.4);
      if (s.since>=0) glow(x,y,240*size,tone(s.tone,i),Math.round((1-ease((t-s.since)/1.2))*120).toString(16).padStart(2,'0'));
      icon(node,x,y,size*(.9+.1*shown)*(1+.09*Math.sin(Math.PI*pop)),c,i);
      if (tall && !wide) {
        label(node.label,.45*W,y-(s.tag ? 30 : 0),.5*W,80,46,ink,'left');
        if (s.tag) label(s.tag,.45*W,y+36,.5*W,70,38,tone(s.tone,i),'left');
      } else {
        const col=span/n*.94;
        label(node.label,x,y+112*size+52,col,64,46,ink);
        if (s.tag) label(s.tag,x,y+112*size+(wide ? 122 : 116),col,60,37,tone(s.tone,i));
      }
    });
    if (wide && n===2 && sign) label(sign,X,Y-.04*H,span*.14,150,112,ink);
    if (note) {
      g.globalAlpha=ease((t-noteAt)/.3);
      label(note,X,tall ? .652*H : .222*H,span*.96,58,38,GOLD);
      g.globalAlpha=1;
    }
  }

  const on=(t,i)=>ease((t-(cues[i] ?? 0))/.45);

  const KINDS={
    flow:t=>flow(t,false),
    compare:t=>flow(t,true),
    title:t=>{
      glow(X,Y,.42*H,GOLD,'2b');
      // even rows: no single word left on the last line
      const size=tall ? 104 : 108;
      g.font='800 '+size+'px MV, Arial, sans-serif';
      const total=g.measureText(title).width, rows=Math.ceil(total/(span*.92));
      label(title,X,items.length ? Y-.08*H : Y,rows>1 ? Math.min(span*.92,total/rows*1.2) : span*.92,.3*H,size,ink);
      items.forEach((v,i)=>{
        const x=tall ? X : left+span*(i+.5)/items.length, y=tall ? Y+.09*H+i*.055*H : Y+.15*H;
        g.globalAlpha=on(t,i);if (g.globalAlpha>.01) label(v,x,y,tall ? span*.9 : span/items.length*.92,70,44,ORDER[i%4]);g.globalAlpha=1;
      });
    },
    steps:t=>{
      const n=items.length, r=tall ? Math.min(74,(bottom-top)/n*.36) : Math.min(100,span/n*.3);
      const place=i=>tall ? [.2*W,top+(bottom-top)*(i+.5)/n] : [left+span*(i+.5)/n,Y-.05*H];
      for (let i=1;i<n;i++) {
        const a=place(i-1),b=place(i);
        beam(tall ? [a[0],a[1]+r+8] : [a[0]+r+8,a[1]],tall ? [b[0],b[1]-r-8] : [b[0]-r-8,b[1]],ease((t-(cues[i]??0)+.5)/.5),ORDER[i%4]);
      }
      items.forEach((v,i)=>{
        const [x,y]=place(i), q=on(t,i), c=ORDER[i%4];
        dot(x,y,r,DEEP);ring(x,y,r,RULE,4);ring(x,y,r,c,7,q);
        g.globalAlpha=.35+.65*q;
        label(String(i+1),x,y+2,r*1.4,r*1.5,Math.round(r*.86),c);
        if (tall) label(v,x+r+46,y,W*.955-x-r-46,(bottom-top)/n*.8,44,ink,'left');
        else label(v,x,y+r+82,span/n*.92,120,42,ink);
        g.globalAlpha=1;
      });
    },
    loop:t=>{
      const n=items.length, rx=tall ? .29*W : .27*span, ry=tall ? .15*H : .2*H;
      const place=i=>[X+rx*Math.cos(TAU*i/n-TAU/4),Y+ry*Math.sin(TAU*i/n-TAU/4)];
      g.beginPath();g.ellipse(X,Y,rx,ry,0,0,TAU);g.strokeStyle=RULE;g.lineWidth=4;g.stroke();
      const a=t*.9-TAU/4, sx=X+rx*Math.cos(a), sy=Y+ry*Math.sin(a);
      glow(sx,sy,70,GOLD,'cc');dot(sx,sy,12,GOLD);
      items.forEach((v,i)=>{
        const [x,y]=place(i), q=on(t,i), c=ORDER[i%4];
        box(x,y,tall ? .4*W : .29*span,104,52,DEEP,q>.5 ? c : RULE,5);
        g.globalAlpha=.4+.6*q;label(v,x,y,(tall ? .36*W : .26*span),84,38,c);g.globalAlpha=1;
      });
    },
    timeline:t=>{
      const n=items.length;
      if (tall) {
        line([[.16*W,top],[.16*W,bottom]],RULE,5);
        items.forEach((v,i)=>{const y=top+(bottom-top)*(i+.5)/n, q=on(t,i), c=ORDER[i%4];
          dot(.16*W,y,10+10*q,c);g.globalAlpha=.3+.7*q;label(v,.23*W,y,.72*W,(bottom-top)/n*.8,46,c,'left');g.globalAlpha=1;});
      } else {
        line([[left,Y],[right,Y]],RULE,5);
        items.forEach((v,i)=>{const x=left+span*(i+.5)/n, q=on(t,i), c=ORDER[i%4], d=i%2 ? 1 : -1;
          line([[x,Y],[x,Y+d*96*q]],c,4);dot(x,Y,10+8*q,c);g.globalAlpha=.3+.7*q;label(v,x,Y+d*152,span/n*(n>2 ? 1.35 : .9),100,42,c);g.globalAlpha=1;});
      }
    },
    chat:t=>{
      const n=items.length, h=Math.min(132,(bottom-top)/n*.78);
      items.forEach((v,i)=>{
        const q=on(t,i), c=ORDER[i%4], w=(tall ? .74 : .62)*span, x=i%2 ? right-w/2 : left+w/2, y=top+(bottom-top)*(i+.5)/n;
        if (q<.01) return;
        g.globalAlpha=q;box(x,y+26*(1-q),w,h,40,c+'22',c,4);label(v,x,y+26*(1-q),w*.9,h*.86,44,c);g.globalAlpha=1;
      });
    },
    list:t=>{
      const n=items.length, h=bottom-top;
      box(X,Y,span*.96,h,26,'#09121f',RULE,4);
      [RED,GOLD,MINT].forEach((c,i)=>dot(X-span*.48+44+i*36,top+36,9,c));
      line([[X-span*.48,top+72],[X+span*.48,top+72]],RULE,3);
      items.forEach((v,i)=>{
        const y=top+72+(h-72)*(i+.5)/n, q=on(t,i), c=ORDER[i%4];
        g.globalAlpha=.22+.78*q;label(v,X-span*.4,y,span*.72,(h-72)/n*.86,44,c,'left');g.globalAlpha=1;
        if (q>.4) at(X+span*.41,y,.27*q,()=>ICONS.check(MINT));
      });
    },
    bars:t=>{
      const n=items.length, max=Math.max(...values), w=span*(tall ? .92 : .82), x=X-w/2;
      items.forEach((v,i)=>{
        const y=top+(bottom-top)*(i+.5)/n, q=on(t,i), c=ORDER[i%4];
        label(v,x,y-34,w*.74,60,42,c,'left');
        if (q>.05) {g.globalAlpha=q;label(String(values[i]),x+w-70,y-34,140,60,42,ink);g.globalAlpha=1;}
        box(X,y+26,w,24,12,'#1b2b41');if (q>.02 && values[i]>0) box(x+w*values[i]/max*q/2,y+26,Math.max(24,w*values[i]/max*q),24,12,c);
      });
    },
    number:t=>{
      const q=on(t,0);
      glow(X,Y,.4*H,GOLD,'33');
      label(items[0],X,Y-.03*H,span*.94,.34*H,Math.round((tall ? 210 : 250)*(.86+.14*q)),GOLD);
      if (items[1]) {g.globalAlpha=on(t,1);if (g.globalAlpha>.01) label(items[1],X,Y+.17*H,span*.9,110,48,ink);g.globalAlpha=1;}
    },
  };

  return t=>{
    g.lineCap='round';g.lineJoin='round';
    g.fillStyle=bg;g.fillRect(0,0,W,H);
    glow(host && !tall ? .2*W : .3*W,.66*H,.62*Math.max(W,H),'#0a7f8c','4d');
    glow(.78*W,.3*H,.5*Math.max(W,H),'#30487f','40');
    g.fillStyle='#42608655';
    for (let x=36;x<W;x+=74) for (let y=36;y<H;y+=74) g.fillRect(x,y,3,3);
    if (kicker) label(kicker,tall ? W/2 : X,tall ? .088*H : .062*H,span*.9,44,28,GOLD);
    if (kind!=='title') label(title,tall ? W/2 : X,tall ? .15*H : .135*H,tall ? .88*W : span,tall ? .1*H : .1*H,tall ? 76 : 72,ink);
    if (host) {
      const h=tall ? .195*H : .56*H, w=h*host.width/host.height, breathe=1+.006*Math.sin(t*2.1);
      const x=tall ? .14*W : .118*W, foot=tall ? .955*H : .9*H;
      g.fillStyle='#02071199';g.beginPath();g.ellipse(x,foot,w*.42,h*.022,0,0,TAU);g.fill();
      g.drawImage(host,x-w/2,foot-h*breathe,w,h*breathe);
    }
    KINDS[kind](t);
    if (detail) label(detail,tall ? W/2 : X,tall ? .688*H : .775*H,span*.94,58,34,SUB);
    return true;
  };
}
