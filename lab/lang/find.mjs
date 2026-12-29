/* All words a player could read in the walkable street: every string in the code foot.html loads that looks like words. node lab/lang/find.mjs (from game/) */
import ts from 'typescript'; import fs from 'node:fs'; import path from 'node:path';
const seen = new Set(), todo = ['src/foot/walk.ts'], out = [];
const res = (from, s) => { if (!s.startsWith('.')) return; const p = path.join(path.dirname(from), s.replace(/\?.*$/, '')); for (const e of ['', '.ts', '/index.ts']) if (fs.existsSync(p + e) && fs.statSync(p + e).isFile() && /\.ts$/.test(p + e)) return p + e; };
while (todo.length) { const f = todo.pop(); if (seen.has(f)) continue; seen.add(f); const src = ts.createSourceFile(f, fs.readFileSync(f, 'utf8'), ts.ScriptTarget.Latest, true);
  const go = (n) => { if ((ts.isImportDeclaration(n) || ts.isExportDeclaration(n)) && n.moduleSpecifier) { if (!n.importClause?.isTypeOnly) { const r = res(f, n.moduleSpecifier.text); if (r) todo.push(r); } return; }
    if (ts.isCallExpression(n) && n.expression.kind === ts.SyntaxKind.ImportKeyword) { const r = res(f, n.arguments[0]?.text ?? ''); if (r) todo.push(r); }
    const t = ts.isStringLiteralLike(n) ? n.text : ts.isTemplateExpression(n) ? n.head.text + n.templateSpans.map((s) => '${}' + s.literal.text).join('') : null;
    if (t !== null && t.length < 4000 && /(^|[^\w.#-])[A-Z][a-z\u2019']+|[A-Z]{2,}/.test(t) && !/[{};]\s*[\w-]+\s*[:=]|^\w+\.\w+$|gl_|vec[234]|THREE|error|precision/.test(t) && !(ts.isPropertyAccessExpression(n.parent)) && !ts.isLiteralTypeNode(n.parent)) out.push([f, src.getLineAndCharacterOfPosition(n.pos).line + 1, t]);
    ts.forEachChild(n, go); }; go(src); }
for (const [f, l, t] of out) console.log(`${f}:${l}\t${t.replace(/\n/g, '\\n').slice(0, 300)}`);
