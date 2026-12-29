import type * as THREE from 'three';
import type { Look } from './figure';
import * as things from './things';
/* Who is in Oven Street in S2, what they wear. The bodies are stand-ins until the real people are ready; nobody wears the same as somebody else. */
export const CAST: Record<string, { look: Look }> = {};
/** the things people hold in their pieces, by the first word of their name */
export async function thing(id: string): Promise<THREE.Object3D> { const k = id.split('_')[0]; if (k === 'loaf' || k === 'ladder') return (things as unknown as Record<string, (id: string) => THREE.Object3D>)[k + '0'](id); if (k === 'rifle') return (await import('../moves/things')).makeRifle(); const f = (things as unknown as Record<string, (id: string) => THREE.Object3D>)[k]; if (!f) throw new Error('no thing ' + id); return f(id); }
