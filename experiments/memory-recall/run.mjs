// Memory-recall experiment runner.
// Arms: A = structured memory (STATUS/DECISIONS/QNA index + rules + external state);
//       B = retrieval over the full session-transcript archive (FTS5);
//       C = A + B.
// Generation: Haiku 5.5; judging: Sonnet 5.5 (blind to arm).
import fs from 'node:fs';
import Anthropic from '@anthropic-ai/sdk';
import { buildArmA, buildIndex, search } from './lib.mjs';

if (!process.env.ANTHROPIC_API_KEY) {
  console.error('ANTHROPIC_API_KEY missing');
  process.exit(1);
}

const questions = JSON.parse(fs.readFileSync(new URL('./questions.json', import.meta.url), 'utf8'));
const armA = buildArmA();
const { db, files, messages, chunks } = buildIndex();
console.log(`index: ${files} transcripts, ${messages} messages, ${chunks} chunks`);
console.log(`arm A context: ${armA.length} chars (~${Math.round(armA.length / 4)} tokens)`);

const client = new Anthropic();
const GEN_MODEL = 'claude-haiku-5-5';
const JUDGE_MODEL = 'claude-sonnet-5-5';

const GEN_SYSTEM =
  'You are a fresh session of the yebumula agent. Answer the question using ONLY the provided memory context. ' +
  'If the context does not contain the answer, reply exactly: UNKNOWN. Do not guess. ' +
  'Answer in the language of the question, in 2-4 sentences.';

const JUDGE_SYSTEM =
  'You grade a memory-retrieval system. You receive a question, the gold answer, and a candidate answer. ' +
  'Return JSON only: {"verdict":"CORRECT|PARTIAL|WRONG|UNKNOWN","reason":"one sentence"}. ' +
  'CORRECT = every key fact in the gold answer appears in the candidate and nothing contradicts it. ' +
  'PARTIAL = some key facts are missing, nothing contradicted. ' +
  'WRONG = a key fact is contradicted or invented as fact. ' +
  'UNKNOWN = the candidate answered UNKNOWN or said the context lacks the answer. ' +
  'Ignore language and style.';

let spentInput = 0;
const MAX_INPUT = 3_000_000;

async function call(system, user, model, max_tokens) {
  if (spentInput > MAX_INPUT) throw new Error('budget guard: too many input tokens');
  const res = await client.messages.create({
    model,
    max_tokens,
    temperature: 0,
    system,
    messages: [{ role: 'user', content: user }],
  });
  spentInput += res.usage?.input_tokens ?? 0;
  return {
    text: res.content.filter((b) => b.type === 'text').map((b) => b.text).join('\n').trim(),
    inputTokens: res.usage?.input_tokens ?? 0,
    stopReason: res.stop_reason,
  };
}

async function pool(items, n, fn) {
  const out = new Array(items.length);
  let next = 0;
  const workers = Array.from({ length: n }, async () => {
    while (true) {
      const i = next++;
      if (i >= items.length) break;
      out[i] = await fn(items[i], i);
    }
  });
  await Promise.all(workers);
  return out;
}

const tasks = [];
for (const q of questions) {
  const retrieved = search(db, q.question, 8);
  const ctxB = retrieved
    .map((r) => `[${(r.ts || '').slice(0, 16)} ${r.role}] ${r.text}`)
    .join('\n\n');
  tasks.push({ q, arm: 'A', ctx: armA });
  tasks.push({ q, arm: 'B', ctx: ctxB });
  tasks.push({ q, arm: 'C', ctx: `${armA}\n\n[ARCHIVE RETRIEVAL]\n${ctxB}` });
}

console.log(`running ${tasks.length} generations + judgings...`);
let done = 0;
const records = await pool(tasks, 4, async ({ q, arm, ctx }) => {
  const prompt = `MEMORY CONTEXT:\n${ctx}\n\nQUESTION: ${q.question}`;
  let answer;
  try {
    answer = await call(GEN_SYSTEM, prompt, GEN_MODEL, 1500);
    // Adaptive thinking shares max_tokens; a truncated answer is retried once.
    if (answer.stopReason === 'max_tokens' && answer.text.length < 80) {
      answer = await call(GEN_SYSTEM, prompt, GEN_MODEL, 3000);
    }
  } catch (e) {
    answer = { text: `ERROR: ${e.message}`, inputTokens: 0 };
  }
  let verdict = { verdict: 'ERROR', reason: answer.text.slice(0, 120) };
  const judgePrompt = `QUESTION: ${q.question}\n\nGOLD ANSWER: ${q.gold}\n\nCANDIDATE ANSWER: ${answer.text}`;
  try {
    let judged = await call(JUDGE_SYSTEM, judgePrompt, JUDGE_MODEL, 900);
    let m = judged.text.match(/\{[\s\S]*\}/);
    if (!m) {
      judged = await call(
        JUDGE_SYSTEM,
        `${judgePrompt}\n\nReturn ONLY the JSON object, no prose.`,
        JUDGE_MODEL,
        1500,
      );
      m = judged.text.match(/\{[\s\S]*\}/);
    }
    if (m) verdict = JSON.parse(m[0]);
    else verdict = { verdict: 'ERROR', reason: `judge no JSON (stop=${judged.stopReason})` };
  } catch (e) {
    verdict = { verdict: 'ERROR', reason: e.message };
  }
  done += 1;
  if (done % 15 === 0) console.log(`  ${done}/${tasks.length}`);
  return {
    id: q.id,
    arm,
    question: q.question,
    gold: q.gold,
    answer: answer.text,
    contextTokens: answer.inputTokens,
    verdict: verdict.verdict,
    reason: verdict.reason,
  };
});

const out = { generatedAt: new Date().toISOString(), model: GEN_MODEL, judge: JUDGE_MODEL, records };
fs.writeFileSync(new URL('./results.json', import.meta.url), JSON.stringify(out, null, 2));
console.log(`wrote results.json; total judge+gen input tokens: ${spentInput}`);
