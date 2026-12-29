/* What the player chose or found and what later scenes ask for. One small note, kept beside the saved place. */
export interface Story { /** evenings at the radio so far, 0..3 */ evening?: number; /** places held, in the order he chose */ held?: ('mill' | 'station' | 'bridge')[]; lostBattles?: number; /** which joke he told, 0..2 */ joke?: number; /** what horses dream of */ horses?: 'grass' | 'small' | 'free'; /** the red paper from the broken gun lies on the shelf */ scrap?: boolean; /** sent something after the General as he ran */ sentAfter?: boolean; leoCame?: boolean; [more: string]: unknown }
const KEY = 'inch.story'; let s: Story = {}; try { s = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Story; } catch { /* private window */ }
export const story = (): Readonly<Story> => s;
export const keep = (x: Partial<Story>) => { s = { ...s, ...x }; try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window */ } };
