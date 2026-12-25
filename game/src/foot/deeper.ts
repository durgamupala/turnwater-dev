/** Houses, road and small things in real depth (tools/game/walkstreet/deep.py, files in public/street_deep). ON = what a player gets without asking; ?deep and ?deepfar show the two rows one by one while it is off, ?flat shows the old street once it is on. */
const ON = false, q = new URLSearchParams(location.search), flat = q.has('flat');
export const DEEP = { near: !flat && (ON || q.has('deep')), far: !flat && (ON || q.has('deepfar')) };
