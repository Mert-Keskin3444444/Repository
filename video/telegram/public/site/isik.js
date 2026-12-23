// Projektör ışığı: sayaçtan sahneye düşen huzme ve içindeki toz. Yarım çözünürlükte çizilir, görünmezken durur.
(() => {
  const tuval = document.getElementById("isik");
  const gl = tuval.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return;
  const KOSE = "attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";
  const RENK = `precision highp float;
uniform vec2 boy,kaynak;uniform float t,guc,is,yon,cap;
float r1(float n){return fract(sin(n)*43758.5453);}
float r2(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float g1(float x){float i=floor(x),f=fract(x);return mix(r1(i),r1(i+1.),f*f*(3.-2.*f));}
float koni(float a,float en){return smoothstep(en,en*.35,abs(a));}
void main(){
  vec2 p=gl_FragCoord.xy-kaynak;
  float r=length(p)/boy.y;
  float a=atan(p.y,p.x)-yon;a=mod(a+3.14159,6.28318)-3.14159;
  float hiz=mix(.12,.9,is);
  float isin=.45+.35*g1(a*26.+t*hiz)+.35*g1(a*61.-t*hiz*1.7)+.25*g1(a*140.+t*hiz*.6);
  isin*=mix(1.,.86+.14*step(.5,fract(t*12.)),is*.5);
  float sonum=1./(1.+r*1.5)*smoothstep(0.,cap,length(p)/boy.y);
  // Merceğin kenarında ışık renklerine ayrılır.
  vec3 k=vec3(koni(a,.62),koni(a,.585),koni(a+.012,.55));
  vec3 c=k*vec3(1.,.71,.4)*isin*sonum*.62;
  c+=koni(a-.5,.10)*vec3(.12,.2,.42)*sonum*.55+koni(a+.5,.08)*vec3(.5,.13,.08)*sonum*.45;
  float d=length(p)/boy.y;
  c+=vec3(1.,.68,.34)*.10*exp(-d*3.2);
  float toz=0.;
  for(int i=0;i<3;i++){
    float o=float(i),s=boy.y/(9.+o*7.);
    vec2 q=(gl_FragCoord.xy+vec2(t*(4.+o*3.),t*(-3.-o*2.)+sin(t*.2+o)*20.))/s;
    vec2 h=floor(q),f=fract(q)-.5;
    vec2 yer=vec2(r2(h+o),r2(h+7.3+o))-.5;
    float b=r2(h+3.1+o);
    toz+=smoothstep(.05+.03*b,0.,length(f-yer*.7))*step(.62,b)*(.5+.5*sin(t*(.5+b)+b*40.));
  }
  c+=toz*k*vec3(1.,.8,.55)*sonum*.75;
  c*=guc;
  c*=smoothstep(0.,.34,gl_FragCoord.y/boy.y);
  c+=(r2(gl_FragCoord.xy+fract(t))-.5)*.018;
  gl_FragColor=vec4(vec3(.0314,.0275,.0235)+max(c,-.02),1.);
}`;
  const prog = gl.createProgram();
  for (const [tur, kod] of [[gl.VERTEX_SHADER, KOSE], [gl.FRAGMENT_SHADER, RENK]]) {
    const s = gl.createShader(tur);
    gl.shaderSource(s, kod);
    gl.compileShader(s);
    gl.attachShader(prog, s);
  }
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.bindAttribLocation(prog, 0, "a");
  gl.vertexAttribPointer(gl.getAttribLocation(prog, "a"), 2, gl.FLOAT, false, 0, 0);
  const u = Object.fromEntries(["boy", "kaynak", "t", "guc", "is", "yon", "cap"].map((ad) => [ad, gl.getUniformLocation(prog, ad)]));

  const sade = matchMedia("(prefers-reduced-motion: reduce)");
  const sayac = document.getElementById("sayac");
  const d = { guc: 0, is: 0 };
  let kare = 0;
  let son = 0;
  function ciz(ms) {
    kare = 0;
    if (document.hidden) return;
    const olcek = Math.min(devicePixelRatio || 1, 2) * 0.5;
    const en = Math.round(tuval.clientWidth * olcek);
    const boy = Math.round(tuval.clientHeight * olcek);
    if (tuval.width !== en || tuval.height !== boy) {
      tuval.width = en;
      tuval.height = boy;
      gl.viewport(0, 0, en, boy);
    }
    const studyo = document.body.dataset.sekme === "studyo";
    const hedefGuc = studyo ? 1 : 0.22;
    const hedefIs = document.body.classList.contains("uretiyor") ? 1 : 0;
    const adim = sade.matches ? 1 : 0.05;
    d.guc += (hedefGuc - d.guc) * adim;
    d.is += (hedefIs - d.is) * adim;
    const k = sayac.getBoundingClientRect();
    const dar = innerWidth < 900;
    // Sayaç başka bölümde gizlidir: ışık sağ üst köşeden gelir.
    const x = k.width ? k.left + k.width / 2 : innerWidth * 0.86;
    const y = k.width ? k.top + k.height / 2 : -40;
    gl.uniform2f(u.boy, en, boy);
    gl.uniform2f(u.kaynak, x * olcek, boy - y * olcek);
    gl.uniform1f(u.t, sade.matches ? 8 : ms / 1000);
    gl.uniform1f(u.guc, d.guc);
    gl.uniform1f(u.is, d.is);
    gl.uniform1f(u.yon, dar ? -2.0 : -2.9);
    gl.uniform1f(u.cap, k.width ? (k.width * 0.47 * olcek) / boy : 0.02);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!sade.matches) iste();
  }
  function iste() {
    if (kare) return;
    kare = requestAnimationFrame((ms) => {
      kare = 0;
      if (ms - son < 30) return iste(); // 30 kare yeter, pil harcamasın
      son = ms;
      ciz(ms);
    });
  }
  addEventListener("resize", iste);
  addEventListener("scroll", iste, { passive: true });
  addEventListener("hashchange", iste);
  document.addEventListener("visibilitychange", iste);
  iste();
})();
