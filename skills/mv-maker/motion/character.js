// A reusable 3D cartoon character: lit body, two-bone arms, and a face drawn on the head so that brows, eyes
// and mouth stay readable at phone size. update() is a pure function of its arguments.
import {TAU, clamp, lerp} from './vendor/motion.js';
import {NOINK} from './stage.js';

const INK='#2b1a2e';

/** Names must match LOOKS in scripts/cast.py. */
export const LOOKS={
  linh:{skin:'#f8cfae',hair:'#3b2438',top:'#e0604f',legs:'#3c4a6b',style:'long',lash:true},
  minh:{skin:'#efbd93',hair:'#2a2638',top:'#3f8fc4',legs:'#39405c',style:'short',glasses:true},
  'bac-si':{skin:'#f3c69c',hair:'#33283c',top:'#f3f1ee',legs:'#46707c',style:'side',coat:'#4fa3a0'},
  'ky-su':{skin:'#e9b184',hair:'#33243a',top:'#2f9c93',legs:'#4a4058',style:'helmet',hat:'#f2a33c'},
  ba:{skin:'#f0c3a0',hair:'#d9d5de',top:'#8a5a9c',legs:'#4c3f5e',style:'bun',glasses:true,age:true},
  robot:{skin:'#c9d4e6',hair:'#6f7f9c',top:'#9fb0cb',legs:'#5b6a88',style:'robot',glow:'#6fe9ff'}
};

// brow height, brow slant (+ is stern), eye opening, smiling lower lid, pupil size, mouth curve, mouth width,
// resting mouth opening, blush, lift of one brow, gaze up
const M=(brow,slant,eye,lid,pupil,curve,width,open,blush,one=0,up=0)=>({brow,slant,eye,lid,pupil,curve,width,open,blush,one,up});
/** Names must match MOODS in scripts/cast.py. */
export const MOODS={
  neutral:M(0,0,1,0,1,.3,1,0,.25),
  happy:M(.35,-.1,1,.35,1.08,1,1.2,.12,.7),
  laugh:M(.5,-.15,0,1,1,1,1.35,.7,.8),
  sad:M(.15,-.95,.72,0,1.05,-.9,.85,0,.1),
  angry:M(-.75,1.1,.78,.1,.78,-.8,1,.05,.55),
  shocked:M(1.25,-.25,1.32,0,.62,0,.62,.85,0),
  worried:M(.45,-.8,1.06,0,.85,-.55,.8,.05,0),
  thinking:M(.05,.1,.82,.05,.95,-.12,.65,0,.1,1,.6),
  smug:M(-.05,.25,.55,.35,.95,.75,.9,0,.35,.8),
  determined:M(-.45,.75,.88,.2,.9,.2,.95,0,.2)
};
/** Names must match MOVES in scripts/cast.py. */
export const MOVES=['idle','explain','point','think','shrug','cheer','wave','facepalm','stop','crossed','nod','shake','lean','startle'];

/** Fast out, overshoot, settle. 0 before the cue, 1 at rest about 0.4 s later. */
export function hit(dt,rise=.13,over=.26,settle=.3) {
  if (dt<=0) return 0;
  if (dt<rise) return 1-(1-dt/rise)**2;
  const k=(dt-rise)/settle;
  return k>=1 ? 1 : 1+over*Math.sin(Math.PI*k)*(1-k);
}

