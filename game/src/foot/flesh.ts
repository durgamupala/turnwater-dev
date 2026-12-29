import * as THREE from 'three';
/** Light goes into living skin and comes out again a little further on, red furthest: the edge of a shadow is soft and warm, not cut. And skin is a little moist: a wide faint shine with a narrow one on it (not on the hair painted on a head, roughness near 1: there it drew shiny worms). Costs a few sums for each light, so a phone can have it. */
export function flesh(m: THREE.MeshStandardMaterial, /** 1 made the shaded side of a face glow like a lamp shade in the street's sun */ depth = 0.4) {
  const was = m.customProgramCacheKey(); const red = new THREE.Vector3(0.26, 0.09, 0.05).multiplyScalar(depth), old = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    old?.call(m, s, r); s.uniforms.uFlesh = { value: red };
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\nuniform vec3 uFlesh;\nvoid RE_Direct_Flesh( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 cN, const in PhysicalMaterial mat, inout ReflectedLight R ) {\n  RE_Direct_Physical( L, P, N, V, cN, mat, R );\n  float d = dot( N, L.direction ); vec3 w = clamp( ( vec3( d ) + uFlesh ) / ( 1. + uFlesh ), 0., 1. ); w *= w * .35 + .65;\n  R.directDiffuse += max( w - vec3( saturate( d ) ), 0. ) * L.color * BRDF_Lambert( mat.diffuseColor );\n  PhysicalMaterial wet = mat; wet.roughness = max( mat.roughness * .62, .2 ); vec3 h = saturate( d ) * L.color; R.directSpecular += h * BRDF_GGX( L.direction, V, N, wet ) * .09 * ( 1. - smoothstep( .7, .9, mat.roughness ) );\n}\n#undef RE_Direct\n#define RE_Direct RE_Direct_Flesh');
    s.fragmentShader = s.fragmentShader.replace('RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own )', 'RE_Direct_Flesh( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own )');
    // the wall of the open mouth (dark red in the picture) gets no light of the room to mirror, or it turns grey and purple. Without a hard limit: that drew black flecks along brown hair
    s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', '#include <aomap_fragment>\n{ float wall = smoothstep( .14, .09, diffuseColor.r ) * smoothstep( .3, .22, diffuseColor.g / max( diffuseColor.r, .001 ) ); reflectedLight.indirectDiffuse *= 1. - .75 * wall; reflectedLight.directDiffuse *= 1. - .6 * wall; reflectedLight.indirectSpecular *= 1. - .95 * wall; reflectedLight.directSpecular *= 1. - .9 * wall; }');
  };
  m.customProgramCacheKey = () => was + 'flesh' + depth; m.needsUpdate = true; return m;
}
/** Teeth and tongue lie in the shade of the lips and cheeks: the further back, the darker. Without it the back teeth shine as if the head were open. */
export function mouthShade(mesh: THREE.Mesh, back = 0.06) {
  const p = mesh.geometry.attributes.position, n = p.count, c = new Float32Array(n * 3); let lo = Infinity, hi = -Infinity;
  for (let i = 0; i < n; i++) { const z = p.getZ(i); lo = Math.min(lo, z); hi = Math.max(hi, z); }
  for (let i = 0; i < n; i++) { const t = Math.min(1, Math.max(0, ((p.getZ(i) - lo) / (hi - lo) - 0.25) / 0.7)); c.fill(back + (1 - back) * t * t * (3 - 2 * t), i * 3, i * 3 + 3); }
  mesh.geometry.setAttribute('color', new THREE.BufferAttribute(c, 3));
  const m = mesh.material as THREE.MeshStandardMaterial; m.vertexColors = true; m.envMapIntensity = 0.12; m.roughness = Math.max(m.roughness, 0.72); m.roughnessMap = null; m.normalScale.setScalar(0.35); m.needsUpdate = true;
}
/** Skin folds where a face moves: lines over the forehead when the brows go up, upright ones between them in a frown, folds beside the nose and at the
 *  outer eye in a smile. `tex` holds the three kinds of fold in red, green and blue (tools/people/woman/bare/creases.py); each shows only as far as the
 *  head has that shape just now, left and right apart. Without it a forehead stays a smooth shield whatever the brows do. */
