import {TAU, clamp, createRng, smoothstep, spring, lerp} from './vendor/motion.js';
import {diorama} from './diorama.js';
import {castScene} from './cast.js';
import {loadPictures, techNight} from './tech-night.js';

const canvas = document.querySelector('canvas');
const ctx = canvas.getContext('2d', {alpha:false});
let webgl;

async function model(city, width, height, colors, count) {
  const T = await import('/three.js');
  webgl ??= new T.WebGLRenderer({alpha:true, antialias:true, preserveDrawingBuffer:true});
  webgl.setSize(width, height, false);
  const scene = new T.Scene(), group = new T.Group();
  const half = city ? 4.15 : 2.86;
  const extent = half*width/height;
  const camera = new T.OrthographicCamera(-extent,extent,half,-half,.1,80);
  const sun = new T.DirectionalLight(0xfff1dd, 2.6);
  sun.position.set(-4,9,6);
  scene.add(group, sun, new T.HemisphereLight(0xffffff,0x757896,1.8));
  const [,ink,accent,other] = colors;
  const rng = createRng(31), points = [], dots = [];
  const ball = new T.SphereGeometry(1,24,16), cube = new T.BoxGeometry();
  const paint = color => new T.MeshStandardMaterial({color,roughness:.46,metalness:.12});
  const materials = [paint(ink),paint(accent),paint(other)];
  function mesh(geo,mat,x,y,z,sx,sy=sx,sz=sx) {
    const obj = new T.Mesh(geo,mat);
    obj.position.set(x,y,z);
    obj.scale.set(sx,sy,sz);
    group.add(obj);
    return obj;
  }
  function edge(a,b,color,opacity) {
    group.add(new T.Line(new T.BufferGeometry().setFromPoints([a,b]),
      new T.LineBasicMaterial({color,transparent:true,opacity})));
  }
  if (city) {
    camera.position.set(6,7,10);
    mesh(cube,materials[2],0,-.2,0,8.2,.22,5.5);
    const blocks = paint(0xe9e4dc);
    for (let x=-4; x<=4; x++) for (let z=-2; z<=2; z++) {
      if (z===0 || x===1) continue;
      const h = .2 + rng() * 1.65;
      mesh(cube,blocks,x*.85,h/2-.09,z*.99,.68,h,.74);
      mesh(cube,materials[0],x*.85,h-.07,z*.99,.54,.035,.6);
    }
    points.push(new T.Vector3(-3.7,.05,0),new T.Vector3(.85,.05,0),new T.Vector3(.85,.05,-2.6));
    const path = new T.CurvePath();
    for (let i=1; i<points.length; i++) path.add(new T.LineCurve3(points[i-1],points[i]));
    group.add(new T.Mesh(new T.TubeGeometry(path,64,.065,10,false),materials[1]));
    dots.push(mesh(ball,materials[1],0,0,0,.25));
    mesh(cube,materials[1],.85,.53,-2.6,.055,1,.055);
    mesh(ball,materials[1],.85,1.2,-2.6,.32);
    camera.lookAt(0,.45,0);
    return (t,p,beat) => {
      group.rotation.y = -.53 + p*.65;
      dots[0].position.copy(path.getPoint(smoothstep(0,.94,p)));
      dots[0].scale.setScalar(.24+.07*beat);
      webgl.render(scene,camera);
      return webgl.domElement;
    };
  }
  camera.position.set(0,1.9,14);
  camera.lookAt(0,0,0);
  let last = [];
  const layers = Math.max(3,count);
  for (let i=0; i<layers; i++) {
    const row = [], n = i===0 ? 4 : i===layers-1 ? 3 : 6;
    for (let j=0; j<n; j++) {
      const a = TAU*j/n + .4*i;
      const pos = new T.Vector3(lerp(-4.4,4.4,i/(layers-1)),1.85*Math.sin(a),1.85*Math.cos(a));
      const node = mesh(ball,materials[1+i%2],...pos.toArray(),.23);
      dots.push({node,i});
      for (const prev of last) edge(prev,pos,ink,.31);
      row.push(pos);
    }
    last = row;
  }
  const signal = mesh(ball,materials[0],0,0,0,.15);
  return (t,p,beat) => {
    group.rotation.x = .4*t;
    group.rotation.y = .32*Math.sin(p*4-.8);
    const wave = (p*2)%1;
    signal.position.set(lerp(-4.4,4.4,wave),Math.sin(wave*TAU),Math.cos(wave*TAU));
    for (const {node,i} of dots) {
      const strength = Math.exp(-45*(i/(layers-1)-wave)**2);
      node.scale.setScalar(.20+.18*strength+.05*beat);
    }
    webgl.render(scene,camera);
    return webgl.domElement;
  };
}

