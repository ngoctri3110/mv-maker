// Shared look for the full-frame 3D story styles: textures, helpers, ink lines, focus blur, glow and tone curve.
import {TAU, clamp} from './vendor/motion.js';

/** Layer for sky, glows, dust and faces: visible, but never outlined. */
export const NOINK=1;
let T, gl, trash=[];

export function texture(size, draw) {
  const c=document.createElement('canvas');
  c.width=c.height=size;
  draw(c.getContext('2d'),size);
  const map=new T.CanvasTexture(c);
  map.colorSpace=T.SRGBColorSpace;
  map.wrapS=map.wrapT=T.RepeatWrapping;
  map.anisotropy=4;
  trash.push(map);
  return map;
}

// Neutral grey detail, multiplied by the material color. No large surface stays flat.
export const speckle=(g,s,rng,n,a)=>{
  for (let i=0;i<n;i++) {
    g.fillStyle=(rng()>.5 ? 'rgba(255,255,255,' : 'rgba(30,14,40,')+a*rng()+')';
    g.beginPath();g.ellipse(rng()*s,rng()*s,2+rng()*s*.05,1+rng()*s*.015,rng()*3,0,TAU);g.fill();
  }
};
export function planks(rng) {
  return texture(512,(g,s)=>{
    for (let i=0;i<8;i++) {
      const v=175+rng()*60|0, x=i*s/8;
      g.fillStyle=`rgb(${v},${v-6},${v-14})`;g.fillRect(x,0,s/8,s);
      g.strokeStyle='rgba(50,25,40,.28)';g.lineWidth=2;
      for (let k=0;k<4;k++) {
        const a=x+6+rng()*(s/8-12);
        g.beginPath();g.moveTo(a,0);g.bezierCurveTo(a+7,s*.3,a-7,s*.7,a,s);g.stroke();
      }
      g.fillStyle='rgba(35,16,38,.85)';g.fillRect(x,0,5,s);
      for (const y of [.07,.93]) {g.beginPath();g.arc(x+s/16,y*s,5,0,TAU);g.fill();}
    }
    speckle(g,s,rng,60,.13);
  });
}
export function masonry(rng) {
  return texture(512,(g,s)=>{
    g.fillStyle='#6d6070';g.fillRect(0,0,s,s);
    for (let row=0;row<6;row++) for (let i=-1;i<5;i++) {
      const w=s/4, h=s/6, v=180+rng()*60|0;
      g.fillStyle=`rgb(${v},${v-5},${v-9})`;
      g.beginPath();g.roundRect(i*w+(row%2)*w/2+5,row*h+5,w-10,h-10,13);g.fill();
      g.fillStyle='rgba(50,25,60,.22)';g.fillRect(i*w+(row%2)*w/2+12,(row+1)*h-20,w-24,11);
    }
    speckle(g,s,rng,130,.15);
  });
}
export const mottled=rng=>texture(512,(g,s)=>{
  g.fillStyle='#cfc8c8';g.fillRect(0,0,s,s);speckle(g,s,rng,900,.3);
});
const glowMap=()=>texture(128,(g,s)=>{
  const r=g.createRadialGradient(s/2,s/2,0,s/2,s/2,s/2);
  r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.25,'rgba(255,255,255,.42)');r.addColorStop(1,'rgba(255,255,255,0)');
  g.fillStyle=r;g.fillRect(0,0,s,s);
});

const VERT='varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
// Ink from depth jumps and creases, then focus blur, glow, vignette and tone curve in one pass.
const POST=`
#include <packing>
varying vec2 u;
uniform sampler2D color,normals,depth;
uniform vec2 texel;uniform vec3 ink;
uniform float near,far,focus,px,aspect,bokeh;uniform vec2 centre;
float dist(vec2 p){return -perspectiveDepthToViewZ(texture2D(depth,p).x,near,far);}
float line(vec2 p){
  vec4 n=texture2D(normals,p);if(n.a<.5)return 0.;
  float z=dist(p),e=0.;
  float w=px*mix(2.3,.9,smoothstep(8.,45.,z));
  for(int i=0;i<4;i++){
    vec2 d=(i==0?vec2(1,0):i==1?vec2(0,1):i==2?vec2(.7,.7):vec2(.7,-.7))*texel*w;
    float a=dist(p-d),b=dist(p+d);
    e=max(e,smoothstep(.012,.04,2.-z/a-z/b));
    vec4 q=texture2D(normals,p+d);
    if(q.a>.5&&abs(b-z)<z*.02)e=max(e,.8*(1.-smoothstep(.55,.82,dot(n.xyz,q.xyz))));
  }
  return e*(1.-.8*smoothstep(24.,60.,z));
}
void main(){
  float z=texture2D(normals,u).a<.5?far:dist(u);
  // Distance blur stays small so the backdrop reads. The near framing layer blurs strongly.
  float coc=px*(z<focus?9.*smoothstep(.22,.6,1.-z/focus):2.6*smoothstep(.5,2.5,z/focus-1.)+bokeh*smoothstep(.12,.75,z/focus-1.));
  vec3 c=vec3(0.);float total=0.;vec3 glow=vec3(0.);
  for(int i=0;i<20;i++){
    float a=float(i)*2.39996,r=sqrt(float(i)/20.);
    vec2 o=vec2(cos(a),sin(a))*r*texel;
    vec2 p=u+o*coc;
    vec3 s=min(texture2D(color,p).rgb,vec3(6.));
    float weight=coc<1.5*px||texture2D(normals,p).a<.5||abs(dist(p)-z)<z*.35?1.:.12;
    c+=s*weight;total+=weight;
    glow+=max(min(texture2D(color,u+o*px*30.).rgb,vec3(4.))-1.,0.);
  }
  c/=total;
  c=mix(c,ink,line(u)*(1.-smoothstep(1.5,5.,coc/px)));
  glow/=20.;glow=mix(glow,vec3(dot(glow,vec3(.4,.4,.2))),.45); // softer, so dark lines do not turn red
  c+=glow*.55;
  vec2 q=(u-centre)*vec2(min(aspect,1.15),1.);
  c*=mix(1.14,.52,smoothstep(.16,.78,length(q)));
  c=max(c,0.);c=c*(1.+c/9.)/(1.+c*.62);
  c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,1.16);
  gl_FragColor=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1.);
}`;

