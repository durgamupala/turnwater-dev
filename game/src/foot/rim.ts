import * as THREE from 'three';
/** Where a fold of cloth turns away from the eye, single points of its far side win over the near one along the edge. They are lit from the wrong side: rows of tiny light and dark dots on skirt, straps and sleeves, as if one saw through. A side counts as the far one only when it clearly looks away */
export function edges(m: THREE.Material) { if (m.userData.edges || !(m as THREE.MeshStandardMaterial).isMeshStandardMaterial) return; m.userData.edges = true; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m); m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
if (!gl_FrontFacing && dot(normalize(vNormal), normalize(vViewPosition)) > -.3) { normal = nonPerturbedNormal = normalize(vNormal); faceDirection = 1.;
#ifdef USE_NORMALMAP_TANGENTSPACE
tbn[0] = -tbn[0]; tbn[1] = -tbn[1]; tbn[2] = normal;
#endif
}
#endif`); }; m.customProgramCacheKey = () => key() + 'edges'; m.needsUpdate = true; }
