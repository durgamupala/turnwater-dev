// The one place a fight's recorder is kept, so the end card can turn it into an Echo (shell.ts).
import type { Arena } from './arena';
import { Recorder } from './echoes';
export const current: { rec: Recorder | null } = { rec: null };
export function recorded<T extends Arena>(arena: T): T { current.rec = new Recorder().watch(arena); return arena; }
