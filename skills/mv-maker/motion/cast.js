// story-cast: one or two characters talk in a lit 3D set, with an optional board that fills up on cue.
// Acting is data (who, when, mood, move, gaze). Without any, the speaker explains and the listener reacts.
import {TAU, clamp, lerp, createRng, smootherstep} from './vendor/motion.js';
import {NOINK, openStage, planks, mottled, texture, speckle} from './stage.js';
import {createCharacter, hit} from './character.js';
import {landings} from './diorama.js';

const BOARD_FONT='800 100px MV, Arial, sans-serif';

function wallpaper(rng) {
  return texture(512,(g,s)=>{
    g.fillStyle='#d6d2d6';g.fillRect(0,0,s,s);
    for (let i=0;i<8;i++) {
      g.fillStyle=i%2 ? 'rgba(255,255,255,.13)' : 'rgba(40,20,60,.05)';g.fillRect(i*s/8,0,s/8,s);
      for (let k=0;k<8;k++) {
        g.fillStyle='rgba(60,35,80,.16)';g.beginPath();
        g.ellipse((i+.5)*s/8,(k+(i%2)*.5+.25)*s/8,7,13,0,0,TAU);g.fill();
      }
    }
    speckle(g,s,rng,160,.07);
  });
}
const panels=rng=>texture(512,(g,s)=>{
  g.fillStyle='#c4c8d2';g.fillRect(0,0,s,s);
  for (let i=0;i<2;i++) for (let k=0;k<2;k++) {
    g.fillStyle='#dfe3ea';g.beginPath();g.roundRect(i*s/2+8,k*s/2+8,s/2-16,s/2-16,14);g.fill();
    g.fillStyle='rgba(30,30,60,.55)';
    for (const [x,y] of [[24,24],[s/2-24,24],[24,s/2-24],[s/2-24,s/2-24]]) {g.beginPath();g.arc(i*s/2+x,k*s/2+y,5,0,TAU);g.fill();}
  }
  speckle(g,s,rng,240,.1);
});

/** Items on the board. Each row slides in and stays, the newest is highlighted. */
function boardPainter(T,keep,items,w,h) {
  const c=document.createElement('canvas');c.width=1024;c.height=Math.round(1024*h/w);
  const g=c.getContext('2d'), map=keep(new T.CanvasTexture(c)), W=c.width, H=c.height;
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;
  const row=(H*.88)/Math.max(items.length,2);
  g.font=BOARD_FONT;
  const widest=Math.max(...items.map(x=>g.measureText(x).width));
  const size=Math.min(row*.56,H*.2,100*W*.76/widest);
  return {map,world:size/W*w,paint(times,t,colors) {
    g.fillStyle=colors.back;g.fillRect(0,0,W,H);
    const shade=g.createLinearGradient(0,0,W,H);
    shade.addColorStop(0,'rgba(255,255,255,.09)');shade.addColorStop(1,'rgba(0,0,0,.16)');g.fillStyle=shade;g.fillRect(0,0,W,H);
    const latest=times.filter(x=>x<=t).length-1;
    items.forEach((text,i)=>{
      const k=hit(t-times[i]+.1);
      if (k<=0) return;
      const y=H*.06+row*(i+.5)+(Math.max(items.length,2)-items.length)*row/2, x=W*.05-(1-k)*W*.12;
      g.globalAlpha=clamp(k);
      g.fillStyle=i===latest ? colors.accent : 'rgba(255,255,255,.12)';
      g.beginPath();g.roundRect(x,y-row*.42,W*.9,row*.84,row*.2);g.fill();
      g.fillStyle=i===latest ? '#160a1c' : '#fff8ea';
      g.beginPath();g.arc(x+W*.055,y,row*.13,0,TAU);g.fill();
      g.font=BOARD_FONT.replace('100px',size+'px');g.textBaseline='middle';g.textAlign='left';g.fillText(text,x+W*.11,y+size*.04);
      g.globalAlpha=1;
    });
    map.needsUpdate=true;
  }};
}