export function creases(mesh: THREE.Mesh, tex: THREE.Texture, deep = 0.55) {
  const d = mesh.morphTargetDictionary, m = [mesh.material].flat()[0] as THREE.MeshStandardMaterial; if (!d || !mesh.morphTargetInfluences || !m.map) return; tex.colorSpace = THREE.NoColorSpace; tex.flipY = false; tex.anisotropy = 8; tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  const L = { value: new THREE.Vector3() }, R = { value: new THREE.Vector3() }, at = (n: string) => (d[n] === undefined ? 0 : mesh.morphTargetInfluences![d[n]]), was = m.customProgramCacheKey(), old = m.onBeforeCompile, before = mesh.onBeforeRender;
  mesh.onBeforeRender = function (...a) { for (const [v, s] of [[L.value, 'L'], [R.value, 'R']] as const) v.set(Math.min(1.1, 0.05 + Math.max(0, at('brow_up_' + s) - 0.12) * 1.1 + at('worry') * 0.6), Math.min(1.1, 0.04 + at('frown') * 1.05 + at('sneer') * 0.35), Math.min(1, at('smile') * 0.45 + at('cheek_' + s) * 0.5 + at('squint_' + s) * 0.3 + at('sneer') * 0.3)); before.apply(this, a); };
  m.onBeforeCompile = (s, r) => {
    old?.call(m, s, r); Object.assign(s.uniforms, { tFold: { value: tex }, uFoldL: L, uFoldR: R, uFoldDeep: { value: deep } });
    s.fragmentShader = s.fragmentShader.replace('#include <map_pars_fragment>', '#include <map_pars_fragment>\nuniform sampler2D tFold; uniform vec3 uFoldL, uFoldR; uniform float uFoldDeep;\nfloat foldAt( vec2 u ) { return dot( texture2D( tFold, u ).rgb - .5, mix( uFoldR, uFoldL, smoothstep( .47, .53, u.x ) ) ) * 2.4; }')
      .replace('#include <map_fragment>', '#include <map_fragment>\nfloat fold0 = foldAt( vMapUv ); diffuseColor.rgb *= mix( vec3( 1. ), vec3( .74, .60, .56 ), clamp( -fold0 * uFoldDeep, 0., 1. ) );')
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{ vec2 ux = dFdx( vMapUv ), uy = dFdy( vMapUv ); float k = .00055 * uFoldDeep; vec2 dH = vec2( foldAt( vMapUv + ux ) - fold0, foldAt( vMapUv + uy ) - fold0 ) * k; vec3 sx = dFdx( - vViewPosition ), sy = dFdy( - vViewPosition ), r1 = cross( sy, normal ), r2 = cross( normal, sx ); float q = dot( sx, r1 ) * faceDirection; normal = normalize( abs( q ) * normal - sign( q ) * ( dH.x * r1 + dH.y * r2 ) ); }');
  };
  m.customProgramCacheKey = () => was + 'fold'; m.needsUpdate = true;
}
/** When the jaw opens wide the cheeks go in and lie on the side teeth. The rigid upper row stood 5 mm outside them there, as if it were pushed out of the mouth: with the opening its sides now give way inwards. Call it before the first picture */
export function sideTeeth(teeth: THREE.Mesh): void {
  const i = teeth.morphTargetDictionary?.mouth_open, g = teeth.geometry, p = g.getAttribute('position'), all = g.morphAttributes.position; if (i === undefined || !all?.[i] || !g.morphTargetsRelative) return;
  const was = all[i], to = new Float32Array(p.count * 3); let wide = 0; for (let k = 0; k < p.count; k++) wide = Math.max(wide, Math.abs(p.getX(k)));
  for (let k = 0; k < p.count; k++) { const x = was.getX(k), y = was.getY(k), z = was.getZ(k), upper = Math.hypot(x, y, z) < 0.0003, s = upper ? THREE.MathUtils.smoothstep(Math.abs(p.getX(k)) / wide, 0.15, 1) : 0; to.set([x - Math.sign(p.getX(k)) * 0.0035 * s, y, z - 0.0105 * s], k * 3); }
  all[i] = new THREE.BufferAttribute(to, 3); g.computeBoundingBox(); g.computeBoundingSphere();
}
