// story-diorama: one full-frame 3D set that grows. Every item lands as a tier of the same tower.
// Depth layers, a lit subject with dark edges, ink lines and landings timed to cues. All motion is a
// pure function of the scene clock, so any frame can be rendered alone.
import {TAU, clamp, lerp, createRng, smootherstep} from './vendor/motion.js';
import {NOINK, openStage, planks, masonry, mottled} from './stage.js';

const FALL=.2, SETTLE=.42, KICK=.24;
/** Contact times in seconds. Explicit cues win, otherwise the landings are spread over the shot. */
export function landings(count, span, cues) {
  if (cues?.length) return cues;
  const first=Math.min(.45,.16*span), last=span*.74;
  return Array.from({length:count},(_,i)=>count===1 ? first : lerp(first,last,i/(count-1)));
}

/** Height above the resting place (1 = start of the fall) and vertical squash at dt seconds after contact. */
export function landing(dt) {
  if (dt<-FALL) return {shown:false,lift:1,squash:1};
  if (dt<0) return {shown:true,lift:1-((dt+FALL)/FALL)**2,squash:1.05};
  const k=dt/SETTLE;
  return {shown:true,lift:0,squash:k>=1 ? 1 : 1-.17*Math.cos(k*TAU*1.25)*(1-k)**2};
}