export async function castScene({width,height,palette,scene:cfg,items,span}) {
  const fov=30, st=await openStage(width,height,fov), {T,scene,camera,keep,mat,geo,put,sprite,hue,soft}=st;
  const [bg,,accent,other]=palette, tall=height>width, rng=createRng(41), lab=cfg.set==='lab';
  const people=cfg.cast, two=people.length===2, board=items.length>0;
  const lampColor=new T.Color(accent).lerp(new T.Color('#ffd9a0'),.5), cool=new T.Color('#79d8ff');
  const glow=(c,k)=>keep(new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k)}));
  const wood=planks(rng), dirt=mottled(rng), cloth=texture(512,(g,s)=>{
    g.fillStyle='#dcd8d8';g.fillRect(0,0,s,s);speckle(g,s,rng,500,.07);
  });
  const wall=mat(hue(bg,lab ? .75 : .9,lab ? 1.25 : 1.75),{map:lab ? panels(rng) : wallpaper(rng)});
  wall.map.repeat.set(7,3.5);
  const timber=mat(hue(accent,.55,.55),{map:wood}), dark=mat(hue(bg,.7,.75),{map:dirt}), trim=mat('#efe2cf',{map:wood});
  const steel=mat('#4b5570',{metalness:.35,roughness:.45,map:dirt}), brass=mat(hue(accent,.8,.85),{metalness:.45,roughness:.4});
  const BACK=-2.3;

  // Shell of the set.
  put(scene,geo.quad,wall,[0,2.6,BACK],[15,7.4,1]).castShadow=false;
  const floorMap=lab ? dirt : wood, floor=put(scene,geo.quad,mat(lab ? hue(bg,.6,1.2) : hue(accent,.5,.5),{map:floorMap,roughness:.6}),
    [0,0,1.2],[15,7,1],[-Math.PI/2,0,0]);
  floor.castShadow=false;
  for (let i=0;i<15;i++) put(scene,geo.box,dark,[-7+i,.002,1.2],[.015,.004,7]).layers.set(NOINK);
  put(scene,geo.box,lab ? steel : trim,[0,.11,BACK+.05],[15,.22,.09]);
  if (!lab) {
    put(scene,geo.box,mat(hue(other,.55,.62),{map:wood}),[0,.55,BACK+.02],[15,.9,.05]);
    put(scene,geo.box,trim,[0,1.02,BACK+.06],[15,.07,.1]);
    for (let i=-9;i<=9;i++) put(scene,geo.box,mat(hue(other,.55,.5),{map:wood}),[i*.72,.58,BACK+.05],[.045,.76,.05]);
    // Rugs lie flat: no ink, or their thin edges break into dashes.
    for (const [c,y,r,q] of [[hue(other,.7,.75),.012,tall ? 1.55 : 2.6,1.15],[hue(accent,.42,1.12),.02,tall ? 1.42 : 2.42,1.05],[hue(accent,.6,.9),.028,tall ? 1.1 : 1.95,.8]]) {
      const o=put(scene,geo.tube,mat(c,{map:cloth}),[0,y,.15],[r,.01,q]);o.layers.set(NOINK);o.castShadow=false;
    }
  }

  // Board or window sits behind the speakers. In a tall frame it hangs above their heads.
  const bw=tall ? 2.25 : 2.3, bh=tall ? 1.32 : 1.42, bx=two || tall ? 0 : 1.15, by=tall ? 2.92 : two ? 2.13 : 1.72;
  let painter=null;
  function frame(x,y,w,h,m,inner) {
    put(scene,geo.box,inner,[x,y,BACK+.08],[w,h,.05]).castShadow=false;
    for (const s of [-1,1]) {
      put(scene,geo.box,m,[x+s*(w/2+.04),y,BACK+.11],[.09,h+.17,.12]);
      put(scene,geo.box,m,[x,y+s*(h/2+.04),BACK+.11],[w+.17,.09,.12]);
    }
  }
  const boardZ=two || tall ? 0 : 1.05;
  if (board) {
    painter=boardPainter(T,keep,items,bw,bh);
    frame(bx,by,bw,bh,lab ? steel : timber,mat('#ffffff',{map:painter.map,roughness:.9,emissive:'#ffffff',emissiveMap:painter.map,emissiveIntensity:lab ? .55 : .3}));
  }
  const stars=[];
  function windowAt(x,y,w,h) {
    const sky=texture(256,(g,s)=>{
      const r=g.createLinearGradient(0,0,0,s);r.addColorStop(0,'#1d2350');r.addColorStop(1,'#7a5a94');g.fillStyle=r;g.fillRect(0,0,s,s);
      for (let i=0;i<40;i++) {g.fillStyle=`rgba(255,255,255,${.3+rng()*.6})`;g.beginPath();g.arc(rng()*s,rng()*s*.7,.7+rng()*1.3,0,TAU);g.fill();}
      g.fillStyle='#fff0cc';g.beginPath();g.arc(s*.7,s*.27,17,0,TAU);g.fill();
      g.fillStyle='#2a2650';for (let i=0;i<9;i++) {const q=30+rng()*60;g.fillRect(i*30-8,s-q,28,q);}
      g.fillStyle='#ffd27a';for (let i=0;i<26;i++) g.fillRect(rng()*s,s-6-rng()*50,4,5);
    });
    frame(x,y,w,h,trim,keep(new T.MeshBasicMaterial({map:sky})));
    put(scene,geo.box,trim,[x,y,BACK+.12],[.05,h,.05]);put(scene,geo.box,trim,[x,y,BACK+.12],[w,.05,.05]);
    const drape=mat(hue(accent,.72,.66),{map:cloth});
    for (const s of [-1,1]) for (let i=0;i<4;i++) put(scene,geo.tube,drape,[x+s*(w/2+.02+i*.1),y-.1,BACK+.2],[.075,h+.55,.06]);
    put(scene,geo.tube,brass,[x,y+h/2+.22,BACK+.22],[.03,w+1.1,.03],[0,0,Math.PI/2]);
  }
  const blinkers=[];
  function rack(x,z=BACK+.45) {
    put(scene,geo.box,steel,[x,1.35,z],[1,2.7,.8]);
    for (let i=0;i<9;i++) {
      put(scene,geo.box,mat('#262d44'),[x,.35+i*.27,z+.4],[.86,.21,.04]);
      for (let k=0;k<4;k++) {
        const m=glow([cool,'#7dffb0',accent][Math.floor(rng()*3)],1.5), o=put(scene,geo.box,m,[x-.34+k*.075,.35+i*.27,z+.43],[.035,.035,.02]);
        o.castShadow=false;blinkers.push({o,s:rng()*TAU,r:1.5+rng()*4});
      }
      for (let k=0;k<5;k++) put(scene,geo.box,steel,[x+.08+k*.07,.35+i*.27,z+.425],[.02,.13,.01]);
    }
  }
  if (lab) {
    for (const x of tall ? [-1.75,1.75] : [-4.2,-3.1,3.1,4.2]) rack(x);
    for (let i=0;i<3;i++) put(scene,geo.tube,steel,[0,(tall ? 4.25 : 3.25)+i*.13,BACK+.12],[.045,15,.045],[0,0,Math.PI/2]);
    if (!board) {
      frame(0,by,bw,bh,steel,glow(hue(other,.9,.55),1));
      for (let i=0;i<9;i++) put(scene,geo.box,glow(i%3 ? cool : accent,1.1),[-bw*.4+(.12+rng()*.2)*bw,by+bh*.4-i*bh*.1,BACK+.12],[bw*(.15+rng()*.35),.035,.01]);
    }
    put(scene,geo.box,glow(cool,1.9),[bx,by-bh/2-.24,BACK+.1],[bw+.3,.035,.05]).castShadow=false;
  } else {
    if (!board) windowAt(0,by,tall ? 1.55 : 1.9,bh);
    if (!tall) {
      if (board) windowAt(-3.35,2,1.15,1.5);
      const sx=two || !board ? 3.35 : 3.6;
      put(scene,geo.box,timber,[sx,1.35,BACK+.3],[1.5,2.7,.12]);
      for (const s of [-1,1]) put(scene,geo.box,timber,[sx+s*.75,1.35,BACK+.45],[.08,2.75,.42]);
      for (let r=0;r<5;r++) {
        put(scene,geo.box,timber,[sx,.12+r*.6,BACK+.45],[1.5,.07,.42]);
        for (let x=-.64;x<.6 && r<4;) {
          const w=.06+rng()*.07, h=.3+rng()*.18;
          put(scene,geo.box,mat(hue([accent,other,bg,'#d8c9b0','#b5524d'][Math.floor(rng()*5)],.75,.95)),[sx+x+w/2,.16+r*.6+h/2,BACK+.47],[w*.92,h,.28],[0,0,(rng()-.5)*.09]);
          x+=w+(rng()<.12 ? .16 : .006);
        }
      }
    } else {
      for (const [x,y,w,h,c] of [[-1.42,1.75,.42,.55,accent],[1.42,1.82,.46,.42,other]]) {
        frame(x,y,w,h,timber,mat(hue(c,.7,.9),{map:dirt}));
        put(scene,geo.ball,mat('#fff0d5'),[x+w*.1,y+h*.12,BACK+.11],[w*.17,w*.17,.02]);
        put(scene,geo.cone,mat(hue(c,.8,.45)),[x-w*.08,y-h*.2,BACK+.12],[w*.34,h*.45,.02]);
      }
    }
  }
  // A warm lamp on one side, a plant on the other.
  const lx=tall ? -1.5 : two ? -2.75 : -2.6, lz=tall ? -1.5 : -1.15;
  put(scene,geo.tube,brass,[lx,.95,lz],[.03,1.9,.03]);put(scene,geo.tube,brass,[lx,.03,lz],[.22,.05,.22]);
  const shade=put(scene,keep(new T.CylinderGeometry(.17,.32,.4,24,1,true)),keep(new T.MeshBasicMaterial({color:lampColor.clone().multiplyScalar(1.5),side:T.DoubleSide})),[lx,2,lz],[1]);
  shade.castShadow=false;
  const halo=sprite(lampColor,2.3,lx,1.95,lz+.35,.42);
  const px=tall ? 1.5 : two ? 2.5 : 2.75, leaf=mat(hue(other,.9,.85),{map:dirt}), leaves=[];
  put(scene,keep(new T.CylinderGeometry(.24,.17,.4,18)),mat(hue(accent,.7,.75),{map:dirt}),[px,.2,-1.35],[1]);
  for (let i=0;i<11;i++) {
    const g=new T.Group(), q=TAU*i/11+rng()*.4, len=.5+rng()*.45;
    g.position.set(px,.38,-1.35);g.rotation.set(0,q,0);scene.add(g);
    const stem=new T.Group();stem.rotation.z=.25+rng()*.55;g.add(stem);
    put(stem,geo.ball,leaf,[0,len*.62,0],[.085,len*.55,.025]);leaves.push({stem,z:stem.rotation.z,s:rng()*TAU});
  }

  // The cast. d points at the partner or the board.
  const gap=tall ? .63 : 1.42;
  const spots=two ? [-gap,gap] : [tall ? (board ? -.3 : 0) : board ? -1.3 : 0];
  const speaking=people.findIndex(p=>p.name===cfg.speaker);
  const shot=cfg.framing && cfg.framing!=='auto' ? cfg.framing : speaking>=0 && two && !board ? 'close' : 'two';
  const actors=people.map((p,i)=>{
    const who=createCharacter(st,{look:p.look,colors:p.colors || {},seed:i*2.7+1}), d=two ? (i ? -1 : 1) : 1;
    // In a close shot the listener steps aside, so the frame does not cut through a face.
    const away=shot==='close' && i!==Math.max(0,speaking) ? -d*(tall ? .5 : .3) : 0;
    who.root.position.set(spots[i]+away,0,0);
    const acting=(cfg.acting || []).filter(a=>a.who===p.name), talks=i===speaking;
    if (two && speaking>=0 && !talks && !acting.some(a=>a.do) && span>1.6) acting.push({at:span*.62,do:'nod'});
    acting.sort((a,b)=>a.at-b.at);
    return {who,d,acting,talks,rest:talks ? 'explain' : 'idle'};
  });
  const room=!tall ? '' : two && shot!=='close' ? (board ? 'pair-board' : 'pair') : board ? 'high' : shot==='close' ? 'tight' : '';
  const eyes={camera:()=>[0,0],up:()=>[.25,.85],down:()=>[.1,-.7],other:d=>[d*.95,0],away:d=>[-d*.85,.1],
    board:d=>tall ? [d*.25,.9] : [two ? d*.75 : .9,.35]};

  // Foreground leaves close to the lens, thrown out of focus.
  const near=new T.Group(), nearLeaf=mat(hue(lab ? bg : other,.7,.3));
  scene.add(near);
  for (let i=0;i<6;i++) put(near,geo.ball,nearLeaf,[1.04-.04*i,-1.04+.03*i,.05*i],[.05,.24-.02*i,.03],[0,0,.25+.28*i]).castShadow=false;

  const fill=new T.HemisphereLight(hue(bg,.7,2.6).lerp(new T.Color('#fff'),.45),hue(bg,.8,1.3),lab ? 2.3 : 1.55);
  const key=new T.DirectionalLight('#ffe6c6',3.3), rim=new T.DirectionalLight(lab ? cool : new T.Color('#a9b6ff'),1.5);
  key.position.set(-2.4,4.4,7);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.radius=5;
  Object.assign(key.shadow.camera,{left:-5,right:5,top:5.5,bottom:-2,far:18});key.shadow.normalBias=.03;
  rim.position.set(3,4,-2);
  const lamp=new T.PointLight(lampColor,9,7,1.5), second=new T.PointLight(lab ? cool : lampColor,lab ? 7 : 4,7,1.5);
  lamp.position.set(lx+.1,2,lz+.5);second.position.set(tall ? 1.2 : 3,2.6,-1.2);
  scene.add(fill,key,rim,lamp,second);
  const motes=Array.from({length:26},()=>({o:sprite(lampColor,.02+rng()*.025,0,0,0,.6),x:rng(),y:rng(),z:rng(),s:rng()*TAU}));

  const times=board ? landings(items.length,span,cfg.cues) : [];
  const jolts=(cfg.acting || []).filter(a=>(a.mood==='shocked' || a.do==='startle') && (shot!=='close' || a.who===cfg.speaker)).map(a=>a.at);
  // Frame height in metres, centre height, sideways offset.
  const views={
    two:tall ? [board ? 4.9 : 4.75,board ? 1.98 : 1.9,0] : [two || board ? 3.35 : 2.75,two || board ? 1.52 : 1.27,0],
    wide:tall ? [5.5,2.12,0] : [4.3,1.8,0],
    close:tall ? [2.95,1.32,.1] : [2.4,1.27,.42]
  };
  const drift=rng()<.5 ? 1 : -1;
  return (t,clock,p,voice)=>{
    const [size,cy,shift]=views[shot], lead=actors[Math.max(0,speaking)];
    let jolt=0;
    for (const x of jolts) jolt=Math.max(jolt,hit(t-x+.1,.24,.12,.4));
    const h=size*(1-.035*p)*(1-.05*jolt), d=h/(2*Math.tan(fov*Math.PI/360));
    const cx=shot==='close' ? lead.who.root.position.x+lead.d*shift : 0, y=cy+(shot==='close' ? .05*jolt : 0);
    camera.position.set(cx+drift*(.13*p-.06)*d*.5,y+.12*d*.5,d);
    camera.lookAt(cx,y,0);
    camera.updateMatrixWorld();

    for (const a of actors) {
      const base=a.talks ? (two && !board ? 'other' : 'camera') : two ? 'other' : 'camera';
      const gaze=q=>{
        let from=eyes[base](a.d), to=from, dt=99;
        for (const x of a.acting) if (x.look && q>=x.at-.1) {from=to;to=eyes[x.look](a.d);dt=x.at<=.05 ? 99 : q-x.at+.1;}
        const k=hit(dt,.09,.08,.2), flick=a.talks ? .16*Math.sin(Math.floor((clock+a.d)*.9)*2.4) : 0;
        return [lerp(from[0],to[0],k)+flick,lerp(from[1],to[1],k)];
      };
      a.who.update({t,clock,acting:a.acting,voice:a.talks ? voice : [0,0],d:a.d,yaw:two ? a.d*.3 : board && !tall ? .2 : .05,
        gaze,move:a.rest,room});
    }
    if (painter) painter.paint(times,t,{back:lab ? '#16233f' : '#2d4a4a',accent});
    const flicker=1+.03*Math.sin(clock*9)+.02*Math.sin(clock*14.7);
    lamp.intensity=9*flicker;halo.material.opacity=.42*flicker;
    for (const {o,s,r} of blinkers) o.visible=Math.sin(clock*r+s)>-.45;
    for (const {stem,z,s} of leaves) stem.rotation.z=z+.025*Math.sin(clock*1.1+s);
    for (const {o,x,y:my,z,s} of motes) o.position.set((x-.5)*(tall ? 3.2 : 6)+.1*Math.sin(clock*.5+s),((my+clock*.012)%1)*3.6,-1.4+z*2.2);
    const ny=1.6, half=ny*Math.tan(fov*Math.PI/360);
    near.position.copy(camera.position);near.quaternion.copy(camera.quaternion);
    near.translateZ(-ny);near.scale.set(half*camera.aspect,half,half);
    const heads=actors.map(a=>{
      const v=new T.Vector3(0,.42,.4);a.who.head.localToWorld(v).project(camera);
      return {name:a.who.look,x:(v.x+1)/2,y:(1-v.y)/2};
    });
    return {image:st.render(hue(bg,.8,.8),d,[.5,.52],shot==='close' ? 5 : 1.6),
      font:painter ? painter.world/h : null, heads};
  };
}