// Text is wrapped at word boundaries. Measure the final layout, including animated positions,
// before every frame is handed to FFmpeg. Fail with the timestamp instead of shipping clipped copy.
export async function prepare(job) {
  const {width,height,frames,fps,scene,features,lines,start,poster} = job;
  const {style,title,detail='',palette,items=[],values=[],kicker='',react='beat'} = scene;
  const [bg,ink,accent,other] = palette;
  canvas.width=width; canvas.height=height;
  const unit=Math.min(width,height)/1080, W=width/unit, H=height/unit, C=W/2;
  const tall=H>W, chart=style==='metric-poster', city=style==='city-route';
  const three=city || style==='neural-3d', paper=style==='paper-story', collage=style==='vintage-collage';
  const viewW=Math.min(.94*W,.37*H*(city ? 1.56 : 2.04)), viewH=viewW/(city ? 1.56 : 2.04);
  const draw3d=three ? await model(city,Math.round(viewW*unit),Math.round(viewH*unit),palette,items.length) : null;
  const growing=style==='story-diorama';
  const set=growing ? await diorama({width,height,palette,count:items.length || 4,
    span:poster ? 4 : job.span || frames/fps,cues:scene.cues}) : null;
  const acted=style==='story-cast' ? await castScene({width,height,palette,scene,items,
    span:poster ? 4 : job.span || frames/fps}) : null;
  const rng=createRng(title), stars=Array.from({length:180},()=>[rng(),rng(),rng()*3+1]);
  const night=style==='tech-night', pictures=night ? await loadPictures(job.images) : null;
  let boxes, time;
  const rect=(x,y,w,h,color,r=0)=>{
    ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill();
  };
  const circle=(x,y,r,color)=>{
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.fill();
  };
  function label(copy,x,y,maxW,maxH,size,color,align='center',family='MV, Arial, sans-serif') {
    if (!copy) return;
    const words=String(copy).trim().split(/\s+/);
    let rows, w, h;
    for (;size>=22;size-=2) {
      ctx.font='800 '+size+'px '+family;
      rows=[''];
      for (const word of words) {
        const i=rows.length-1, next=rows[i] ? rows[i]+' '+word : word;
        if (rows[i] && ctx.measureText(next).width>maxW) rows.push(word);
        else rows[i]=next;
      }
      w=Math.max(...rows.map(l=>ctx.measureText(l).width));
      h=size*1.32*rows.length;
      if (w<=maxW && h<=maxH) break;
    }
    const left=align==='left' ? x : x-w/2;
    const b={x:left,y:y-h/2,w,h};
    const fail = why => {throw Error(style+' '+time.toFixed(2)+'s: '+why+' ("'+String(copy).slice(0,40)+'") — shorten text or split the scene');};
    if (size<22 || left<W*.035 || left+w>W*.965 || b.y<.035*H || b.y+h>H*.965) fail('text outside safe area');
    for (const q of boxes) {
      if (Math.min(b.x+b.w,q.x+q.w)>Math.max(b.x,q.x) &&
          Math.min(b.y+b.h,q.y+q.h)>Math.max(b.y,q.y)) fail('overlapping text');
    }
    boxes.push(b);
    ctx.textAlign=align;ctx.textBaseline='middle';ctx.fillStyle=color;
    rows.forEach((line,i)=>ctx.fillText(line,x,y+(i-(rows.length-1)/2)*size*1.32));
  }
  function badge(p,fg,highlight) {
    rect(.075*W,.085*H,54,12,highlight,6);
    label(kicker,.075*W+74,.09*H,.7*W,.065*H,28,fg,'left');
    rect(.075*W,.897*H,.85*W,5,fg);
    rect(.075*W,.897*H,.85*W*p,8,highlight);
  }
  const drawNight=night ? techNight({ctx,W,H,tall,label,scene,pictures}) : null;
  return index => {
    const t=poster ? 1.4 : index/fps+(job.offset || 0);
    const p=poster ? .54 : clamp(t/(job.span || frames/fps));
    time=index/fps+start; boxes=[];
    const [beat,bass,clock]=features[index], pulse=react==='none'?0:react==='bass'?bass:beat;
    const enter=spring(t+.04), rise=25*(1-enter);
    const cue=lines.find(l=>l.start<=time && time<l.end);
    const word=cue?.words?.find(w=>w[1]<=time && time<w[2]);
    const copy=word?.[0] || cue?.text || title;
    ctx.setTransform(unit,0,0,unit,0,0);
    const slam=style==='kinetic-stomp';
    const flip=slam && react!=='none' && Math.floor(clock)%2===1;
    const ground=flip?ink:bg, fg=flip?bg:ink;
    rect(0,0,W,H,ground);
    if (night) {
      drawNight(poster ? 60 : t);
      return canvas.toDataURL('image/jpeg',.97).split(',')[1];
    }
    if (acted) {
      const view=acted(poster ? 2.6 : t,poster ? 2.6 : time,p,job.voice?.[index] || [0,0]);
      ctx.drawImage(view.image,0,0,W,H);
      if (view.font && view.font*H<24) throw Error(style+': board text too small, use fewer or shorter items');
      const headline=scene.lyrics ? copy : title;
      if (headline || kicker) {
        const shade=ctx.createLinearGradient(0,0,0,.27*H);
        shade.addColorStop(0,bg+'e6');shade.addColorStop(1,bg+'00');
        ctx.fillStyle=shade;ctx.fillRect(0,0,W,.27*H);
      }
      if (kicker) {rect(.075*W,.085*H,54,12,accent,6);label(kicker,.075*W+74,.09*H,.7*W,.065*H,28,ink,'left');}
      label(headline,C,(tall ? .155 : .16)*H,.84*W,(tall ? .1 : .12)*H,tall ? 74 : 62,ink);
      label(detail,C,.845*H,W*.83,H*.075,37,ink);
      return canvas.toDataURL('image/jpeg',.97).split(',')[1];
    }
    if (growing) {
      const view=set(poster ? 2.35 : t,p,pulse);
      ctx.drawImage(view.image,0,0,W,H);
      for (const [y0,y1] of [[0,.36*H],[H,.72*H]]) {
        const shade=ctx.createLinearGradient(0,y0,0,y1);
        shade.addColorStop(0,bg+'e6');shade.addColorStop(1,bg+'00');
        ctx.fillStyle=shade;ctx.fillRect(0,Math.min(y0,y1),W,Math.abs(y1-y0));
      }
      label(copy,C,.198*H,.84*W,.145*H,tall ? 84 : 74,ink);
      items.forEach((item,i)=>{
        const {edge:[ex,ey],on,pitch}=view.tiers[i];
        if (on<=0) return;
        const x=ex*W, y=ey*H, gap=tall ? 34 : 62;
        ctx.globalAlpha=on;
        rect(x+6,y-2,gap*on,4,accent,2);circle(x+6,y,7,accent);
        ctx.shadowColor=bg;ctx.shadowBlur=14*unit;
        label(item,x+gap+18,y,W*.955-x-gap-18,Math.max(46,pitch*H*.92),tall ? 40 : 38,ink,'left');
        ctx.shadowBlur=0;ctx.globalAlpha=1;
      });
      label(detail,C,.845*H,W*.83,H*.075,37,ink);
    } else if (slam) {
      ctx.save();ctx.translate(C,.47*H);ctx.rotate(t*.13);
      ctx.globalAlpha=.23;
      for(let i=0;i<22;i++) {
        ctx.rotate(TAU/22);ctx.beginPath();
        ctx.moveTo(106+52*pulse,0);ctx.lineTo(1850,-60);ctx.lineTo(1850,60);
        ctx.fillStyle=accent;ctx.fill();
      }
      ctx.restore();
      rect(C-72,.233*H,144,19,accent,8);
      label(copy,C,.46*H+rise,.85*W,.37*H,Math.round(188+40*pulse),fg);
      label(detail,C,.76*H,.83*W,.15*H,47,fg);
    } else if (style==='swiss-grid') {
      const x=.078*W;
      rect(x,.18*H,.84*W,6,ink);
      circle(W*.78,.32*H,104+25*pulse,accent);
      circle(W*.78+45*Math.cos(t*2),.32*H+45*Math.sin(t*2),28,other);
      label(copy,x,.49*H+rise,W*.84,H*.37,155,ink,'left');
      rect(x,H*.699,.84*W,3,ink);
      label(detail,x,.78*H,.84*W,.13*H,42,ink,'left');
    } else if (paper || collage) {
      for (const [x,y,r] of stars) circle(x*W,y*H,r,ink+'20');
      const horizon=H*.52;
      circle(.68*W,H*.32+35*Math.cos(t),128+8*pulse,accent);
      if (collage) {
        for(let i=-1;i<=1;i++) {
          ctx.save();ctx.translate(C+i*W*.21,.368*H+Math.sin(t+i)*26);
          ctx.rotate(i*.17-.05+.06*Math.cos(t));
          ctx.shadowBlur=18;ctx.shadowColor='#0004';
          rect(-150,-157,300,335,'#fffaf0');ctx.shadowBlur=0;
          rect(-133,-139,266,255,[other,ink,accent][i+1]);
          circle(-43,-64,36,bg);
          for(let k=0;k<6;k++) rect(-132+k*44,40-30*Math.cos(k+i),44,76+30*Math.cos(k+i),bg);
          ctx.restore();
        }
      } else {
        for(let k=0;k<3;k++) {
          ctx.beginPath();ctx.moveTo(0,horizon);
          for(let x=0;x<=W+8;x+=8) ctx.lineTo(x,horizon-105+k*43+34*Math.sin(x*.007+t*(.35+.3*k)+k));
          ctx.lineTo(W,horizon+45);ctx.lineTo(0,horizon+45);
          ctx.fillStyle=[other,accent,ink][k];ctx.fill();
        }
        const x=W*(.27+.38*p), y=horizon-89+9*Math.sin(t*8);
        ctx.save();ctx.translate(x,y);ctx.rotate(.1*Math.sin(t*5));
        circle(0,-63,36,ink);circle(12,-64,7,bg);
        rect(-23,-28,46,68,ink,18);
        for(const s of [-1,1]) {
          ctx.save();ctx.translate(0,32);ctx.rotate(s*.55*Math.sin(t*8));
          rect(-9,0,18,58,ink,9);ctx.restore();
        }
        ctx.restore();
      }
      label(copy,C,.665*H,.84*W,.15*H,93,ink,'center',collage?'Georgia, serif':undefined);
      label(detail,C,.803*H,.84*W,.115*H,38,ink);
    } else {
      label(copy,C,.209*H+rise,.84*W,.144*H,78,ink);
      if (three) {
        ctx.drawImage(draw3d(t,p,pulse),C-viewW/2,H*.488-viewH/2,viewW,viewH);
        if (items.length) label(items.join(city?'   /   ':'  →  '),C,H*.718,.86*W,.086*H,36,ink);
      } else {
        const n=items.length, vertical=tall && !chart;
        const cell=W*.84/n, row=H*.42/n;
        for (let i=0;i<n;i++) {
          const x=vertical ? C : W*.08+cell*(i+.5);
          const y=vertical ? H*.31+row*(i+.5) : H*.51;
          const width=vertical ? W*.8 : cell*.89;
          const active=Math.min(n-1,Math.floor(p*n))===i;
          if (chart) {
            const val=values[i], h=.285*H*val/(Math.max(...values)||1)*smoothstep(0,.28,p);
            if (h>0) rect(x-width*.32,.637*H-h,width*.64,h,active?accent:other,7);
            label(String(val),x,.637*H-h-32,width,.072*H,43,ink);
            label(items[i],x,.702*H,width,H*.09,35,ink);
          } else {
            const hh=vertical?row*.80:.212*H;
            rect(x-width/2,y-hh/2,width,hh,active?accent:other,24);
            label(items[i],x,y,width*.9,hh*.87,47,bg);
            if(i<n-1) circle(vertical?x:x+cell/2,vertical?y+row/2:y,6+3*pulse,ink);
          }
        }
      }
      label(detail,C,.821*H,W*.83,H*.098,37,ink);
    }
    badge(p,fg,accent);
    return canvas.toDataURL('image/jpeg',.97).split(',')[1];
  };
}
