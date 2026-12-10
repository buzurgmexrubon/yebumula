// Memory-recall experiment library: arm A (structured memory), transcript index
// (arm B via SQLite FTS5), and retrieval.
//
// why: decide between "curated short memory" and "full transcript index" by
// measuring answers, not by opinion. The corpus is this project's own history.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const AGENT_REPO = process.env.AGENT_REPO || path.resolve(HERE, '../..');
export const TRANSCRIPTS_DIR =
  process.env.TRANSCRIPTS_DIR ||
  path.join(os.homedir(), '.claude/projects', AGENT_REPO.replaceAll('/', '-'));
// Set EXCLUDE_SESSION to the live session id so the experiment never retrieves
// the very conversation that wrote the questions.
export const EXCLUDE_SESSION = process.env.EXCLUDE_SESSION || '';

function read(p) {
  try {
    return fs.readFileSync(p, 'utf8');
  } catch {
    return '';
  }
}

function qnaHeadings() {
  const text = read(path.join(AGENT_REPO, '.claude/QNA.md'));
  const heads = text.split('\n').filter((l) => l.startsWith('## Q')).slice(-10);
  return heads.join('\n');
}

function gitSnapshot() {
  try {
    const branch = execFileSync('git', ['-C', AGENT_REPO, 'branch', '--show-current'], {
      encoding: 'utf8',
    }).trim();
    const log = execFileSync(
      'git',
      ['-C', AGENT_REPO, 'log', '-5', '--pretty=format:%h %ad %s', '--date=short'],
      { encoding: 'utf8' },
    ).trim();
    return `branch: ${branch}\n${log}`;
  } catch {
    return 'git: unavailable';
  }
}

function externalCorpus() {
  const script =
    process.env.EXTERNAL_SESSION_HOOK ||
    path.resolve(AGENT_REPO, '..', 'AGENT_OTHER/scripts/session-start.sh');
  try {
    const out = execFileSync('bash', [script], {
      input: JSON.stringify({ cwd: AGENT_REPO }),
      encoding: 'utf8',
    });
    const parsed = JSON.parse(out);
    return parsed?.hookSpecificOutput?.additionalContext || '';
  } catch {
    return '';
  }
}

export function buildArmA() {
  const status = read(path.join(AGENT_REPO, '.claude/STATUS.md'));
  const decisions = read(path.join(AGENT_REPO, '.claude/DECISIONS.md'))
    .split('\n')
    .filter((l) => !l.includes('~~'))
    .join('\n');
  const removed = read(path.join(AGENT_REPO, '.claude/REMOVED.md'));
  const rules = read('/Users/buzruk/.claude/CLAUDE.md');

  return [
    '[GLOBAL RULES — user CLAUDE.md]',
    rules,
    '[PROJECT MEMORY — STATUS]',
    status,
    '[PROJECT MEMORY — DECISIONS (active)]',
    decisions,
    '[PROJECT MEMORY — ANSWER LOG INDEX (one line per past question)]',
    qnaHeadings(),
    '[REMOVED]',
    removed,
    '[GIT SNAPSHOT]',
    gitSnapshot(),
    '[EXTERNAL CORPUS]',
    externalCorpus(),
  ].join('\n\n');
}

function blocksToText(content) {
  // Conversation text only: tool calls and tool results are not memory, they are
  // execution noise and would win the ranking on file paths and command names.
  if (typeof content === 'string') return content;
  if (!Array.isArray(content)) return '';
  const parts = [];
  for (const b of content) {
    if (b && b.type === 'text' && typeof b.text === 'string') parts.push(b.text);
  }
  return parts.join('\n');
}

function chunk(text, size = 1300, overlap = 150) {
  const out = [];
  let i = 0;
  while (i < text.length) {
    let end = Math.min(text.length, i + size);
    if (end < text.length) {
      const cut = text.lastIndexOf('\n', end);
      if (cut > i + size * 0.5) end = cut;
    }
    out.push(text.slice(i, end));
    if (end >= text.length) break;
    i = Math.max(end - overlap, i + 1);
  }
  return out;
}

export function buildIndex() {
  const db = new DatabaseSync(':memory:');
  db.exec('PRAGMA journal_mode = MEMORY');
  db.exec(`
    CREATE TABLE meta (id INTEGER PRIMARY KEY, session TEXT, ts TEXT, role TEXT);
    CREATE TABLE chunk (id INTEGER PRIMARY KEY, msg_id INTEGER NOT NULL);
    CREATE VIRTUAL TABLE fts USING fts5(text);
  `);
  const insMeta = db.prepare('INSERT INTO meta (session, ts, role) VALUES (?, ?, ?)');
  const insChunk = db.prepare('INSERT INTO chunk (msg_id) VALUES (?)');
  const insFts = db.prepare('INSERT INTO fts (rowid, text) VALUES (?, ?)');

  const files = fs
    .readdirSync(TRANSCRIPTS_DIR)
    .filter((f) => f.endsWith('.jsonl') && (!EXCLUDE_SESSION || !f.startsWith(EXCLUDE_SESSION)));

  db.exec('BEGIN');
  let messages = 0;
  let chunks = 0;
  for (const file of files) {
    const session = path.basename(file, '.jsonl');
    let raw;
    try {
      raw = fs.readFileSync(path.join(TRANSCRIPTS_DIR, file), 'utf8');
    } catch {
      continue;
    }
    for (const line of raw.split('\n')) {
      if (!line.trim()) continue;
      let obj;
      try {
        obj = JSON.parse(line);
      } catch {
        continue;
      }
      const msg = obj.message;
      if (!msg || (msg.role !== 'user' && msg.role !== 'assistant')) continue;
      const text = blocksToText(msg.content);
      if (!text || text.length < 40) continue;
      messages += 1;
      const { lastInsertRowid } = insMeta.run(session, obj.timestamp || '', msg.role);
      for (const c of chunk(text)) {
        const chunkId = insChunk.run(lastInsertRowid).lastInsertRowid;
        insFts.run(chunkId, c);
        chunks += 1;
      }
    }
  }
  db.exec('COMMIT');
  return { db, files: files.length, messages, chunks };
}

const STOPWORDS = new Set(
  ('va bilan uchun bu shu qanday qaysi nega nima nimani kim qachon qayerda qanaqa bor edi emas ' +
    "yo'q yoq kerak qilib bo'lgan bo'lishi da ga ni dan ning lar ler ham faqat deb keyin oldin " +
    'hozir endi lekin ammo chunki agar ular men siz biz quyidagi barcha har bir narsa ish ' +
    'the a an and or of to in on for with is are was were what why how which who when where ' +
    'does did do be been its it this that from by as at not no should must can could would ' +
    'qanday hali yana juda eng u bu').split(/\s+/),
);

function tokenize(question) {
  const words = question
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s'-]/gu, ' ')
    .split(/\s+/)
    .map((w) => w.replace(/^[-']+|[-']+$/g, ''))
    .filter((w) => w.length >= 3 && !STOPWORDS.has(w));
  return [...new Set(words)].slice(0, 14);
}

export function search(db, question, k = 8) {
  const terms = tokenize(question);
  if (!terms.length) return [];
  const match = terms.map((t) => `"${t.replace(/"/g, '""')}"`).join(' OR ');
  const rows = db
    .prepare(
      `SELECT m.session, m.ts, m.role, f.text AS text
       FROM fts f
       JOIN chunk c ON c.id = f.rowid
       JOIN meta m ON m.id = c.msg_id
       WHERE fts MATCH ? ORDER BY bm25(fts) LIMIT ?`,
    )
    .all(match, k);
  return rows;
}
