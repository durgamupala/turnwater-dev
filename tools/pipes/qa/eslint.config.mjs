// Small, self-contained eslint config for the pipeline .mjs tools (lint_more.py M2). No plugins or packages needed:
// only rules that catch real bugs in short node scripts. Errors fail lint_pipes; warnings are listed.
const node = Object.fromEntries(['process', 'console', 'Buffer', 'URL', 'URLSearchParams', 'TextEncoder', 'TextDecoder',
  'setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'setImmediate', 'queueMicrotask', 'structuredClone',
  'fetch', 'AbortController', 'performance', 'globalThis', 'WebAssembly', 'atob', 'btoa'].map((k) => [k, 'readonly']));
export default [{
  files: ['**/*.mjs', '**/*.js'],
  languageOptions: { ecmaVersion: 'latest', sourceType: 'module', globals: node },
  linterOptions: { reportUnusedDisableDirectives: 'off' },
  rules: {
    'no-undef': 'error', 'no-unreachable': 'error', 'no-dupe-keys': 'error', 'no-dupe-args': 'error', 'no-const-assign': 'error',
    'no-self-assign': 'error', 'no-unsafe-finally': 'error', 'no-unsafe-negation': 'error', 'use-isnan': 'error',
    'valid-typeof': 'error', 'no-redeclare': 'error', 'no-import-assign': 'error', 'no-func-assign': 'error',
    'no-dupe-else-if': 'error', 'no-duplicate-case': 'error', 'no-compare-neg-zero': 'error', 'no-loss-of-precision': 'error',
    'no-cond-assign': ['error', 'except-parens'], 'no-fallthrough': 'warn', 'no-unused-vars': ['warn', { args: 'none' }],
    'no-constant-condition': ['warn', { checkLoops: false }], 'no-empty': ['warn', { allowEmptyCatch: true }],
  },
}];
