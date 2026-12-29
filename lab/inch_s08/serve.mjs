// the page without hot reload, so that several builders can edit while others play: node lab/inch_s08/serve.mjs PORT
import { createRequire } from 'module'; import path from 'path'; import { pathToFileURL, fileURLToPath } from 'url';
const G = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../game'), R = createRequire(G + '/package.json'); process.chdir(G);
const { createServer } = await import(pathToFileURL(path.join(G, 'node_modules/vite/dist/node/index.js')).href); void R;
const s = await createServer({ root: G, server: { port: +process.argv[2], strictPort: true, hmr: false } }); await s.listen(); console.log('ready', process.argv[2]);
