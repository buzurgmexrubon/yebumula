// Deterministic context sizes per arm (usage.input_tokens from this proxy is not reliable).
import fs from 'node:fs';
import { buildArmA, buildIndex, search } from './lib.mjs';

const questions = JSON.parse(fs.readFileSync(new URL('./questions.json', import.meta.url), 'utf8'));
const { db } = buildIndex();
const a = buildArmA();
let bChars = 0;
for (const q of questions) {
  const rows = search(db, q.question, 8);
  bChars += rows.map((r) => r.text).join('\n\n').length;
}
const b = bChars / questions.length;
console.log(`A: ${a.length} chars (~${Math.round(a.length / 4)} tokens)`);
console.log(`B: ${Math.round(b)} chars avg (~${Math.round(b / 4)} tokens)`);
console.log(`C: ${Math.round(a.length + b)} chars avg (~${Math.round((a.length + b) / 4)} tokens)`);
