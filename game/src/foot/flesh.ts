import * as THREE from 'three';
/** Light goes into living skin and comes out again a little further on, red furthest: the edge of a shadow is soft and warm, not cut. And skin is a little moist: a wide faint shine with a narrow one on it. Costs a few sums for each light, so a phone can have it. */
export function flesh(m: THREE.MeshStandardMaterial, depth = 1) {
  const was = m.customProgramCacheKey(); const red = new THREE.Vector3(0.26, 0.09, 0.05).multiplyScalar(depth), old = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    old?.call(m, s, r); s.uniforms.uFlesh = { value: red };
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\nuniform vec3 uFlesh;\nvoid RE_Direct_Flesh( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 cN, const in PhysicalMaterial mat, inout ReflectedLight R ) {\n  RE_Direct_Physical( L, P, N, V, cN, mat, R );\n  float d = dot( N, L.direction ); vec3 w = clamp( ( vec3( d ) + uFlesh ) / ( 1. + uFlesh ), 0., 1. ); w *= w * .35 + .65;\n  R.directDiffuse += max( w - vec3( saturate( d ) ), 0. ) * L.color * BRDF_Lambert( mat.diffuseColor );\n  PhysicalMaterial wet = mat; wet.roughness = max( mat.roughness * .62, .2 ); vec3 h = saturate( d ) * L.color; R.directSpecular += h * BRDF_GGX( L.direction, V, N, wet ) * .09;\n}\n#undef RE_Direct\n#define RE_Direct RE_Direct_Flesh');
    s.fragmentShader = s.fragmentShader.replace('RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own )', 'RE_Direct_Flesh( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own )');
    // the wall of the open mouth (dark red in the picture) gets no light of the room to mirror, or it turns grey and purple
    s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', '#include <aomap_fragment>\n{ float wall = step( diffuseColor.r, .14 ) * step( diffuseColor.g * 3.4, diffuseColor.r ); reflectedLight.indirectDiffuse *= 1. - .75 * wall; reflectedLight.directDiffuse *= 1. - .6 * wall; reflectedLight.indirectSpecular *= 1. - .95 * wall; reflectedLight.directSpecular *= 1. - .9 * wall; }');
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
