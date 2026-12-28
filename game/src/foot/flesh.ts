import * as THREE from 'three';
/** Light goes into living skin and comes out again a little further on, red furthest: the edge of a shadow is soft and warm, not cut. And skin is a little moist: a wide faint shine with a narrow one on it. Costs a few sums for each light, so a phone can have it. */
export function flesh(m: THREE.MeshStandardMaterial, depth = 1) {
  const was = m.customProgramCacheKey(); const red = new THREE.Vector3(0.26, 0.09, 0.05).multiplyScalar(depth), old = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    old?.call(m, s, r); s.uniforms.uFlesh = { value: red };
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\nuniform vec3 uFlesh;\nvoid RE_Direct_Flesh( const in IncidentLight L, const in vec3 P, const in vec3 N, const in vec3 V, const in vec3 cN, const in PhysicalMaterial mat, inout ReflectedLight R ) {\n  RE_Direct_Physical( L, P, N, V, cN, mat, R );\n  float d = dot( N, L.direction ); vec3 w = clamp( ( vec3( d ) + uFlesh ) / ( 1. + uFlesh ), 0., 1. ); w *= w * .35 + .65;\n  R.directDiffuse += max( w - vec3( saturate( d ) ), 0. ) * L.color * BRDF_Lambert( mat.diffuseColor );\n  PhysicalMaterial wet = mat; wet.roughness = max( mat.roughness * .62, .2 ); vec3 h = saturate( d ) * L.color; R.directSpecular += h * BRDF_GGX( L.direction, V, N, wet ) * .16;\n}\n#undef RE_Direct\n#define RE_Direct RE_Direct_Flesh');
    s.fragmentShader = s.fragmentShader.replace('RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own )', 'RE_Direct_Flesh( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own )');
  };
  m.customProgramCacheKey = () => was + 'flesh' + depth; m.needsUpdate = true; return m;
}
