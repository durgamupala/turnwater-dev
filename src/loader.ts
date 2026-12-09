import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

// One loader for every model: the glbs in public/models are meshopt-compressed (tools/art/pack.sh).
const shared = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
export const gltf = () => shared;
export const asset = (p: string) => import.meta.env.BASE_URL + p;
