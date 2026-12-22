#version 300 es
// Original winged toaster, modelled with signed distance fields and ray marched.
precision highp float;
precision highp int;
uniform vec2 uSize;    // full image size in pixels
uniform float uFlap;   // wing angle above horizontal, in radians
uniform int uToast;    // 0 draws the toaster, 1 an upright slice of toast, 2 a slice lying flat
uniform float uTurn;   // how far the slice has tumbled, in radians
out vec4 fragColor;

const float PI = 3.14159265;
const vec3 TARGET = vec3(.05, .22, .25);
const int METAL = 1, DARK = 2, KNOB = 3, TOAST = 4, WING = 5, BASE = 6;

float hash(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
  vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float smax(float a, float b, float k) { return -smin(-a, -b, k); }
float box2(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return min(max(q.x, q.y), 0.) + length(max(q, 0.)) - r; }
float box3(vec3 p, vec3 b, float r) { vec3 q = abs(p) - b + r; return min(max(q.x, max(q.y, q.z)), 0.) + length(max(q, 0.)) - r; }
float extrude(float d, float z, float h, float r) { vec2 w = vec2(d + r, abs(z) - h + r); return min(max(w.x, w.y), 0.) + length(max(w, 0.)) - r; }
float capsule(vec3 p, vec3 a, vec3 b, float ra, float rb) {
  vec3 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0., 1.);
  return length(pa - ba * h) - mix(ra, rb, h);
}

// A slice with few, visible corners, like an early-2000s game model.
float bread(vec2 p) {
  vec2 v[12] = vec2[12](vec2(.50,-.62), vec2(.53,.10), vec2(.67,.24), vec2(.66,.46), vec2(.50,.61), vec2(.22,.67),
                        vec2(-.22,.67), vec2(-.50,.61), vec2(-.66,.46), vec2(-.67,.24), vec2(-.53,.10), vec2(-.50,-.62));
  float d = dot(p - v[0], p - v[0]), s = 1.;
  for (int i = 0, j = 11; i < 12; j = i, i++) {
    vec2 e = v[j] - v[i], w = p - v[i], b = w - e * clamp(dot(w, e) / dot(e, e), 0., 1.);
    d = min(d, dot(b, b));
    bvec3 c = bvec3(p.y >= v[i].y, p.y < v[j].y, e.x * w.y > e.y * w.x);
    if (all(c) || all(not(c))) s = -s;
  }
  return s * sqrt(d);
}
vec3 toastSpace(vec3 p) {
  p -= TARGET;
  if (uToast == 2) {                                       // lying flat, top edge leading
    float t = uTurn, k = uTurn * .35;
    p.xz = mat2(cos(t), -sin(t), sin(t), cos(t)) * p.xz;
    p.xy = mat2(cos(k), -sin(k), sin(k), cos(k)) * p.xy;
    return vec3(p.z, -p.x, p.y);
  }
  float a = .62 + uTurn, b = -.30;
  p.xz = mat2(cos(a), -sin(a), sin(a), cos(a)) * p.xz;
  p.xy = mat2(cos(b), -sin(b), sin(b), cos(b)) * p.xy;
  return p;
}

// Wing space: x = towards the back, y = outwards along the wing, z = the wing's thickness.
// The wing follows an arc, so it sweeps back in a banana shape.
vec2 arm(float t) { float h = -.35 + 1.65 * t; return 1.08 * vec2(cos(.35) - cos(h), sin(h) + sin(.35)); }

float feather(vec3 p, vec2 base, float ang, float len, float wid, float lift) {
  p.xy -= base; p.z -= lift;
  vec2 dir = vec2(sin(ang), cos(ang));
  float a = dot(p.xy, dir), b = dot(p.xy, vec2(dir.y, -dir.x));
  b -= .17 * a * a / len;                                  // feathers curve back too
  float w = wid * (.5 + .5 * smoothstep(0., len * .55, a));
  float d = length(vec2(b, a - clamp(a, 0., len - wid))) - w;
  float bend = p.z + b * .27 - .05 * a * a;                // overlap like shingles, tips curl
  return extrude(d, bend, .016, .014) * .8;
}