/** A fresh scene on the shared renderer. Everything from the previous scene is released. */
export async function openStage(width,height,fov=32) {
  T ??= await import('/three.js');
  // Own renderer: shadows and targets must not leak into the small transparent 3D styles.
  gl ??= new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});
  for (const x of trash) x.dispose();
  trash=[];
  gl.setSize(width,height,false);
  gl.shadowMap.enabled=true;
  gl.shadowMap.type=T.PCFSoftShadowMap;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(fov,width/height,.3,160);
  camera.layers.enable(NOINK);
  const keep=x=>(trash.push(x),x);
  const hue=(hex,s=1,l=1)=>{
    const o={};new T.Color(hex).getHSL(o);
    return new T.Color().setHSL(o.h,clamp(o.s*s),clamp(o.l*l));
  };
  const mat=(color,o={})=>keep(new T.MeshStandardMaterial({color,roughness:.85,...o}));
  const geo={
    ball:keep(new T.SphereGeometry(1,28,18)), box:keep(new T.BoxGeometry(1,1,1)),
    cone:keep(new T.ConeGeometry(1,1,8)), rock:keep(new T.DodecahedronGeometry(1,1)),
    tube:keep(new T.CylinderGeometry(1,1,1,20)), quad:keep(new T.PlaneGeometry(1,1))
  };
  function put(parent,g,m,[x,y,z],[sx,sy=sx,sz=sx],rot) {
    const o=new T.Mesh(g,m);
    o.position.set(x,y,z);o.scale.set(sx,sy,sz);
    if (rot) o.rotation.set(...rot);
    o.castShadow=o.receiveShadow=true;
    parent.add(o);
    return o;
  }
  const soft=glowMap();
  const sprite=(color,scale,x,y,z,opacity=1)=>{
    const o=new T.Sprite(keep(new T.SpriteMaterial({map:soft,color,transparent:true,opacity,fog:false,
      blending:T.AdditiveBlending,depthWrite:false})));
    o.position.set(x,y,z);o.scale.setScalar(scale);o.layers.set(NOINK);scene.add(o);
    return o;
  };
  const color=keep(new T.WebGLRenderTarget(width,height,{type:T.HalfFloatType,samples:4}));
  const info=keep(new T.WebGLRenderTarget(width,height,{type:T.HalfFloatType,
    depthTexture:new T.DepthTexture(width,height,T.UnsignedIntType)}));
  info.texture.minFilter=info.texture.magFilter=T.NearestFilter;
  const normals=keep(new T.MeshNormalMaterial());
  normals.onBeforeCompile=s=>{ // raw view normals. The packed form needs unpacking for the crease angle
    s.fragmentShader=s.fragmentShader.replace('packNormalToRGB( normal )','normal');
  };
  const uniforms={color:{value:color.texture},normals:{value:info.texture},depth:{value:info.depthTexture},
    texel:{value:new T.Vector2(1/width,1/height)},ink:{value:new T.Color('#120a1c')},near:{value:.3},far:{value:160},
    focus:{value:12},bokeh:{value:0},px:{value:Math.min(width,height)/1080},aspect:{value:width/height},centre:{value:new T.Vector2(.5,.5)}};
  const post=new T.Scene(), flat=new T.OrthographicCamera(-1,1,1,-1,0,1);
  post.add(new T.Mesh(keep(new T.PlaneGeometry(2,2)),keep(new T.ShaderMaterial({uniforms,vertexShader:VERT,
    fragmentShader:POST,depthTest:false,depthWrite:false}))));
  /** Draw the scene and return the canvas. centre is the light pool in 0..1 from the bottom left, bokeh the
   *  extra background blur in pixels at 1080p. */
  function render(clear,focus,centre,bokeh=0) {
    uniforms.focus.value=focus;uniforms.bokeh.value=bokeh;uniforms.centre.value.set(...centre);
    gl.setRenderTarget(color);gl.setClearColor(clear,1);gl.clear();gl.render(scene,camera);
    // World normals and depth without sky, glows or dust.
    camera.layers.disable(NOINK);scene.overrideMaterial=normals;gl.shadowMap.autoUpdate=false;
    gl.setRenderTarget(info);gl.setClearColor(0,0);gl.clear();gl.render(scene,camera);
    scene.overrideMaterial=null;camera.layers.enable(NOINK);gl.shadowMap.autoUpdate=true;
    gl.setRenderTarget(null);gl.render(post,flat);
    return gl.domElement;
  }
  return {T,scene,camera,keep,mat,geo,put,sprite,hue,soft,render};
}
