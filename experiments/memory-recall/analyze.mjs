// Summarize results.json: verdict counts per arm, context tokens, per-question matrix.
import fs from 'node:fs';

const { records } = JSON.parse(fs.readFileSync(new URL('./results.json', import.meta.url), 'utf8'));
const arms = ['A', 'B', 'C'];
const verdicts = ['CORRECT', 'PARTIAL', 'WRONG', 'UNKNOWN', 'ERROR'];

const by = new Map();
for (const r of records) {
  if (!by.has(r.id)) by.set(r.id, {});
  by.get(r.id)[r.arm] = r;
}
const ids = [...by.keys()];

console.log('id     ' + arms.map((a) => a.padEnd(9)).join(''));
for (const id of ids) {
  const cell = arms.map((a) => (by.get(id)[a]?.verdict || '-').padEnd(9));
  console.log(id.padEnd(7) + cell.join(''));
}

console.log('\narm  ' + verdicts.map((v) => v.padEnd(9)).join('') + '  correct%  avgCtxTok');
for (const arm of arms) {
  const rs = records.filter((r) => r.arm === arm);
  const counts = verdicts.map((v) => String(rs.filter((r) => r.verdict === v).length).padEnd(9));
  const correct = rs.filter((r) => r.verdict === 'CORRECT').length;
  const avg = Math.round(rs.reduce((s, r) => s + (r.contextTokens || 0), 0) / rs.length);
  console.log(arm.padEnd(5) + counts.join('') + '  ' + String(Math.round((100 * correct) / rs.length)).padStart(6) + '%  ' + avg);
}
