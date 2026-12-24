import { DurableObject } from "cloudflare:workers";

const DAY = 86400e3, KEEP = 14 * DAY, MOST = 5000;         // answers; about 3 KB each

/** The writer's memory: answers, under a fingerprint of what was asked (key.js), and how many there were of what each day. It never sees a question or
 *  who asked it. */
export class Ledger extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec("CREATE TABLE IF NOT EXISTS answers (key TEXT PRIMARY KEY, text TEXT NOT NULL, at INTEGER NOT NULL)");
    this.sql.exec("CREATE INDEX IF NOT EXISTS age ON answers (at)");
    this.sql.exec("CREATE TABLE IF NOT EXISTS counts (day TEXT, ask TEXT, what TEXT, n INTEGER NOT NULL, ms INTEGER NOT NULL, PRIMARY KEY (day, ask, what))");
  }

  find(key) {
    return this.sql.exec("SELECT text FROM answers WHERE key = ? AND at > ?", key, Date.now() - KEEP).toArray()[0]?.text ?? null;
  }

  keep(key, text) {
    this.sql.exec("INSERT OR REPLACE INTO answers VALUES (?, ?, ?)", key, text, Date.now());
    this.sql.exec("DELETE FROM answers WHERE at <= ? OR key IN (SELECT key FROM answers ORDER BY at DESC LIMIT -1 OFFSET ?)", Date.now() - KEEP, MOST);
  }

  /** ``what``: written, kept, or why there was no answer (day, busy). */
  note(ask, what, ms = 0) {
    const day = new Date().toISOString().slice(0, 10);
    this.sql.exec("INSERT INTO counts VALUES (?, ?, ?, 1, ?) ON CONFLICT DO UPDATE SET n = n + 1, ms = ms + excluded.ms", day, ask, what, ms);
  }

  /** The last two weeks, newest first: questions, how many of them were answered from what is kept, how many got no answer and why, and seconds per call. */
  days() {
    const out = new Map();
    for (const { day, ask, what, n, ms } of this.sql.exec("SELECT * FROM counts WHERE day > ? ORDER BY day DESC", new Date(Date.now() - KEEP).toISOString().slice(0, 10))) {
      const d = out.get(day) ?? { day, questions: 0, kept: 0, used_up: 0, busy: 0, calls: 0, ms: 0 };
      if (ask === "plan") { d.questions += n; if (what === "kept") d.kept += n; if (what === "day") d.used_up += n; if (what === "busy") d.busy += n; }
      if (what === "written") { d.calls += n; d.ms += ms; }
      out.set(day, d);
    }
    return [...out.values()].map(({ ms, ...d }) => ({ ...d, seconds_per_call: d.calls ? Math.round(ms / d.calls / 100) / 10 : null }));
  }
}