float wing(vec3 p) {
  vec3 q = vec3(p.x + .42, p.y - .05, abs(p.z) - .45);
  float c = cos(uFlap), s = sin(uFlap);
  vec3 w = vec3(q.x, c * q.z + s * q.y, -s * q.z + c * q.y);
  float tilt = .36 - .9 * max(sin(uFlap), 0.), ci = cos(tilt), si = sin(tilt); // wings twist as they flap
  w.xz = vec2(ci * w.x + si * w.z, -si * w.x + ci * w.z);
  w.z += .10 * w.y * w.y;                                  // the wing arches as it extends
  float bound = length(w - vec3(.5, .75, 0)) - 1.6;
  if (bound > .25) return bound;
  float d = 1e3;
  for (int i = 0; i < 13; i++) {                           // long flight feathers
    float t = float(i) / 12.;
    d = min(d, feather(w, arm(t), mix(1.62, 1.12, t), mix(.66, .86, sin(t * PI * .8)), .115, (t - .5) * .05));
  }
  vec3 m = vec3(w.xy, abs(w.z));                           // shorter feathers on both faces
  for (int i = 0; i < 10; i++) {
    float t = float(i) / 9.;
    d = min(d, feather(m, arm(t * .96), mix(1.62, 1.15, t), .46, .105, .048 + (t - .5) * .02));
  }
  for (int i = 0; i < 9; i++) {
    float t = float(i) / 8.;
    d = min(d, feather(m, arm(t * .93), mix(1.6, 1.2, t), .26, .095, .075 + (t - .5) * .02));
  }
  float bone = 1e3;
  for (int i = 0; i < 6; i++) {
    float t = float(i) / 6., u = float(i + 1) / 6.;
    bone = smin(bone, capsule(w, vec3(arm(t * .97), 0), vec3(arm(u * .97), 0), mix(.125, .07, t), mix(.125, .07, u)), .05);
  }
  return smin(d, bone, .05) * .85;
}

vec2 pick(vec2 a, vec2 b) { return a.x < b.x ? a : b; }

vec2 map(vec3 p) {
  if (uToast > 0) {
    vec3 q = toastSpace(p);
    return vec2(extrude(bread(q.xy), q.z, .12, .012), float(TOAST));
  }
  float bulge = .10 * (1. - p.y * p.y * 1.5) * (1. - .3 * p.x * p.x);
  float body = box3(p, vec3(1.15, .75, .50 + bulge), .20) * .95;  // same roundness everywhere
  for (int i = 0; i < 3; i++) body += .014 * (1. - smoothstep(.0, .028, abs(p.y + .28 + .1 * float(i)))); // trim lines
  float slots = min(box3(p - vec3(0, .7, .19), vec3(.78, .6, .085), .05), box3(p - vec3(0, .7, -.19), vec3(.78, .6, .085), .05));
  float track = box3(p - vec3(-1.15, .12, 0), vec3(.1, .36, .035), .03);
  float cut = min(slots, track);
  float shell = smax(body, -cut, .035);
  vec2 r = vec2(shell, cut < .02 ? float(DARK) : float(METAL));
  vec3 f = vec3(abs(p.x) - .84, p.y + .74, abs(p.z) - .36);
  r = pick(r, vec2(box3(f, vec3(.11, .12, .09), .04), float(BASE)));
  float knob = box3(p - vec3(-1.36, .33, 0), vec3(.085, .06, .2), .055);
  r = pick(r, vec2(knob, float(KNOB)));
  r = pick(r, vec2(capsule(p, vec3(-1., .33, 0), vec3(-1.33, .33, 0), .03, .03), float(METAL)));
  vec3 dial = p - vec3(-1.17, -.42, 0);
  r = pick(r, vec2(extrude(length(dial.yz) - .1, dial.x, .07, .025), float(KNOB)));
  r = pick(r, vec2(wing(p), float(WING)));
  return r;
}

vec2 march(vec3 ro, vec3 rd, float start, float far, int steps) {
  float t = start;
  for (int i = 0; i < steps; i++) {
    vec2 h = map(ro + rd * t);
    if (h.x < .0006 * t) return vec2(t, h.y);
    t += h.x * .8;
    if (t > far) break;
  }
  return vec2(-1);
}
vec3 normal(vec3 p) {
  vec2 e = vec2(1, -1) * .0012;
  return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x);
}
float shadow(vec3 p, vec3 l) {
  float r = 1., t = .03;
  for (int i = 0; i < 40; i++) { float h = map(p + l * t).x; r = min(r, 9. * h / t); t += clamp(h, .02, .2); if (r < .01 || t > 4.) break; }
  return clamp(r, 0., 1.);
}
float occlusion(vec3 p, vec3 n) {
  float o = 0., s = 1.;
  for (int i = 1; i <= 5; i++) { float h = .055 * float(i); o += (h - map(p + n * h).x) * s; s *= .75; }
  return clamp(1. - 2.1 * o, 0., 1.);
}