/** Hands relative to the feet, plus body and head attitude. d is the side of the partner or board (-1 or 1). */
function gesture(name,d,t,dt,voice,seed,reach) {
  const g={near:[d*.37,.5,.1],far:[-d*.37,.5,.1],roll:0,pitch:0,up:0,yaw:0,nod:0,tilt:0,shoulder:0,finger:0,squash:0};
  const wave=Math.sin(t*2.1+seed), beat=voice*.09;
  switch (name) {
  case 'explain':
    g.near=[d*(.56+.05*wave),.92+.06*Math.sin(t*3.1+seed)+beat,.4];
    g.far=[-d*.42,.74+.04*Math.sin(t*2.7)+beat*.6,.36];g.tilt=.05*wave;break;
  case 'point':
    if (reach==='pair-board') {  // the outer arm points up, clear of the partner's face
      g.far=[-d*.56,1.72+beat*.3,.24];g.roll=d*.05;g.finger=-1;break;
    }
    g.near=reach==='high' ? [d*.62,1.62+beat*.3,.3] : reach==='tight' || reach==='pair' ? [d*.52,1.12+beat*.3,.56] : [d*.84,1.2+beat*.3,.3];g.far=[-d*.4,.56,.12];g.roll=-d*.09;g.finger=1;break;
  case 'think': g.near=[d*.14,1.06,.52];g.far=[-d*.06,.78,.36];g.tilt=-d*.15;g.nod=-.1;break;
  case 'shrug': g.near=[d*.58,1,.36];g.far=[-d*.58,1,.36];g.shoulder=.085;g.tilt=d*.2;break;
  case 'cheer': {
    const hop=Math.abs(Math.sin(t*7+seed))*Math.exp(-dt*.5);
    g.near=[d*.62,1.55+.05*Math.sin(t*14),.12];g.far=[-d*.62,1.55+.05*Math.cos(t*14),.12];g.up=.16*hop;g.nod=-.12;break;
  }
  case 'wave':
    if (reach.startsWith('pair')) {g.far=[-d*(.6+.1*Math.sin(t*11)),1.5,.18];g.tilt=-d*.1;break;}
    g.near=[d*(.68+.12*Math.sin(t*11)),1.5,.18];g.tilt=d*.1;break;
  case 'facepalm': g.near=[d*.09,1.33,.7];g.nod=.2;g.pitch=.05;g.tilt=-d*.1;break;
  case 'stop': g.near=[d*.3,1.08,.68];g.far=[-d*.3,1.08,.68];g.pitch=-.1;break;
  case 'crossed': g.near=[-d*.17,.84,.4];g.far=[d*.17,.77,.42];g.roll=-d*.03;break;
  case 'nod': g.nod=dt<.95 ? .24*Math.sin(dt*TAU/.47)*(1-dt/.95)+.05 : 0;break;
  case 'shake': g.yaw=dt<1.1 ? .42*Math.sin(dt*TAU/.42)*(1-dt/1.1) : 0;break;
  case 'lean': g.pitch=.34;g.near=[d*.5,.78,.42];g.far=[-d*.42,.55,-.05];g.nod=-.18;break;
  case 'startle': {
    const j=dt<.42 ? Math.sin(Math.PI*clamp(dt/.42)) : 0;
    g.near=[d*.52,1.1,.42];g.far=[-d*.52,1.1,.42];g.pitch=-.2;g.up=.24*j;g.shoulder=.06;break;
  }
  }
  return g;
}
const mix=(a,b,k)=>{
  const o={};
  for (const key in a) o[key]=Array.isArray(a[key]) ? a[key].map((v,i)=>lerp(v,b[key][i],k)) : lerp(a[key],b[key],k);
  return o;
};

/** acting: [{at, mood?, do?, look?}] sorted by time. The change lands on its cue, so it starts a little earlier. */
const LEAD=.1;
function at(acting,field,t,first) {
  let now={value:first,dt:99}, before=now;
  for (const a of acting) {
    if (a[field]===undefined || t<a.at-LEAD) continue;
    before=now;now={value:a[field],dt:a.at<=.05 ? 99 : t-a.at+LEAD};
  }
  return {now,before};
}

