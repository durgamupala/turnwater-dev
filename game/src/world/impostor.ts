import * as THREE from 'three';
import type { Sky } from '../look';
import { part } from '../realframe';

// Far trees as impostors baked AT LOAD from the scatter pipeline's own LOD0 tree (so they are that tree, seen from far):
// the tree is drawn from N azimuths into an albedo atlas and a normal atlas (orthographic, alpha-cut leaves); each far
// instance is then one upright quad that turns to the camera, shows the two baked views nearest to where you stand and
// is lit like the rest of the scene (sun irradiance x wrapped N.L + sky irradiance, Lambert / pi). Replaces ~3-7 k
// triangle LOD1 trees beyond the impostor distance (phones: 2,400 far trees were ~30 M triangles a frame).
export interface ImpPart { geo: THREE.BufferGeometry; mat: THREE.Material; local: THREE.Matrix4 }
const N = 8, TILE = 256;

export class Impostor {
  /** a chapter's tone match of the cards to its full trees (1 = unchanged; e5's aerial view sets its own, world.ts) */
  static lift = { value: 1 };
  mesh: THREE.InstancedMesh; private u: Record<string, THREE.IUniform>; rtA?: THREE.WebGLRenderTarget; rtN?: THREE.WebGLRenderTarget;
  constructor(albedo: THREE.Texture, normal: THREE.Texture, size: THREE.Vector2, centre: THREE.Vector2, cap: number) {
    const g = new THREE.PlaneGeometry(1, 1); g.translate(0, 0.5, 0);
    this.u = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { tA: { value: null }, tN: { value: null }, uSize: { value: new THREE.Vector2() }, uCentre: { value: new THREE.Vector2() },
      uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunE: { value: new THREE.Color() }, uSkyE: { value: new THREE.Color() }, uLift: Impostor.lift }]);
    this.u.tA.value = albedo; this.u.tN.value = normal; this.u.uSize.value.copy(size); this.u.uCentre.value.copy(centre);
    const m = new THREE.ShaderMaterial({ uniforms: this.u, fog: true, alphaToCoverage: true,   // MSAA scene target (look.ts samples 4): soft crown edges against the sky, not stair-steps
     
      vertexShader: `uniform vec2 uSize, uCentre; varying vec2 vUv; varying float vA; varying float vYaw; varying float vDown; ${part('i') ? 'varying vec4 vR;' : ''}
        #include <common>
        #include <fog_pars_vertex>
        void main() {
          vec3 P = (instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz; vec3 X = (instanceMatrix * vec4(1.0, 0.0, 0.0, 0.0)).xyz; float s = length(X);
          float yaw = atan(-X.z, X.x); vYaw = yaw; ${part('i') ? 'vR = vec4(normalize(cameraPosition - P), fract(sin(dot(P.xz, vec2(12.9898, 78.233))) * 43758.5453));' : ''}
          vec3 c = P + s * vec3(cos(yaw) * uCentre.x + sin(yaw) * uCentre.y, 0.0, -sin(yaw) * uCentre.x + cos(yaw) * uCentre.y);   // crown centre (variant space offset, turned)
          vec3 to = cameraPosition - c; to.y = 0.0; to = normalize(to); vec3 right = vec3(to.z, 0.0, -to.x);
          vec3 w = c + right * (position.x * uSize.x * s) + vec3(0.0, position.y * uSize.y * s, 0.0);
          // camera azimuth in the tree's own frame -> which baked views to show
          float a = atan(to.x, to.z) - yaw; vA = a;
          // how steeply the camera looks down on this crown (0 at eye level): an aerial view sees sunlit tops, not the side bake's shaded inside
          vec3 top = c + vec3(0.0, uSize.y * s * 0.7, 0.0); vDown = clamp((cameraPosition.y - top.y) / max(length(cameraPosition - top), 1e-3), 0.0, 1.0);
          vUv = uv; vec4 mvPosition = viewMatrix * vec4(w, 1.0); gl_Position = projectionMatrix * mvPosition;
          #include <fog_vertex>
        }`,
      fragmentShader: `uniform sampler2D tA, tN; uniform vec3 uSunDir, uSunE, uSkyE; uniform float uLift; varying vec2 vUv; varying float vA; varying float vYaw; varying float vDown; ${part('i') ? 'varying vec4 vR;' : ''}
        #include <common>
        #include <fog_pars_fragment>
        vec4 view(sampler2D t, float k) { k = mod(k, ${N}.0); return texture2D(t, vec2((k + vUv.x) / ${N}.0, vUv.y)); }
        void main() {
          float f = mod(vA / (2.0 * PI) * ${N}.0, ${N}.0); float k0 = floor(f), m = f - k0;
          vec4 a0 = view(tA, k0), a1 = view(tA, k0 + 1.0); vec4 a = mix(a0, a1, m); float cov = clamp((a.a - 0.5) / max(fwidth(a.a), 1e-4) + 0.5, 0.0, 1.0); if (cov <= 0.0) discard;
          a.rgb /= max(a.a, 1e-3);   // mips average leaf colour with the clear (0,0,0,0) background: undo, or every crown gets a dark rim
          vec4 n0 = view(tN, k0), n1 = view(tN, k0 + 1.0); vec4 nm = mix(n0, n1, m); vec3 nv = normalize(nm.xyz / max(nm.a, 1e-3) * 2.0 - 1.0);
          // view-space normal of the bake (x right, y up, z toward that bake camera) -> world, through the view's azimuth and the tree's yaw
          float az = (k0 + m) * 2.0 * PI / ${N}.0 + vYaw; vec3 back = vec3(sin(az), 0.0, cos(az)), right = vec3(back.z, 0.0, -back.x);
          vec3 n = normalize(nv.x * right + nv.y * vec3(0.0, 1.0, 0.0) + nv.z * back);
          float up = smoothstep(0.04, 0.4, vDown); n = normalize(mix(n, vec3(0.0, 1.0, 0.0), up * 0.85));   // from above: the crown top faces the sky
          float ndl = max(0.0, dot(n, uSunDir) * 0.7 + 0.3);   // wrapped: leaves pass light
          // 0.5: a crown shades its own inside (the real tree gets that from its shadow maps and AO, the card cannot); seen from above
          // the camera sees the lit outer leaves instead (aerial views read as black blobs at 0.5). Eye level: unchanged
          gl_FragColor = vec4(a.rgb * (uSunE * ndl + uSkyE) * mix(0.5, 1.0, up) * uLift / PI, cov);
          ${part('i') ? `{ // ?real: a wood in sun is about a third as bright as the meadow, not a tenth: sun through the leaves, sky from
            // above, the crown's own shade only low and inside, and every tree its own green
            float hgt = smoothstep(0.05, 0.75, vUv.y), bk = max(0.0, -dot(vR.xyz, uSunDir)); vec3 alb = max(a.rgb, vec3(0.012, 0.02, 0.006)) * mix(vec3(0.75, 0.85, 0.8), vec3(1.2, 1.05, 0.75), vR.w); alb *= min(1.0, 0.11 / max(alb.g, 1e-4));
            vec3 thr = alb * sqrt(alb / max(max(alb.r, alb.g), max(alb.b, 1e-4)));
            gl_FragColor.rgb = (alb * (uSunE * ndl * 1.25 + uSkyE * (0.55 + 0.45 * n.y)) + thr * uSunE * (0.2 + 0.55 * bk * bk)) * mix(0.45, 1.0, hgt) * mix(1.0, 1.15, up) * uLift / PI; }` : ''}
          #include <fog_fragment>
        }` });
    this.u = m.uniforms; this.u.uLift = Impostor.lift; this.mesh = new THREE.InstancedMesh(g, m, cap); this.mesh.count = 0; this.mesh.frustumCulled = false; this.mesh.castShadow = false; this.mesh.receiveShadow = false;
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.mesh.name = 'impostor';
  }
  light(sky: Sky) { this.u.uSunDir.value.copy(sky.sunDir); this.u.uSunE.value.copy(sky.sun.color).multiplyScalar(sky.sun.intensity); const e = sky.data.sky_irradiance_rgb; this.u.uSkyE.value.setRGB(e[0], e[1], e[2]); }

  // bake: N orthographic side views of the LOD0 tree, albedo (map x colour, alpha-cut) and view-space normals
  static bake(renderer: THREE.WebGLRenderer, parts: ImpPart[], cap: number) {
    const grp = new THREE.Group(); const box = new THREE.Box3();
    const albedoMats: THREE.Material[] = [], normalMats: THREE.Material[] = [];
    for (const p of parts) {
      const src = p.mat as THREE.MeshStandardMaterial; const cut = src.alphaTest > 0 || src.transparent || !!src.alphaMap ? 0.5 : 0;
      albedoMats.push(new THREE.MeshBasicMaterial({ map: src.map ?? null, color: src.color ?? new THREE.Color(1, 1, 1), alphaTest: cut, side: THREE.DoubleSide, vertexColors: !!p.geo.attributes.color && !!(src as any).vertexColors }));   // tint/crown-depth shade live in COLOR_0
      normalMats.push(new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { map: { value: src.map ?? null }, cut: { value: cut } },
        vertexShader: 'varying vec3 vN; varying vec2 vUv; void main(){ vUv = uv; vN = normalize(normalMatrix * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: `uniform sampler2D map; uniform float cut; varying vec3 vN; varying vec2 vUv; void main(){
          if (cut > 0.0 && texture2D(map, vUv).a < cut) discard;
          vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; if (n.z < 0.0) n.z = -n.z * 0.3; gl_FragColor = vec4(normalize(n) * 0.5 + 0.5, 1.0); }` }));
      const m = new THREE.Mesh(p.geo, albedoMats[albedoMats.length - 1]); m.matrixAutoUpdate = false; m.matrix.copy(p.local); grp.add(m);
    }
    grp.updateMatrixWorld(true); box.setFromObject(grp, true);
    const c = box.getCenter(new THREE.Vector3()), sz = box.getSize(new THREE.Vector3()); const r = Math.hypot(sz.x, sz.z) / 2 * 1.02, h = sz.y * 1.02;
    const rtA = new THREE.WebGLRenderTarget(TILE * N, Math.round(TILE * h / (2 * r)), { colorSpace: THREE.LinearSRGBColorSpace }), rtN = rtA.clone();
    for (const t of [rtA.texture, rtN.texture]) { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; }
    const scene = new THREE.Scene(); scene.add(grp); const cam = new THREE.OrthographicCamera(-r, r, box.min.y + h, box.min.y, 0.01, 4 * r + 10);
    const prev = renderer.getRenderTarget(), pc = renderer.getClearColor(new THREE.Color()), pa = renderer.getClearAlpha(); const sc = renderer.getScissorTest();
    renderer.setClearColor(0x000000, 0); const ac = renderer.autoClear; renderer.autoClear = false;   // each tile must not clear the others (setRenderTarget resets the scissor test to the target's own)
    for (const [rt, mats] of [[rtA, albedoMats], [rtN, normalMats]] as const) {
      grp.children.forEach((m, i) => { (m as THREE.Mesh).material = mats[i]; });
      renderer.setRenderTarget(rt); renderer.setScissorTest(false); renderer.clear();
      renderer.setScissorTest(true);
      for (let k = 0; k < N; k++) {
        const a = k * 2 * Math.PI / N; cam.position.set(c.x + Math.sin(a) * 2 * r, 0, c.z + Math.cos(a) * 2 * r); cam.lookAt(c.x, 0, c.z); cam.top = box.min.y + h; cam.bottom = box.min.y; cam.updateProjectionMatrix();
        const vp = new THREE.Vector4(k * TILE, 0, TILE, rt.height); rt.viewport.copy(vp); rt.scissor.copy(vp); renderer.setRenderTarget(rt); renderer.render(scene, cam);
      }
    }
    renderer.autoClear = ac; renderer.setScissorTest(sc); renderer.setRenderTarget(prev); renderer.setClearColor(pc, pa);
    rtA.viewport.set(0, 0, rtA.width, rtA.height); rtN.viewport.set(0, 0, rtN.width, rtN.height);
    const imp = new Impostor(rtA.texture, rtN.texture, new THREE.Vector2(2 * r, h), new THREE.Vector2(c.x, c.z), cap); imp.rtA = rtA; imp.rtN = rtN; return imp;
  }
}
