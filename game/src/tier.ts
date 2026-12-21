import { settings } from './ui/settings';

// Desktop 4K tier ("ultra"): laptops and desktops with a real GPU get native pixel density up to a 4K frame, 4096
// shadow maps over a longer reach, full-resolution SSAO with more samples, denser and further vegetation, LOD0 held
// twice as far and 16x texture filtering. Phones (coarse pointer) NEVER take this tier: every phone value is unchanged.
//   auto:  on when the pointer is fine (mouse/trackpad) and WebGL reports a hardware GPU (not SwiftShader/llvmpipe)
//   Settings > Graphics > Ultra (4K) forces it on (desktop only); Low/Medium/High turn it off
//   ?tier=ultra | ?tier=base override both (captures: headless Chromium has only a software GPU)
const coarse = () => typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;

function hardwareGpu(): boolean {
  try {
    const c = document.createElement('canvas'); const gl = c.getContext('webgl2');
    if (!gl) return false;
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const name = String(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER));
    const big = (gl.getParameter(gl.MAX_TEXTURE_SIZE) as number) >= 8192;
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    // older Intel HD/UHD laptop graphics stay on the desktop tier (Settings > Ultra still forces it); Iris Xe, Arc,
    // Apple, AMD, NVIDIA take it automatically
    return big && !/swiftshader|llvmpipe|softpipe|software|basic render|intel\(r\) u?hd graphics|intel.*\bu?hd\b/i.test(name);
  } catch { return false; }
}

let cached: boolean | null = null;
export function ultra(): boolean {
  if (cached !== null) return cached;
  const force = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('tier') : null;
  if (force === 'ultra') return (cached = true);
  if (force === 'base' || coarse()) return (cached = false);
  const g = settings().graphics;
  if (g === 'ultra') return (cached = true);
  if (g !== 'auto') return (cached = false);
  return (cached = hardwareGpu());
}

// pixel ratio: the screen's own density, capped so the frame stays within 3840x2160 pixels (a 4K panel at any
// scaling renders 1:1; a 1440p/1600p laptop at 2x renders native; nothing upscales past 4K)
export function ultraDpr(w = innerWidth, h = innerHeight): number {
  return Math.max(1, Math.min(devicePixelRatio, Math.sqrt((3840 * 2160) / Math.max(1, w * h))));
}

// vegetation density/reach (views' ?q default): desktop 1, phones 0.35
export const ULTRA_Q = 1.5;
// texture filtering: phones/desktop keep the value each loader asked for, ultra asks the GPU for its maximum (clamped by three)
export const aniso = (n: number) => (ultra() ? 16 : n);
// LOD switch distances and near full-mesh radii are multiplied by this
export const lodScale = () => (ultra() ? 2 : 1);