function drawFace(g,W,H,c,f) {
  g.clearRect(0,0,W,H);
  const bot=c.style==='robot', cx=W/2, eyeY=H*.44, gap=W*.185, line=bot ? c.glow : INK;
  g.lineCap=g.lineJoin='round';
  if (bot) {
    g.fillStyle='#141c33';g.beginPath();g.roundRect(W*.06,H*.1,W*.88,H*.78,H*.2);g.fill();
    g.shadowColor=c.glow;g.shadowBlur=16;
  } else {
    for (const s of [-1,1]) {
      const r=g.createRadialGradient(cx+s*W*.31,H*.63,0,cx+s*W*.31,H*.63,W*.1);
      r.addColorStop(0,`rgba(240,95,95,${.5*f.blush})`);r.addColorStop(1,'rgba(240,95,95,0)');
      g.fillStyle=r;g.fillRect(cx+s*W*.31-W*.1,H*.63-W*.1,W*.2,W*.2);
    }
  }
  for (const s of [-1,1]) {
    const x=cx+s*gap, open=clamp(f.eye*(1-f.blink),0,1.4), rx=W*.083, ry=H*.148*open;
    if (open<.16) { // closed: a happy arc or a resting lid
      g.strokeStyle=line;g.lineWidth=W*.02;g.beginPath();
      const arc=f.lid>.6 ? -1 : 1;
      g.moveTo(x-rx,eyeY+arc*H*.01);g.quadraticCurveTo(x,eyeY+arc*H*.085,x+rx,eyeY+arc*H*.01);g.stroke();
    } else if (bot) {
      g.fillStyle=line;g.beginPath();
      g.ellipse(x+f.gx*W*.03,eyeY+f.gy*H*.05,rx*.62*Math.sqrt(f.pupil),ry*.82,0,0,TAU);g.fill();
      if (f.lid>.25) {
        g.shadowBlur=0;g.fillStyle='#141c33';g.beginPath();
        g.ellipse(x+f.gx*W*.03,eyeY+H*(.2-.06*f.lid),rx*1.05,H*.1,0,0,TAU);g.fill();g.shadowBlur=16;
      }
    } else {
      g.save();
      g.beginPath();g.ellipse(x,eyeY,rx,ry,0,0,TAU);g.fillStyle='#fffdf8';g.fill();g.clip();
      const px=x+f.gx*rx*.42, py=eyeY+f.gy*ry*.38, pr=rx*.62*f.pupil;
      g.fillStyle='#5a3427';g.beginPath();g.ellipse(px,py,pr,pr*1.18,0,0,TAU);g.fill();
      g.fillStyle='#1b1020';g.beginPath();g.ellipse(px,py,pr*.66,pr*.82,0,0,TAU);g.fill();
      g.fillStyle='#fff';g.beginPath();g.arc(px-pr*.32,py-pr*.42,pr*.3,0,TAU);g.fill();
      g.beginPath();g.arc(px+pr*.34,py+pr*.46,pr*.15,0,TAU);g.fill();
      g.fillStyle='rgba(60,25,50,.2)';g.fillRect(x-rx,eyeY-ry,rx*2,ry*.42);
      if (f.lid>.05) { // cheek pushes the lower lid up
        g.fillStyle=c.skin;g.beginPath();g.ellipse(x,eyeY+ry*(1.75-.62*f.lid),rx*1.35,ry,0,0,TAU);g.fill();
      }
      g.restore();
      g.strokeStyle=INK;g.lineWidth=W*(c.lash ? .021 : .016);
      g.beginPath();g.ellipse(x,eyeY,rx,ry,0,Math.PI*1.04,Math.PI*1.96);g.stroke();
      g.lineWidth=W*.008;g.beginPath();g.ellipse(x,eyeY,rx,ry,0,Math.PI*.15,Math.PI*.85);g.stroke();
      if (c.lash) {
        g.lineWidth=W*.014;g.beginPath();g.moveTo(x+s*rx*.93,eyeY-ry*.36);g.lineTo(x+s*rx*1.36,eyeY-ry*.72);g.stroke();
      }
    }
    // Brows carry most of the feeling: slant turns the inner end down (stern) or up (sad).
    const by=eyeY-H*(.215+.062*f.brow+(s>0 ? .06*f.one : 0)), k=f.slant*H*.055;
    g.strokeStyle=bot ? line : c.age ? '#a59fae' : c.hair;g.lineWidth=W*(c.lash ? .021 : .028);
    g.beginPath();g.moveTo(x-s*rx*.98,by+k);g.quadraticCurveTo(x,by-H*.034,x+s*rx*1.05,by-k*.7);g.stroke();
  }
  if (c.glasses) {
    g.strokeStyle='#3c2c4c';g.lineWidth=W*.014;
    for (const s of [-1,1]) {g.beginPath();g.ellipse(cx+s*gap,eyeY+H*.01,W*.122,H*.195,0,0,TAU);g.stroke();}
    g.beginPath();g.moveTo(cx-gap+W*.122,eyeY);g.quadraticCurveTo(cx,eyeY-H*.045,cx+gap-W*.122,eyeY);g.stroke();
  }
  if (!bot) {
    g.strokeStyle='rgba(120,55,55,.55)';g.lineWidth=W*.012;
    g.beginPath();g.moveTo(cx-W*.017,H*.585);g.quadraticCurveTo(cx,H*.615,cx+W*.021,H*.583);g.stroke();
  }
  // Mouth: opening follows the voice, brightness of the sound widens or rounds it.
  const my=H*.735, w=W*.088*f.width*(1+.28*f.wide), o=f.open, bend=f.curve*H*.05;
  if (o<.09) {
    g.strokeStyle=line;g.lineWidth=W*.019;
    g.beginPath();g.moveTo(cx-w,my-bend*.5);g.quadraticCurveTo(cx,my+bend*1.4,cx+w,my-bend*.5);g.stroke();
  } else {
    const drop=H*(.035+.16*o), top=my-H*.02;
    g.beginPath();g.moveTo(cx-w,top-bend*.35);g.quadraticCurveTo(cx,top+bend*.45,cx+w,top-bend*.35);
    g.bezierCurveTo(cx+w*1.02,top+drop*.85,cx+w*.5,top+drop,cx,top+drop);
    g.bezierCurveTo(cx-w*.5,top+drop,cx-w*1.02,top+drop*.85,cx-w,top-bend*.35);g.closePath();
    g.fillStyle=bot ? c.glow : '#7c2236';g.fill();
    if (!bot) {
      g.save();g.clip();
      g.fillStyle='#ee7f80';g.beginPath();g.ellipse(cx,top+drop*1.02,w*.72,drop*.42,0,0,TAU);g.fill();
      g.fillStyle='#fffaf2';g.fillRect(cx-w*.8,top-H*.03,w*1.6,H*.03+Math.min(H*.034,drop*.3));
      g.restore();
    }
    g.strokeStyle=line;g.lineWidth=W*.014;g.stroke();
  }
  if (c.age) {
    g.strokeStyle='rgba(120,60,60,.4)';g.lineWidth=W*.009;
    for (const s of [-1,1]) {g.beginPath();g.moveTo(cx+s*W*.13,H*.64);g.quadraticCurveTo(cx+s*W*.165,H*.71,cx+s*W*.145,H*.77);g.stroke();}
  }
  g.shadowBlur=0;
}

