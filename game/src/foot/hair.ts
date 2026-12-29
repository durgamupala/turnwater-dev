import * as THREE from 'three';
/* Hair in the light. A smooth painted head shines like a shell: seen flat against the sun its whole edge goes white. Hair is thin round threads: the shine runs across them in a soft band, and at the outline a little warm light comes through instead of a hard rim. */
const PARS = /* glsl */`
  float gHair = 0.0; vec3 gThread = vec3( 0.0 );
  void RE_Direct_Hair( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
    if ( gHair < 0.999 ) { ReflectedLight own = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) ); RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, own ); reflectedLight.directDiffuse += own.directDiffuse * ( 1.0 - gHair ); reflectedLight.directSpecular += own.directSpecular * ( 1.0 - gHair ); }
    if ( gHair > 0.001 ) {
      float nl = dot( geometryNormal, directLight.direction ), lit = saturate( nl * 0.8 + 0.2 ), th = dot( gThread, normalize( directLight.direction + geometryViewDir ) ), s = sqrt( max( 0.0, 1.0 - th * th ) ), has = step( 0.5, dot( gThread, gThread ) );
      float through = pow( saturate( - dot( directLight.direction, geometryViewDir ) ), 6.0 ) * pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 3.0 );
      vec3 c = material.diffuseColor;
      reflectedLight.directDiffuse += gHair * directLight.color * c * RECIPROCAL_PI * ( lit * lit + 2.5 * through );
      reflectedLight.directSpecular += gHair * directLight.color * lit * saturate( nl * 3.0 + 0.3 ) * has * ( 0.030 * pow( s, 90.0 ) + ( c * 1.1 + 0.004 ) * pow( s, 14.0 ) );
    }
  }
  #undef RE_Direct
  #define RE_Direct RE_Direct_Hair
`;
/** `how`: 'threads' for locks whose picture runs along the hair from top to bottom; 'scalp' for a head with the hair painted on: only where the picture is as dark as hair */
export function hairLight(m: THREE.MeshStandardMaterial, how: 'threads' | 'scalp') {
  if (m.userData.hairLight) return; m.userData.hairLight = true; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => { was(s, r); if (how === 'threads') { s.vertexShader = 'attribute vec3 thread; varying vec3 vThread;\n' + s.vertexShader.replace('#include <defaultnormal_vertex>', `#include <defaultnormal_vertex>
    { vec3 t = thread;
    #ifdef USE_SKINNING
      t = ( skinMatrix * vec4( t, 0.0 ) ).xyz;
    #endif
      vThread = normalize( normalMatrix * t + 1e-9 ); }`); s.fragmentShader = 'varying vec3 vThread;\n' + s.fragmentShader; }
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + PARS).replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
    ${how === 'scalp' ? 'gHair = 1.0 - smoothstep( 0.012, 0.030, dot( diffuseColor.rgb, vec3( 0.3333 ) ) );' : `gHair = 1.0;
    gThread = normalize( vThread + normal * ( 0.10 + 0.16 * clamp( dot( diffuseColor.rgb, vec3( 40.0 ) ) - 1.0, -1.0, 1.0 ) ) );`}
    material.roughness = mix( material.roughness, 0.85, gHair ); material.specularColor *= 1.0 - 0.75 * gHair; material.specularF90 *= 1.0 - 0.95 * gHair;`); };
  m.customProgramCacheKey = () => key + 'hair-' + how; m.needsUpdate = true;
}
/** which way the hairs run at every point: where the picture runs down */
function threads(g: THREE.BufferGeometry) {
  if (g.getAttribute('thread')) return; const p = g.getAttribute('position'), u = g.getAttribute('uv'), ix = g.index!, T = new Float32Array(p.count * 3), P = [0, 1, 2].map(() => new THREE.Vector3()), U = [0, 1, 2].map(() => new THREE.Vector2()), t = new THREE.Vector3();
  for (let i = 0; i < ix.count; i += 3) { const k = [0, 1, 2].map((j) => ix.getX(i + j)); k.forEach((q, j) => { P[j].fromBufferAttribute(p, q); U[j].fromBufferAttribute(u as THREE.BufferAttribute, q); }); const a = P[1].sub(P[0]), b = P[2].sub(P[0]), c = U[1].sub(U[0]), d = U[2].sub(U[0]), det = c.x * d.y - d.x * c.y; t.copy(b).multiplyScalar(c.x).addScaledVector(a, -d.x).multiplyScalar(Math.sign(det)); for (const q of k) { T[q * 3] += t.x; T[q * 3 + 1] += t.y; T[q * 3 + 2] += t.z; } }
  for (let i = 0; i < p.count; i++) { t.fromArray(T, i * 3).normalize().toArray(T, i * 3); } g.setAttribute('thread', new THREE.BufferAttribute(T, 3));
}
/** every hair and painted head below `root` */
export function hairOn(root: THREE.Object3D) { root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; for (const a of [m.material].flat() as THREE.MeshStandardMaterial[]) if (/hair/.test(m.name)) { threads(m.geometry); hairLight(a, 'threads'); a.alphaToCoverage = true; a.alphaTest = Math.min(a.alphaTest || 0.4, 0.4); a.side = THREE.DoubleSide; } else if (/head/.test(m.name)) hairLight(a, 'scalp'); }); }
