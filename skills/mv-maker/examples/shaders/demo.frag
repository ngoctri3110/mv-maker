// A project's own shader for `gen: "glsl:<colours>"` + `shader: {file: demo.frag}`.
// Write `vec3 scene(vec2 p)`; p is centred, the short side spans -0.5..0.5. Uniforms: see reference/shaders.md.
vec3 scene(vec2 p){
  float r = length(p), a = atan(p.y, p.x);
  float petals = 0.22 + 0.06 * sin(a * 5.0 + BEATS * PI * 0.5) * (0.5 + BASS) + 0.04 * BEAT;
  float flower = smoothstep(petals + 0.004, petals - 0.004, r);
  vec3 col = C0 + C1 * flower * (0.4 + 0.6 * r / petals);
  col += C2 * exp(-abs(r - petals) * 40.0) * (0.4 + LEVEL);
  return col;
}