export function createCharacter(st,{look='linh',colors={},seed=0}={}) {
  const {T,scene,keep,mat,geo,put}=st, c={...LOOKS[look],...colors}, bot=c.style==='robot';
  const root=new T.Group(), body=new T.Group(), torso=new T.Group(), head=new T.Group();
  scene.add(root);root.add(body);body.add(torso);torso.add(head);
  const skin=mat(c.skin,{roughness:.75,emissive:c.skin,emissiveIntensity:bot ? 0 : .16}), top=mat(c.top), legs=mat(c.legs), hair=mat(c.hair,{roughness:.6});
  const shoe=mat('#33263c',{roughness:.6}), extra=mat(c.coat || c.hat || c.hair,{roughness:.6});
  const capsule=(r,l)=>keep(new T.CapsuleGeometry(r,l,8,18));
  // Legs stay planted while the body leans and breathes above them.
  const base=new T.Group();root.add(base);
  for (const s of [-1,1]) {
    put(base,capsule(.095,.3),legs,[s*.13,.27,0],[1]);
    put(base,geo.ball,shoe,[s*.14,.065,.055],[.125,.075,.19]);
  }
  torso.position.y=.42;
  const profile=[[0,0],[.24,.0],[.31,.07],[.31,.2],[.265,.42],[.2,.6],[.09,.67],[0,.68]].map(p=>new T.Vector2(...p));
  const curve=new T.SplineCurve(profile).getPoints(28).map(p=>new T.Vector2(Math.max(0,p.x),p.y));
  put(torso,keep(new T.LatheGeometry(curve,30)),top,[0,0,0],[1,1,.82]);
  if (c.coat) { // open white coat over a coloured shirt, with a stethoscope
    put(torso,geo.ball,extra,[0,.42,.12],[.115,.2,.14]);
    put(torso,keep(new T.TorusGeometry(.15,.018,8,24,Math.PI)),shoe,[0,.47,.2],[1],[-.42,0,Math.PI]);
    put(torso,geo.ball,mat('#c8d2dc',{metalness:.5,roughness:.3}),[.13,.25,.262],[.04,.04,.02]);
  } else if (bot) {
    put(torso,geo.box,mat('#42506e'),[0,.33,.235],[.24,.18,.07]);
    for (let i=0;i<3;i++) put(torso,geo.ball,keep(new T.MeshBasicMaterial({color:i ? c.glow : '#ffb35c'})),[(i-1)*.07,.33,.275],[.02]);
  } else put(torso,geo.tube,mat(c.style==='helmet' ? c.hat : '#fff4e2'),[0,c.style==='helmet' ? .13 : .605,0],
    c.style==='helmet' ? [.325,.055,.268] : [.135,.05,.115]);

  head.position.y=.66;
  const R=[.46,.435,.42], hy=.4;
  if (bot) {
    const shell=keep(new T.CapsuleGeometry(.4,.16,14,30));shell.rotateZ(Math.PI/2);
    put(head,shell,skin,[0,hy,0],[1,1,1]);
    put(head,geo.tube,hair,[0,hy+.5,0],[.018,.2,.018]);
    put(head,geo.ball,keep(new T.MeshBasicMaterial({color:new T.Color('#ffb35c').multiplyScalar(1.7)})),[0,hy+.62,0],[.055]);
    for (const s of [-1,1]) put(head,geo.tube,hair,[s*.5,hy,0],[.14,.09,.14],[0,0,Math.PI/2]);
  } else {
    put(head,geo.ball,skin,[0,hy,0],R);
    for (const s of [-1,1]) put(head,geo.ball,skin,[s*.455,hy-.03,-.01],[.075,.1,.06]);
  }
  // Hair is geometry, so it takes light, shadow and ink lines like the body.
  const cap=(tilt,size=1.07,depth=1.5)=>put(head,keep(new T.SphereGeometry(1,36,20,0,TAU,0,depth)),c.style==='helmet' ? extra : hair,
    [0,hy+.015,-.015],[R[0]*size,R[1]*size,R[2]*size],[tilt,0,0]);
  const lock=(x,y,z,sx,sy,sz,rz=0,rx=0)=>put(head,geo.ball,hair,[x,hy+y,z],[sx,sy,sz],[rx,0,rz]);
  let sway=null;
  if (c.style==='helmet') {
    cap(-.2,1.1,1.3);
    put(head,geo.tube,extra,[0,hy+.215,.09],[.5,.035,.47],[-.12,0,0]);
    put(head,geo.box,extra,[0,hy+.44,-.03],[.1,.09,.62],[-.12,0,0]);
    lock(-.4,-.02,-.12,.1,.17,.2);lock(.4,-.02,-.12,.1,.17,.2);
  } else if (!bot) {
    cap(-.4);
    lock(0,.02,-.17,.45,.4,.32);
    if (c.style==='long') {
      sway=new T.Group();sway.position.set(0,hy+.1,-.12);head.add(sway);
      put(sway,capsule(.36,.42),hair,[0,-.42,-.06],[1.12,1,.55]);
      for (const s of [-1,1]) put(sway,capsule(.12,.5),hair,[s*.4,-.24,.1],[.8,1,1.1],[0,0,s*.05]);
      lock(-.2,.325,.24,.27,.11,.17,.5);lock(.22,.335,.23,.25,.105,.17,-.55);lock(-.38,.12,.12,.1,.2,.17,.1);lock(.38,.12,.12,.1,.2,.17,-.1);
    } else if (c.style==='short') {
      for (const [x,y,z,s,r] of [[-.24,.33,.24,.17,.5],[-.03,.39,.26,.17,.2],[.19,.36,.25,.18,-.35],[.33,.24,.16,.13,-.8],[0,.48,-.02,.2,0]])
        lock(x,y,z,s,s*.62,s*.8,r);
    } else if (c.style==='side') {
      lock(-.12,.36,.24,.33,.13,.17,.22);lock(.28,.3,.2,.18,.12,.16,-.7);lock(-.39,.02,-.03,.085,.17,.17);lock(.39,.02,-.03,.085,.17,.17);
    } else if (c.style==='bun') {
      lock(0,.5,-.14,.2,.18,.2);lock(-.23,.29,.24,.25,.1,.15,.62);lock(.23,.29,.24,.25,.1,.15,-.62);
    }
  }

  const face=document.createElement('canvas');face.width=640;face.height=520;
  const pen=face.getContext('2d'), map=keep(new T.CanvasTexture(face));
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;
  const spread=.98, patch=keep(new T.SphereGeometry(1,40,30,Math.PI/2-spread,spread*2,.8,1.6));
  const faceMat=bot ? keep(new T.MeshBasicMaterial({map,transparent:true,depthWrite:false}))
    : mat('#ffffff',{map,transparent:true,depthWrite:false,roughness:.75,emissive:'#ffffff',emissiveMap:map,emissiveIntensity:.2});
  const mask=put(head,patch,faceMat,[0,hy,0],bot ? [.545,.415,.425] : R.map(v=>v*1.013));
  mask.castShadow=false;mask.layers.set(NOINK);mask.renderOrder=2;

  const SH=.93, UP=.33, FORE=.33, sleeve=c.style==='robot' ? hair : top;
  const upperGeo=capsule(.08,UP-.02), foreGeo=capsule(.068,FORE-.04);
  const arms=[-1,1].map(()=>{
    const upper=put(root,upperGeo,sleeve,[0,0,0],[1]), fore=put(root,foreGeo,sleeve,[0,0,0],[1]);
    const hand=new T.Group();root.add(hand);
    put(hand,geo.ball,skin,[0,0,0],[.092,.1,.08]);
    put(hand,capsule(.034,.05),skin,[.06,.04,.03],[1],[0,0,-.7]);
    const finger=put(hand,capsule(.028,.13),skin,[0,.13,0],[1]);
    // Soft key light would print the hands on the clothes like stains.
    for (const o of [fore,...hand.children]) o.castShadow=false;
    return {upper,fore,hand,finger};
  });
  const Y=new T.Vector3(0,1,0), a=new T.Vector3(), b=new T.Vector3(), e=new T.Vector3(), dir=new T.Vector3(), pole=new T.Vector3();
  const bone=(o,p,q)=>{o.position.copy(p).lerp(q,.5);o.quaternion.setFromUnitVectors(Y,dir.copy(q).sub(p).normalize());};
  function reach(arm,s,target,lift,frame) {
    a.set(s*.235,SH-.42+lift,0).applyMatrix4(frame);
    b.set(...target);
    dir.copy(b).sub(a);
    // Cartoon arms stretch a little rather than miss the face.
    const want=dir.length(), k=clamp(want/(UP+FORE),1,1.35), len=clamp(want,.12,(UP+FORE)*k*.995);
    dir.normalize();b.copy(a).addScaledVector(dir,len);
    const up=UP*k, fore=FORE*k, along=(up*up-fore*fore+len*len)/(2*len), out=Math.sqrt(Math.max(0,up*up-along*along));
    arm.upper.scale.y=arm.fore.scale.y=k;
    pole.set(s*.75,-.75,-.35);pole.addScaledVector(dir,-pole.dot(dir)).normalize();
    e.copy(a).addScaledVector(dir,along).addScaledVector(pole,out);
    bone(arm.upper,a,e);bone(arm.fore,e,b);
    arm.hand.position.copy(b);arm.hand.quaternion.copy(arm.fore.quaternion);
  }

  /** t scene seconds, clock absolute seconds (keeps idle motion continuous over cuts), voice [open, wide] 0..1.
   *  room: 'high' points up at a board overhead, 'tight' keeps a pointing arm inside a narrow close shot,
   *  'pair' and 'pair-board' keep hands off a partner standing close by. */
  function update({t,clock,acting,voice=[0,0],d=1,yaw=0,gaze,mood='neutral',move='idle',room=''}) {
    const q=clock+seed*1.37, m=at(acting,'mood',t,mood), g=at(acting,'do',t,move), [open,wide]=voice;
    const f=mix(MOODS[m.before.value],MOODS[m.now.value],hit(m.now.dt,.1,.18,.25));
    const now=gesture(g.now.value,d,q,g.now.dt-LEAD,open,seed,room);
    const p=mix(gesture(g.before.value,d,q,99,open,seed,room),now,hit(g.now.dt));
    // A small dip just before a move gives it weight.
    let dip=0;
    for (const x of acting) if (x.do && x.at>.2) dip=Math.max(dip,Math.exp(-(((t-x.at+LEAD+.05)/.05)**2)));
    const breath=Math.sin(q*2.3), drift=Math.sin(q*.83+seed);
    root.rotation.y=yaw;
    body.position.y=p.up-.035*dip+.006*breath;
    body.rotation.set(p.pitch+.012*breath,0,p.roll+.02*drift);
    body.scale.set(1+.03*dip,1-.045*dip+.008*breath,1+.03*dip);
    base.position.y=p.up;
    // The eyes lead, the head follows.
    const [gx,gy]=gaze(t), [hx,hyaw]=gaze(t-.09);
    head.rotation.set(clamp(-hyaw*.2+p.nod+.05*open+.02*Math.sin(q*1.3),-.5,.5),
      hx*.2+p.yaw+.035*Math.sin(q*.7+seed),p.tilt+.03*drift+.03*open*Math.sin(q*5));
    if (sway) sway.rotation.z=-.5*(p.roll+p.tilt)*.5+.035*Math.sin(q*1.9);
    const cycle=2.9+.8*Math.sin(seed*3.1), since=(q+seed)%cycle, change=m.now.dt<.14 ? 1-Math.abs(m.now.dt-.06)/.08 : 0;
    const blink=clamp(Math.max(since<.15 ? 1-Math.abs(since-.075)/.075 : 0,change));
    drawFace(pen,face.width,face.height,c,{...f,blink,gx:clamp(gx,-1,1),gy:clamp(-gy-f.up*.9,-1,1),
      open:Math.max(f.open*(1-.4*open),open),wide});
    map.needsUpdate=true;
    root.updateMatrixWorld(true);
    const frame=new T.Matrix4().copy(body.matrix).multiply(torso.matrix);
    const near=d>0 ? 1 : 0;
    arms.forEach((arm,i)=>{
      const s=i ? 1 : -1, hand=i===near ? p.near : p.far;
      // Targets are given from the feet. Follow the body when it hops or leans.
      const target=[hand[0]-p.roll*hand[1],hand[1]+p.up-.03*dip+.006*breath,hand[2]+p.pitch*hand[1]*.8];
      reach(arm,s,target,p.shoulder,frame);
      const k=clamp(i===near ? p.finger : -p.finger);
      arm.finger.scale.setScalar(Math.max(.001,k));
    });
  }
  return {root,head,update,look:c};
}