// Soft, blurred surroundings, so the metal looks satin instead of mirror-polished.
vec3 studio(vec3 d) {
  vec3 c = mix(vec3(.055, .06, .08), vec3(.27, .30, .365), smoothstep(-.45, .7, d.y));
  c += vec3(.34, .36, .40) * exp(-45. * (d.y - .42) * (d.y - .42));  // a long light overhead, for a gleam on the edges
  return c * (1. - .62 * exp(-14. * (d.y - .02) * (d.y - .02)));   // a soft dark horizon makes it read as metal
}

const vec3 KEY = vec3(-.42, .72, .55);

vec3 matte(vec3 p, vec3 n, vec3 v, int id, bool full) {
  vec3 l = normalize(KEY), base = vec3(.02);
  float gloss = 0., wrap = 0.;
  if (id == KNOB) { base = vec3(.50, .025, .02); gloss = 1.; }
  if (id == BASE) { base = vec3(.022, .022, .027); gloss = .8; }
  if (id == DARK) { base = vec3(.05, .045, .045); }
  if (id == WING) { base = vec3(.56, .59, .66); wrap = .12; }
  if (id == TOAST) {
    vec3 q = toastSpace(p);
    vec3 cell = vec3(floor(q.xy * 13.) / 13., 1.), f = vec3(smoothstep(0., 1., fract(q.xy * 13.)), 0);
    float blotch = mix(mix(hash(cell + 3.), hash(cell + vec3(1./13., 0, 0) + 3.), f.x),
                       mix(hash(cell + vec3(0, 1./13., 0) + 3.), hash(cell + vec3(1./13., 1./13., 0) + 3.), f.x), f.y);
    float edge = bread(q.xy), middle = smoothstep(-.12, -.45, edge);
    base = mix(vec3(.66, .36, .10), vec3(.42, .165, .035), middle * .8);
    base *= .86 + .24 * blotch;
    if (edge > -.075 || abs(q.z) < .10) base = vec3(.24, .085, .02);
  }
  float sh = full ? shadow(p + n * .006, l) : 1., ao = full ? occlusion(p, n) : .8;
  float key = clamp((dot(n, l) + wrap) / (1. + wrap), 0., 1.) * mix(sh, 1., wrap * .35);
  vec3 light = vec3(2.1, 2.0, 1.85) * key + mix(vec3(.24, .20, .22), vec3(.42, .52, .75), n.y * .5 + .5) * ao;
  light += vec3(.30, .42, .70) * pow(clamp(1. + dot(n, v), 0., 1.), 3.) * ao;
  vec3 c = base * light * .62;
  if (gloss > 0.) {
    float fr = .04 + .96 * pow(clamp(1. + dot(n, v), 0., 1.), 5.);
    c += studio(reflect(v, n)) * fr * gloss * ao + pow(clamp(dot(reflect(v, n), l), 0., 1.), 90.) * sh * gloss;
  }
  return c;
}

vec3 shade(vec3 ro, vec3 rd, vec2 hit) {
  vec3 p = ro + rd * hit.x, n = normal(p);
  int id = int(hit.y + .5);
  if (id != METAL) return matte(p, n, rd, id, true);
  vec3 r = reflect(rd, n), l = normalize(KEY);
  float ao = occlusion(p, n), sh = shadow(p + n * .006, l);
  // Leaning the reflection towards the surface direction keeps highlights even around corners.
  r = normalize(r + 1.6 * n);
  vec3 c = studio(r) * ao;
  c += vec3(.055, .055, .054) * clamp(dot(n, l), 0., 1.) * sh;
  c += (vec3(.30, .295, .28) * pow(clamp(dot(r, l), 0., 1.), 24.) + vec3(.22, .215, .205) * pow(clamp(dot(r, l), 0., 1.), 90.)) * sh;
  c += vec3(.14, .165, .21) * pow(clamp(1. + dot(n, rd), 0., 1.), 3.) * ao;
  return c;
}

void main() {
  vec3 target = TARGET, eye = target + vec3(-4.2, 3.0, 4.8);
  vec3 f = normalize(target - eye), s = normalize(cross(f, vec3(0, 1, 0))), u = cross(s, f);
  vec2 uv = (2. * gl_FragCoord.xy - uSize) / uSize.y;
  vec3 rd = normalize(uv.x * s + uv.y * u + 2.75 * f);
  vec2 hit = march(eye, rd, 3., 11., 170);
  if (hit.x < 0.) { fragColor = vec4(0); return; }
  vec3 c = shade(eye, rd, hit);
  c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14);   // film-like contrast
  fragColor = vec4(pow(clamp(c, 0., 1.), vec3(1. / 2.2)), 1);
}