export async function diorama({width,height,palette,count,span,cues}) {
  const st=await openStage(width,height), {T,scene,camera,keep,mat,geo,put,sprite,hue,soft}=st;
  const [bg,,accent,other]=palette;
  const sky=hue(bg), haze=hue(bg,1.15,2.15).lerp(new T.Color(accent),.12), dark=hue(bg,.9,.3);
  const rng=createRng(77);
  scene.fog=new T.Fog(haze,20,78);
  const wood=planks(rng), brick=masonry(rng), soil=mottled(rng);
  const lamp=new T.Color(accent).lerp(new T.Color('#ffd58c'),.45);
  const glass=keep(new T.MeshBasicMaterial({color:lamp.clone().multiplyScalar(2.6)}));
  const timber=mat(hue(accent,.62,.62),{map:wood}), stone=mat(new T.Color('#c3b2a6'),{map:brick});
  const painted=mat(hue(other,1,.85),{map:wood}), trim=mat(hue(accent,.8,.95),{roughness:.5,metalness:.2});
  const iron=mat('#322a40',{roughness:.6}), turf=mat(hue(other,.7,.62),{map:soil});
  const rockMat=mat('#8f7f8c',{map:soil,flatShading:true});

  // Backdrop: gradient sky, stars, moon, hazed ridges and a sheet of water.
  const dome=new T.Mesh(keep(new T.SphereGeometry(120,32,20)),keep(new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms:{a:{value:haze},b:{value:sky}},
    vertexShader:'varying float h;void main(){h=normalize(position).y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying float h;uniform vec3 a,b;void main(){gl_FragColor=vec4(mix(a,b*.8,smoothstep(-.02,.42,h)),1.);}'
  })));
  dome.layers.set(NOINK);scene.add(dome);
  const stars=Array.from({length:110},()=>sprite('#dfe6ff',.35+rng()*.8,(rng()-.5)*110,9+rng()*45,-72,.3+rng()*.6));
  const wide=width>height, moonY=wide ? 14.5 : 14, halo=sprite('#ffd9a8',15,0,moonY,-66,.6);
  const moon=new T.Mesh(geo.ball,keep(new T.MeshBasicMaterial({color:new T.Color('#ffe9c4').multiplyScalar(2.2),fog:false})));
  moon.position.set(0,moonY,-64);moon.scale.setScalar(1.75);moon.layers.set(NOINK);scene.add(moon);
  for (let k=0;k<3;k++) {
    const z=-50+k*12, shape=new T.Shape();
    shape.moveTo(-70,-9);
    for (let x=-70;x<=70;x+=1.4) shape.lineTo(x,5.6-k*1.9+2.3*Math.sin(x*.12+k*2.2)+1.1*Math.sin(x*.33+k)+.5*rng());
    shape.lineTo(70,-9);
    const ridge=new T.Mesh(keep(new T.ShapeGeometry(shape)),
      keep(new T.MeshBasicMaterial({color:haze.clone().lerp(dark,.3+.22*k),fog:false})));
    ridge.position.set(0,-2.2,z);ridge.layers.set(NOINK);scene.add(ridge);
  }
  const sea=new T.Mesh(keep(new T.PlaneGeometry(180,120)),mat(hue(bg,1,.95),{map:soil,roughness:.35,metalness:.25}));
  sea.material.map.repeat.set(1,1);
  sea.rotation.x=-Math.PI/2;sea.position.set(0,-1.25,-28);sea.receiveShadow=true;sea.layers.set(NOINK);scene.add(sea);
  const glints=Array.from({length:46},()=>{
    const o=put(scene,geo.quad,keep(new T.MeshBasicMaterial({color:haze,transparent:true,opacity:.5})),
      [(rng()-.5)*44,-1.2,-32+rng()*26],[.5+rng()*2.2,.05,1],[-Math.PI/2,0,0]);
    o.layers.set(NOINK);o.castShadow=false;
    return {o,s:rng()*TAU};
  });

  // Middle ground: a rough island with props that show scale.
  put(scene,geo.tube,turf,[0,-.33,0],[4.5,.62,3.6]);
  put(scene,geo.tube,rockMat,[0,-.95,0],[4.2,.9,3.4]);
  for (let i=0;i<24;i++) {
    const a=TAU*i/24+rng()*.2, r=.45+rng()*.6;
    put(scene,geo.rock,rockMat,[4.4*Math.cos(a),-.85+rng()*.25,3.5*Math.sin(a)],[r*1.2,r,r],[rng()*3,rng()*3,rng()]);
  }
  const tufts=[];
  for (let i=0;i<90;i++) {
    const a=rng()*TAU, r=.45+.5*rng();
    const o=put(scene,geo.cone,turf,[4.2*r*Math.cos(a),.12,3.3*r*Math.sin(a)],[.035,.2+rng()*.24,.035]);
    tufts.push({o,s:rng()*TAU});
  }
  for (const [x,z,s,r] of [[1.75,2.05,.55,.3],[2.3,1.95,.42,-.3],[1.3,2.45,.32,.8]]) {
    const y=s/2-.02;
    put(scene,geo.box,timber,[x,y,z],[s],[0,r,0]);
    put(scene,geo.box,iron,[x,y,z],[s*1.03,s*.12,s*1.03],[0,r,0]);
  }
  for (let i=0;i<5;i++) {
    const a=2.5+i*.2, x=4*Math.cos(a), z=3*Math.sin(a);
    put(scene,geo.box,timber,[x,.36,z],[.11,.85,.11],[.05*(i%2),0,.09*(i%3-1)]);
  }
  const lx=wide ? -2.95 : -2.05, lz=wide ? .35 : -.1;
  put(scene,geo.tube,iron,[lx,.95,lz],[.05,1.9,.05]);
  put(scene,geo.box,glass,[lx,2,lz],[.17,.24,.17]);
  put(scene,geo.cone,iron,[lx,2.21,lz],[.2,.16,.2]);
  const lampGlow=sprite(lamp,1.9,lx,2,lz+.15,.55);

  // The growing subject.
  const total=4.9, step=total/count, tower=new T.Group();
  scene.add(tower);
  const radius=y=>lerp(1.32,.82,clamp(y/total));
  const tiers=Array.from({length:count},(_,i)=>{
    const g=new T.Group(), y=i*step, a=radius(y), b=radius(y+step);
    g.position.y=y;g.rotation.y=(rng()-.5)*.09;tower.add(g);
    const wall=keep(new T.CylinderGeometry(b,a,step*.96,i%3===0 ? 24 : 10));
    const uv=wall.attributes.uv;
    for (let k=0;k<uv.count;k++) uv.setXY(k,uv.getX(k)*(i%3===0 ? 3 : 2),uv.getY(k)*Math.min(1,step/1.6));
    put(g,wall,[stone,timber,painted][i%3],[0,step*.48,0],[1]);
    put(g,geo.tube,trim,[0,step*.965,0],[b*1.09,Math.min(.13,step*.12),b*1.09]);
    const size=Math.min(.42,step*.44);
    for (const q of i===0 ? [.75] : [-.55,.5]) {
      const r=(a+b)/2*(i%3===0 ? 1 : .97), pos=[r*Math.sin(q),step*.5,r*Math.cos(q)];
      put(g,geo.box,iron,pos,[size*.8,size*1.32,.12],[0,q,0]);
      const pane=put(g,geo.box,glass,pos,[size*.56,size*1.05,.17],[0,q,0]);
      pane.castShadow=false;
    }
    if (i===0) {
      const h=Math.min(1.05,step*.82);
      put(g,geo.box,iron,[-.2,h/2,a*.985],[.66,h,.16],[0,-.15,0]);
      put(g,geo.box,painted,[-.2,h/2-.02,a*.995],[.5,h*.9,.2],[0,-.15,0]);
      put(g,geo.ball,trim,[-.05,h*.45,a+.13],[.035]);
    }
    if (i===count-1) {
      const top=step*.965;
      put(g,geo.tube,timber,[0,top+.07,0],[b*1.42,.12,b*1.42]);
      for (let k=0;k<14;k++) {
        const q=TAU*k/14;
        put(g,geo.tube,trim,[b*1.35*Math.sin(q),top+.3,b*1.35*Math.cos(q)],[.022,.36,.022]);
      }
      put(g,keep(new T.TorusGeometry(b*1.35,.03,8,40)),trim,[0,top+.48,0],[1],[Math.PI/2,0,0]);
      put(g,geo.tube,glass,[0,top+.5,0],[b*.56,.72,b*.56]).castShadow=false;
      for (let k=0;k<6;k++) {
        const q=TAU*k/6+.3;
        put(g,geo.tube,iron,[b*.6*Math.sin(q),top+.5,b*.6*Math.cos(q)],[.035,.74,.035]);
      }
      put(g,geo.cone,painted,[0,top+1.12,0],[b*.9,.56,b*.9]);
      put(g,geo.ball,trim,[0,top+1.45,0],[.09]);
    }
    return g;
  });
  const beaconY=total+.42, beacon=sprite(lamp,5,0,beaconY,.4,0);
  const beam=new T.Group();
  beam.position.y=beaconY;scene.add(beam);
  const shaft=keep(new T.CylinderGeometry(.16,1.5,13,24,1,true));
  shaft.translate(0,-6.5,0);
  const shaftMat=keep(new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,
    uniforms:{c:{value:lamp},k:{value:0}},vertexShader:'varying float v;void main(){v=uv.y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying float v;uniform vec3 c;uniform float k;void main(){gl_FragColor=vec4(c*k*v*v,1.);}'}));
  for (const s of [-1,1]) {
    const o=new T.Mesh(shaft,shaftMat);
    o.rotation.z=s*Math.PI/2;o.layers.set(NOINK);beam.add(o);
  }

  // The builder: breathes, blinks, looks up before each tier arrives and hops when it lands.
  const hero=new T.Group(), body=new T.Group(), head=new T.Group();
  hero.position.set(wide ? -2.12 : -1.42,0,wide ? 1.75 : 2.1);hero.rotation.y=.25;hero.scale.setScalar(1.18);scene.add(hero);hero.add(body);body.add(head);
  const skin=mat('#f3c69c'), coat=mat(hue(other,1.1,1.05)), boot=mat('#3a2b3f'), white=mat('#fffaf0');
  put(body,keep(new T.CapsuleGeometry(.23,.3,8,20)),coat,[0,.58,0],[1]);
  put(body,geo.tube,trim,[0,.5,0],[.245,.07,.245]);
  for (const s of [-1,1]) put(hero,geo.box,boot,[s*.12,.1,.04],[.14,.2,.25]);
  const arms=[-1,1].map(s=>{
    const arm=new T.Group();arm.position.set(s*.22,.76,.02);body.add(arm);
    put(arm,keep(new T.CapsuleGeometry(.062,.24,6,12)),coat,[0,-.17,0],[1]);
    put(arm,geo.ball,skin,[0,-.37,0],[.082]);
    return arm;
  });
  head.position.y=1.13;
  put(head,geo.ball,skin,[0,.06,0],[.31,.3,.29]);
  put(head,keep(new T.SphereGeometry(.325,28,14,0,TAU,0,1.35)),trim,[0,.16,-.01],[1]);
  put(head,geo.tube,trim,[0,.21,.04],[.39,.035,.4]);
  const eyes=[-1,1].map(s=>{
    const e=new T.Group();e.position.set(s*.105,.06,.262);head.add(e);
    put(e,geo.ball,white,[0,0,0],[.068,.078,.035]);
    const pupil=put(e,geo.ball,boot,[0,0,.028],[.033,.04,.018]);
    return {e,pupil};
  });
  const mouth=put(head,geo.ball,boot,[0,-.13,.245],[.07,.014,.03]);

  // Blurred framing layer near the lens, placed relative to the camera each frame.
  const near=new T.Group(), leaf=mat(dark.clone().lerp(hue(other,1,.6),.35));
  scene.add(near);
  for (const s of [-1,1]) for (let i=0;i<9;i++) {
    const h=.28+.3*rng();
    put(near,geo.cone,leaf,[s*(.62+.055*i),-1+h*.2,rng()*.3],[.035,h,.02],[0,0,-s*(.12+.07*i*rng())]).castShadow=false;
  }

  const fill=new T.HemisphereLight(haze.clone().lerp(new T.Color('#ffffff'),.25),hue(bg,1,1.2),1.75);
  const key=new T.DirectionalLight('#ffd9ae',3.5), rim=new T.DirectionalLight(haze.clone().lerp(new T.Color('#fff'),.4),2.1);
  key.position.set(-5,7,11);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.radius=4;
  Object.assign(key.shadow.camera,{left:-7,right:7,top:9,bottom:-4,far:32});key.shadow.normalBias=.035;
  rim.position.set(8,8,-8);
  const lantern=new T.PointLight(lamp,7,6,1.6), topLight=new T.PointLight(lamp,0,11,1.4);
  lantern.position.set(lx+.2,2,lz+.7);topLight.position.set(0,beaconY+.2,1.7);
  scene.add(fill,key,rim,lantern,topLight);

  const motes=Array.from({length:46},()=>({o:sprite(lamp,.05+rng()*.07,0,0,0,.75),x:rng(),y:rng(),z:rng(),s:rng()*TAU}));
  const puffs=tiers.flatMap((_,i)=>Array.from({length:9},(_,k)=>{
    const m=keep(new T.SpriteMaterial({map:soft,color:'#d9c6bd',transparent:true,depthWrite:false}));
    const o=new T.Sprite(m);o.layers.set(NOINK);scene.add(o);
    return {o,i,a:TAU*k/9+rng(),r:.6+rng()*.7};
  }));

  const times=landings(count,span,cues), v=new T.Vector3();
  const project=(x,y,z)=>{v.set(x,y,z).project(camera);return [(v.x+1)/2,(1-v.y)/2];};
  return (t,p,pulse)=>{
    let grown=0, kick=0, look=0, hop=0, dir=1;
    times.forEach((at,i)=>{
      const dt=t-at, s=landing(dt), g=tiers[i];
      g.visible=s.shown;
      g.position.y=i*step+s.lift*3.4;
      g.scale.set(1+(1-s.squash)*.5,s.squash,1+(1-s.squash)*.5);
      grown+=smootherstep(-.3,.75,dt)/count;
      if (dt>=0 && dt<KICK) {kick=1-dt/KICK;dir=Math.floor(dt*30)%2 ? 1 : -1;}
      look=Math.max(look,smootherstep(-.6,-.25,dt)*(1-smootherstep(.5,1,dt)));
      if (dt>=.03 && dt<.45) hop=Math.max(hop,Math.sin(Math.PI*(dt-.03)/.42));
    });
    const done=smootherstep(.1,.8,t-times[count-1]);

    // Frame the part that exists, pull back as it grows and never hold completely still.
    const tall=lerp(wide ? 8.6 : 11,wide ? 13.1 : 13.8,grown)*(1-.035*p);
    const d=tall/(2*Math.tan(camera.fov*Math.PI/360));
    const side=(wide ? .06 : .09)*tall*camera.aspect, swing=lerp(-.1,.09,p)*d;
    const ly=.275*tall;
    camera.position.set(side+swing,1.7+.12*tall,d);
    camera.position.y+=kick*dir*.035;
    camera.lookAt(side,ly,0);
    camera.rotateZ(kick*dir*.004);
    camera.updateMatrixWorld();
    // The moon keeps its place in the frame, clear of the title and the subject.
    const far=64+d, mx=side+swing-swing*far/d-.62*far*Math.tan(camera.fov*Math.PI/360)*camera.aspect;
    moon.position.x=halo.position.x=mx;

    const breath=Math.sin(t*2.5);
    body.scale.set(1-.012*breath,1+.022*breath,1);
    hero.position.y=.26*hop;hero.rotation.z=.025*Math.sin(t*1.3);
    head.rotation.set(-.5*look+.03*Math.sin(t*1.7),.22*Math.sin(t*.9)*(1-look)+.45*look,.07*Math.sin(t*1.1));
    const cheer=Math.max(hop*.75,done*(.82+.12*Math.sin(t*9)));
    arms.forEach((arm,k)=>arm.rotation.set(-.2*look,0,(k ? 1 : -1)*(.22+.05*breath+2.35*cheer)));
    const blink=(t+.35)%2.3, lid=blink<.13 ? Math.max(.08,Math.abs(blink-.065)/.065) : 1;
    for (const {e,pupil} of eyes) {
      e.scale.set(1+.16*look,lid*(1+.22*look),1);
      pupil.position.y=.028*look;
    }
    mouth.scale.set(.07+.015*done,lerp(.014,.055,Math.max(look*.8,done*.8)),.03);

    const flicker=1+.05*Math.sin(t*11)+.04*Math.sin(t*17.3)+.35*pulse;
    glass.color.copy(lamp).multiplyScalar(2.3*flicker);
    lantern.intensity=7*flicker;lampGlow.material.opacity=.5*flicker;
    topLight.intensity=22*done*flicker;beacon.material.opacity=.6*done*flicker;
    shaftMat.uniforms.k.value=.34*done;beam.rotation.y=.5+t*.55;
    stars.forEach((o,i)=>{o.scale.setScalar(.45+.3*(i%4)/4+.12*Math.sin(t*2+i));});
    for (const {o,s} of glints) {o.material.opacity=.25+.25*Math.sin(t*1.6+s);}
    for (const {o,s} of tufts) o.rotation.z=.16*Math.sin(t*1.8+s);
    for (const {o,x,y,z,s} of motes) o.position.set((x-.5)*9+.3*Math.sin(t*.6+s),.2+((y+t*.03)%1)*6.5,1+z*3.4);
    for (const {o,i,a,r} of puffs) {
      const k=(t-times[i])/.7;
      o.visible=k>=0 && k<1;
      if (!o.visible) continue;
      const q=1-(1-k)**3, R=radius(i*step)+q*r;
      o.position.set(R*Math.cos(a),i*step+.08+.25*q,R*Math.sin(a)+.1);
      o.scale.setScalar(.45+.9*q);o.material.opacity=.62*(1-k)**1.5;
    }
    const ny=2.4, half=ny*Math.tan(camera.fov*Math.PI/360);
    near.position.copy(camera.position);near.quaternion.copy(camera.quaternion);
    near.translateZ(-ny);near.scale.set(half*Math.max(camera.aspect,.62),half,half);

    return {image:st.render(sky,d,[.46,.45]), tiers:times.map((at,i)=>{
      const y=(i+.5)*step, r=radius(y);
      return {edge:project(r*1.1,y,0), on:clamp((t-at)/.22),
        pitch:Math.abs(project(0,y+step/2,0)[1]-project(0,y-step/2,0)[1])};
    })};
  };
}
