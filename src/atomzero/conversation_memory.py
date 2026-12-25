"""Typed, source-aware conversation memory for the Atom Zero agent.

The raw transcript is append-only. On top of it, the module keeps typed
records (task / constraint / decision / preference / fact) with explicit state
transitions, provenance and a small FTS5 index. ``context()`` compiles only the
records relevant to the current request.

Design rules:
- no deletion: terminal states keep ``valid_to`` and a transition history;
- user, agent and tool statements are different sources;
- categories are a closed set; free-form tags are allowed;
- only deterministic transitions; semantic matching chooses the candidate.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    source TEXT NOT NULL,
    role TEXT NOT NULL,
    text TEXT NOT NULL,
    hash TEXT NOT NULL,
    meta TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS records (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    type TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    state TEXT NOT NULL,
    confidence REAL NOT NULL DEFAULT 0.5,
    source_event TEXT,
    supersedes TEXT,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    evidence TEXT NOT NULL DEFAULT '[]',
    tags TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS transitions (
    id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    from_state TEXT NOT NULL,
    to_state TEXT NOT NULL,
    event_id TEXT,
    ts TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS edges (
    src TEXT NOT NULL,
    dst TEXT NOT NULL,
    kind TEXT NOT NULL,
    weight REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (src, dst, kind)
);
CREATE TABLE IF NOT EXISTS clusters (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    name TEXT NOT NULL,
    summary TEXT NOT NULL,
    confidence REAL NOT NULL DEFAULT 0.5,
    source TEXT NOT NULL DEFAULT 'extractive',
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    tags TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS cluster_members (
    cluster_id TEXT NOT NULL,
    record_id TEXT NOT NULL,
    weight REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (cluster_id, record_id)
);
CREATE VIRTUAL TABLE IF NOT EXISTS records_fts USING fts5(
    record_id UNINDEXED, key, value, tags
);
CREATE VIRTUAL TABLE IF NOT EXISTS clusters_fts USING fts5(
    cluster_id UNINDEXED, name, summary, tags
);
CREATE INDEX IF NOT EXISTS records_session ON records(session_id);
CREATE INDEX IF NOT EXISTS events_session ON events(session_id);
CREATE INDEX IF NOT EXISTS clusters_session ON clusters(session_id);
"""

ARCHIVE_SCHEMA = """
CREATE TABLE IF NOT EXISTS archive_entries (
    session_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    ref TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    kind TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    line_count INTEGER NOT NULL,
    chars INTEGER NOT NULL,
    text TEXT NOT NULL,
    event_id TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (session_id, ordinal)
);
CREATE INDEX IF NOT EXISTS archive_session ON archive_entries(session_id);
CREATE INDEX IF NOT EXISTS archive_hash ON archive_entries(content_hash);
CREATE INDEX IF NOT EXISTS archive_event ON archive_entries(event_id);
"""

# Opt-in V2 archive line index. Created only when memory_engine AND archive_v2
# are both enabled; default-off and V1 databases never see these objects.
ARCHIVE_V2_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS archive_lines_fts USING fts5(
    session_id UNINDEXED,
    ordinal UNINDEXED,
    line_no UNINDEXED,
    ref UNINDEXED,
    kind UNINDEXED,
    line,
    tokenize='unicode61'
);
"""

TERMINAL = {
    "task": {"done", "cancelled"},
    "constraint": {"superseded", "revoked"},
    "decision": {"superseded"},
    "preference": {"superseded"},
    "fact": {"superseded"},
}

ALLOWED = {
    "task": {
        "open": {"in_progress", "done", "blocked", "cancelled"},
        "in_progress": {"done", "blocked", "cancelled"},
        "blocked": {"in_progress", "cancelled", "done"},
        "done": set(),
        "cancelled": set(),
    },
    "constraint": {
        "active": {"superseded", "revoked"},
        "superseded": set(),
        "revoked": set(),
    },
    "decision": {
        "active": {"superseded"},
        "superseded": set(),
    },
    "preference": {
        "active": {"superseded"},
        "superseded": set(),
    },
    "fact": {
        "active": {"superseded"},
        "superseded": set(),
    },
}

CONSTRAINT_RE = re.compile(
    r"(?i)\b(asla|sakın|yapma|etme|kullanma|açma|ölçme|yayınlama|"
    r"çalıştırma|gönderme|silme|dokunma|bitmeden|"
    r"never|don't|do not|must not|avoid|without|no paid|always|must)\b")
TASK_RE = re.compile(
    r"(?i)\b(yap|çalıştır|başlat|bitir|gönder|yükle|dene|kontrol et|"
    r"todo|task|next|run|start|finish|send|upload|check|eval)\b")
DECISION_RE = re.compile(
    r"(?i)\b(karar|yapacağız|kullanacağız|seç|kararlaştır|"
    r"decided|we will|we'll|let's|i will|i'll|choose)\b")
PREF_RE = re.compile(
    r"(?i)\b(tercih|istiyorum|seviyorum|prefer|want|like|would rather)\b")
CANCEL_RE = re.compile(
    r"(?i)\b(iptal|vazgeç|gerek yok|artık gerek yok|dur|"
    r"cancel|stop|don't do|no longer)\b")
RULE_LEAD_RE = re.compile(
    r"(?i)^\s*(?:please\s+|lütfen\s+)?"
    r"(asla|sakın|never|always|must|do not|don't)\b")
PERMIT_RE = re.compile(
    r"(?i)\b(artık .*(yapabilirsin|yayınlayabilirsin|serbest|tamam)|"
    r"you (can|may) now|go ahead|allowed now)\b")
STATUS_RE = re.compile(
    r"(?i)\b(bitti|tamamlandı|çalışıyor|yüklendi|geçti|"
    r"done|finished|running|uploaded|passed|failed)\b")
WORD_RE = re.compile(r"[a-z0-9çğıöşü_]+")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _tokens(text: str) -> list[str]:
    from atomzero.morphology import turkish_lower
    return WORD_RE.findall(turkish_lower(str(text or "")))


def _stems(text: str) -> set[str]:
    return {tok[:5] for tok in _tokens(text) if len(tok) >= 4}


def _key(text: str, limit: int = 8) -> str:
    return " ".join(_tokens(text)[:limit])


class ConversationMemory:
    def __init__(self, path: str | Path = ":memory:", classifier=None,
                 neural_embedder=None, memory_engine: bool = False,
                 archive_v2: bool = False):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.classifier = classifier
        self.neural_embedder = neural_embedder
        self.memory_engine = bool(memory_engine)
        self.archive_v2 = bool(self.memory_engine and archive_v2)
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        if self.memory_engine:
            self.db.executescript(ARCHIVE_SCHEMA)
        if self.archive_v2:
            self.db.executescript(ARCHIVE_V2_SCHEMA)
        self.db.commit()
        if self.memory_engine:
            self._backfill_archive()
        if self.archive_v2:
            self._backfill_archive_lines()

    def set_neural_embedder(self, embedder) -> None:
        """Install an embedder exposing ``embed(list[str]) -> tensor``."""
        self.neural_embedder = embedder

    def set_classifier(self, classifier) -> None:
        """Install an optional tag proposer: ``callable(text) -> list[str]``."""
        self.classifier = classifier

    def close(self) -> None:
        self.db.close()

    # ---------------------------------------------------------------- archive
    @staticmethod
    def _archive_ref(text: str) -> str:
        digest = hashlib.sha256(str(text).encode("utf-8")).hexdigest()
        return "arch-" + digest[:12]

    def _next_archive_ordinal(self, session_id: str) -> int:
        row = self.db.execute(
            "SELECT COALESCE(MAX(ordinal), 0) FROM archive_entries"
            " WHERE session_id=?", (session_id,)).fetchone()
        return int(row[0]) + 1

    def _insert_archive_entry(self, session_id: str, ordinal: int, role: str,
                              text: str, source: str, event_id: str,
                              label: str = "") -> str:
        text = str(text)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        ref = "arch-" + digest[:12]
        kind = str(role or "")
        stored_label = str(label or source or kind)
        line_count = len(text.splitlines())
        self.db.execute(
            "INSERT INTO archive_entries(session_id, ordinal, ref,"
            " content_hash, kind, label, line_count, chars, text, event_id)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (session_id, int(ordinal), ref, digest, kind, stored_label,
             line_count, len(text), text, str(event_id or "")))
        if self.archive_v2:
            self._index_archive_lines(
                session_id, int(ordinal), ref, kind, text)
        return ref

    def _index_archive_lines(self, session_id: str, ordinal: int, ref: str,
                             kind: str, text: str) -> None:
        if not self.archive_v2:
            return
        for line_no, line in enumerate(str(text).splitlines(), 1):
            self.db.execute(
                "INSERT INTO archive_lines_fts(session_id, ordinal, line_no,"
                " ref, kind, line) VALUES (?,?,?,?,?,?)",
                (session_id, int(ordinal), int(line_no), str(ref),
                 str(kind), str(line)))

    def _backfill_archive_lines(self) -> None:
        """Build the V2 line index for pre-existing archive entries once."""
        if not self.archive_v2:
            return
        indexed: set[tuple[str, int]] = set()
        for row in self.db.execute(
                "SELECT DISTINCT session_id, ordinal FROM archive_lines_fts"):
            indexed.add((str(row[0]), int(row[1])))
        inserted = False
        rows = self.db.execute(
            "SELECT session_id, ordinal, ref, kind, text"
            " FROM archive_entries ORDER BY session_id ASC, ordinal ASC"
        ).fetchall()
        for row in rows:
            key = (str(row["session_id"]), int(row["ordinal"]))
            if key in indexed:
                continue
            lines = str(row["text"]).splitlines()
            if not lines:
                continue
            self._index_archive_lines(
                key[0], key[1], row["ref"], row["kind"], row["text"])
            indexed.add(key)
            inserted = True
        if inserted:
            self.db.commit()

    def _backfill_archive(self) -> None:
        """Archive pre-existing events once when the engine is enabled."""
        archived = {
            row[0] for row in self.db.execute(
                "SELECT event_id FROM archive_entries WHERE event_id != ''"
            ).fetchall()
        }
        next_ordinal: dict[str, int] = {}
        for row in self.db.execute(
                "SELECT session_id, MAX(ordinal) AS max_ordinal"
                " FROM archive_entries GROUP BY session_id").fetchall():
            next_ordinal[row["session_id"]] = int(row["max_ordinal"] or 0) + 1
        inserted = False
        for event in self.db.execute(
                "SELECT * FROM events ORDER BY rowid ASC").fetchall():
            event_id = str(event["id"])
            if event_id in archived:
                continue
            session_id = str(event["session_id"])
            ordinal = next_ordinal.get(session_id, 1)
            next_ordinal[session_id] = ordinal + 1
            self._insert_archive_entry(
                session_id, ordinal, event["role"], event["text"],
                event["source"], event_id)
            archived.add(event_id)
            inserted = True
        if inserted:
            self.db.commit()

    def archive_entries(self, session_id: str | None = None) -> list[dict]:
        """Deterministic view of archived messages/tool outputs."""
        if not self.memory_engine:
            return []
        if session_id is None:
            rows = self.db.execute(
                "SELECT * FROM archive_entries"
                " ORDER BY session_id ASC, ordinal ASC").fetchall()
        else:
            rows = self.db.execute(
                "SELECT * FROM archive_entries WHERE session_id=?"
                " ORDER BY ordinal ASC", (session_id,)).fetchall()
        return [dict(row) for row in rows]

    def _archive_rows(self, session_id: str, *, tool_only: bool = False
                      ) -> list[dict]:
        if not self.memory_engine:
            return []
        sql = "SELECT * FROM archive_entries WHERE session_id=?"
        if tool_only:
            sql += " AND kind='tool'"
        sql += " ORDER BY ordinal ASC"
        return [dict(row) for row in self.db.execute(
            sql, (session_id,)).fetchall()]

    @staticmethod
    def _archive_note(entry: dict) -> str:
        label = str(entry.get("label") or entry.get("kind") or "archive")
        return (f"- [archive:{entry['ref']}] {label} "
                f"{entry['line_count']} lines {entry['chars']} chars")

    @staticmethod
    def _fts_query(query: str) -> str:
        """Sanitize query tokens into a safe, parameterized FTS5 OR query."""
        tokens: list[str] = []
        for token in _tokens(str(query or "")):
            if token and token not in tokens:
                tokens.append(token)
        return " OR ".join('"' + token.replace('"', '""') + '"'
                           for token in tokens)

    def _best_archive_line_fts(self, session_id: str, query: str, *,
                               kinds: tuple[str, ...] | None = None):
        if not self.archive_v2:
            return None
        match = self._fts_query(query)
        if not match:
            return None
        sql = (
            "SELECT archive_lines_fts.ordinal AS ordinal,"
            " archive_lines_fts.line_no AS line_no,"
            " archive_lines_fts.ref AS ref,"
            " archive_lines_fts.kind AS kind,"
            " archive_entries.text AS text"
            " FROM archive_lines_fts"
            " JOIN archive_entries"
            " ON archive_entries.session_id = archive_lines_fts.session_id"
            " AND archive_entries.ordinal = archive_lines_fts.ordinal"
            " WHERE archive_lines_fts MATCH ?"
            " AND archive_lines_fts.session_id = ?")
        params: list = [match, session_id]
        if kinds:
            sql += (" AND archive_lines_fts.kind IN (%s)"
                    % ",".join("?" * len(kinds)))
            params.extend(kinds)
        sql += (
            " ORDER BY bm25(archive_lines_fts) ASC,"
            " archive_lines_fts.ordinal ASC,"
            " archive_lines_fts.line_no ASC LIMIT 1")
        try:
            row = self.db.execute(sql, params).fetchone()
        except sqlite3.Error:
            return None
        if row is None:
            return None
        entry = {
            "session_id": session_id,
            "ordinal": int(row["ordinal"]),
            "ref": str(row["ref"]),
            "kind": str(row["kind"]),
            "text": str(row["text"]),
        }
        lines = str(row["text"]).splitlines()
        if not lines:
            return None
        line_index = max(0, min(len(lines) - 1, int(row["line_no"]) - 1))
        return entry, lines, line_index

    def _message_note_candidates(self, session_id: str, query: str,
                                 limit: int = 2) -> list[dict]:
        """Deterministic message archive notes for a query (archive_v2 only)."""
        if not self.archive_v2:
            return []
        tokens = list(dict.fromkeys(_tokens(str(query or ""))))
        if len(tokens) < 2:
            return []
        match = self._fts_query(query)
        if not match:
            return []
        token_set = set(tokens)
        sql = (
            "SELECT archive_lines_fts.ordinal AS ordinal,"
            " archive_lines_fts.ref AS ref,"
            " archive_lines_fts.kind AS kind,"
            " archive_lines_fts.line AS line,"
            " archive_entries.text AS text"
            " FROM archive_lines_fts"
            " JOIN archive_entries"
            " ON archive_entries.session_id = archive_lines_fts.session_id"
            " AND archive_entries.ordinal = archive_lines_fts.ordinal"
            " WHERE archive_lines_fts MATCH ?"
            " AND archive_lines_fts.session_id = ?"
            " AND archive_lines_fts.kind IN"
            " ('user','assistant','system','message')"
            " ORDER BY bm25(archive_lines_fts) ASC,"
            " archive_lines_fts.ordinal ASC,"
            " archive_lines_fts.line_no ASC")
        try:
            rows = self.db.execute(sql, [match, session_id]).fetchall()
        except sqlite3.Error:
            return []
        seen: set[int] = set()
        out: list[dict] = []
        for row in rows:
            ordinal = int(row["ordinal"])
            if ordinal in seen:
                continue
            line = str(row["line"])
            matched = len(token_set & set(_tokens(line)))
            if matched < 2:
                continue
            if not line.strip():
                continue
            seen.add(ordinal)
            out.append({
                "ordinal": ordinal,
                "ref": str(row["ref"]),
                "kind": str(row["kind"]),
                "line": line,
                "text": str(row["text"]),
            })
            if len(out) >= limit:
                break
        out.sort(key=lambda item: (item["ordinal"], item["ref"]))
        return out

    @staticmethod
    def _message_archive_note(entry: dict) -> str:
        kind = str(entry.get("kind") or "message")
        line = str(entry.get("line") or "")
        if not line:
            text_lines = str(entry.get("text") or "").splitlines()
            line = text_lines[0] if text_lines else ""
        snippet = line.strip()[:240]
        return f"- [archive:{entry['ref']}] {kind}: {snippet}"

    def _best_archive_line(self, session_id: str, query: str, *,
                           tool_only: bool = False):
        if not self.memory_engine:
            return None
        if self.archive_v2:
            kinds = ("tool",) if tool_only else None
            return self._best_archive_line_fts(
                session_id, query, kinds=kinds)
        query_tokens = list(dict.fromkeys(_tokens(str(query or ""))))
        if not query_tokens:
            return None
        rows = self._archive_rows(session_id, tool_only=tool_only)
        if not rows:
            return None
        rows_lines = [
            (row, str(row["text"]).splitlines()) for row in rows
        ]
        all_lines: list[tuple[int, int, str, set[str]]] = []
        doc_freq = {token: 0 for token in query_tokens}
        for entry_index, (_, lines) in enumerate(rows_lines):
            for line_index, line in enumerate(lines):
                all_lines.append(
                    (entry_index, line_index, line, set(_tokens(line))))
        for _, _, _, line_tokens in all_lines:
            for token in query_tokens:
                if token in line_tokens:
                    doc_freq[token] += 1
        total = max(len(all_lines), 1)
        best_key = None
        best = None
        for entry_index, line_index, line, line_tokens in all_lines:
            matched = [token for token in query_tokens
                       if token in line_tokens]
            if not matched:
                continue
            weight = sum(
                1.0 + (total + 1.0) / (doc_freq[token] + 1.0)
                for token in matched)
            key = (weight, len(matched), -entry_index, -line_index)
            if best_key is None or key > best_key:
                best_key = key
                row, lines = rows_lines[entry_index]
                best = (row, lines, line_index)
        return best

    @staticmethod
    def _format_archive_excerpt(row: dict, lines: list[str], center: int,
                                max_chars: int) -> str:
        max_chars = int(max_chars)
        if max_chars <= 0 or not lines:
            return ""
        center = max(0, min(int(center), len(lines) - 1))
        ref = row["ref"]
        for radius in (1, 0):
            first = max(0, center - radius)
            last = min(len(lines) - 1, center + radius)
            header = f"[archive:{ref} lines {first + 1}-{last + 1}]"
            body = "\n".join(lines[first:last + 1])
            text = header + "\n" + body
            if len(text) <= max_chars:
                return text
        header = f"[archive:{ref} lines {center + 1}-{center + 1}]"
        line = lines[center]
        if len(header) + 1 <= max_chars:
            body_budget = max_chars - len(header) - 1
            if body_budget > 0:
                return header + "\n" + line[:body_budget]
            return header[:max_chars]
        return line[:max_chars]

    def _archive_excerpt(self, session_id: str, query: str,
                         max_chars: int = 600, *,
                         tool_only: bool = False) -> str:
        if not self.memory_engine:
            return ""
        best = self._best_archive_line(
            session_id, query, tool_only=tool_only)
        if best is None:
            return ""
        row, lines, line_index = best
        return self._format_archive_excerpt(
            row, lines, line_index, max_chars)

    def retrieve_archive(self, query: str, session_id: str = "default",
                         max_chars: int = 600) -> str:
        """Deterministically retrieve a bounded archive line excerpt."""
        if not self.memory_engine:
            return ""
        return self._archive_excerpt(
            session_id, query, max_chars=max_chars, tool_only=False)

    # ------------------------------------------------------------------ events
    def add_event(self, session_id: str, source: str, role: str,
                  text: str, meta: dict | None = None,
                  label: str = "") -> str:
        event_id = "e_" + uuid.uuid4().hex[:16]
        text = str(text)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.db.execute(
            "INSERT INTO events(id, session_id, ts, source, role, text, hash, meta)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (event_id, session_id, _now(), source, role, text, digest,
             json.dumps(meta or {}, ensure_ascii=False)))
        if self.memory_engine:
            self._insert_archive_entry(
                session_id, self._next_archive_ordinal(session_id),
                role, text, source, event_id, label=label)
        self.db.commit()
        return event_id

    # ----------------------------------------------------------------- records
    def add_record(self, session_id: str, type: str, key: str, value: str,
                   *, state: str = "active", confidence: float = 0.6,
                   source_event: str = "", supersedes: str = "",
                   evidence: Iterable[str] = (), tags: Iterable[str] = ()) -> str:
        if type not in ALLOWED:
            raise ValueError(f"unknown record type: {type}")
        if state not in ALLOWED[type]:
            raise ValueError(f"invalid {type} state: {state}")
        if not ALLOWED[type][state]:
            raise ValueError(
                f"cannot create a record in terminal state: {state}")
        tags = [str(t) for t in tags]
        existing = self._active_by_key(session_id, type, key)
        if existing is not None:
            ev = json.loads(existing["evidence"])
            ev.extend(x for x in evidence if x and x not in ev)
            merged = json.loads(existing["tags"])
            added = False
            for tag in tags:
                if tag not in merged:
                    merged.append(tag)
                    added = True
            self.db.execute(
                "UPDATE records SET value=?, evidence=?, confidence=?, tags=?"
                " WHERE id=?",
                (value, json.dumps(ev),
                 max(confidence, existing["confidence"]),
                 json.dumps(merged), existing["id"]))
            if added or value != existing["value"]:
                self._fts_replace(existing["key"], value, merged,
                                  existing["id"])
            self.db.commit()
            return existing["id"]
        record_id = "m_" + uuid.uuid4().hex[:16]
        now = _now()
        self.db.execute(
            "INSERT INTO records(id, session_id, type, key, value, state,"
            " confidence, source_event, supersedes, valid_from, evidence, tags)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (record_id, session_id, type, key, value, state, confidence,
             source_event, supersedes, now, json.dumps(list(evidence)),
             json.dumps(list(tags))))
        if supersedes:
            self.db.execute(
                "INSERT OR IGNORE INTO edges(src, dst, kind) VALUES (?,?,?)",
                (record_id, supersedes, "supersedes"))
        self._fts_insert(record_id, key, value, tags)
        self.db.commit()
        return record_id

    def transition(self, record_id: str, state: str, *,
                   event_id: str = "", reason: str = "") -> dict:
        row = self.db.execute(
            "SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
        if row is None:
            raise KeyError(record_id)
        current = row["state"]
        if state not in ALLOWED[row["type"]].get(current, set()):
            raise ValueError(
                f"invalid transition {row['type']}: {current} -> {state}")
        now = _now()
        valid_to = now if state in TERMINAL[row["type"]] else None
        self.db.execute(
            "UPDATE records SET state=?, valid_to=? WHERE id=?",
            (state, valid_to, record_id))
        self.db.execute(
            "INSERT INTO transitions(id, record_id, from_state, to_state,"
            " event_id, ts, reason) VALUES (?,?,?,?,?,?,?)",
            ("t_" + uuid.uuid4().hex[:16], record_id, current, state,
             event_id, now, reason))
        self.db.commit()
        return dict(self.db.execute(
            "SELECT * FROM records WHERE id=?", (record_id,)).fetchone())

    def _active_by_key(self, session_id: str, type: str, key: str):
        return self.db.execute(
            "SELECT * FROM records WHERE session_id=? AND type=? AND key=?"
            " AND valid_to IS NULL ORDER BY valid_from DESC, rowid DESC LIMIT 1",
            (session_id, type, key)).fetchone()

    def _fts_insert(self, record_id: str, key: str, value: str,
                    tags: Iterable[str]) -> None:
        try:
            self.db.execute(
                "INSERT INTO records_fts(record_id, key, value, tags)"
                " VALUES (?,?,?,?)",
                (record_id, key, value, " ".join(tags)))
        except sqlite3.OperationalError:
            pass

    def _fts_replace(self, key: str, value: str, tags: Iterable[str],
                     record_id: str) -> None:
        try:
            self.db.execute(
                "DELETE FROM records_fts WHERE record_id=?", (record_id,))
            self.db.execute(
                "INSERT INTO records_fts(record_id, key, value, tags)"
                " VALUES (?,?,?,?)",
                (record_id, key, value, " ".join(tags)))
        except sqlite3.OperationalError:
            pass

    # -------------------------------------------------------------- turn logic
    def add_turn(self, session_id: str, role: str, text: str,
                 source: str = "user", *, label: str = "") -> dict:
        if label:
            event_id = self.add_event(
                session_id, source, role, text, label=label)
        else:
            event_id = self.add_event(session_id, source, role, text)
        text = str(text)
        created: list[str] = []
        transitions: list[dict] = []

        if role == "user":
            if CANCEL_RE.search(text) and not RULE_LEAD_RE.match(text):
                target = self._match_active(session_id, text)
                if target is not None:
                    new_state = "cancelled" if target["type"] == "task" else "revoked"
                    transitions.append(self.transition(
                        target["id"], new_state, event_id=event_id,
                        reason="user cancelled"))
                    return {"event": event_id, "records": created,
                            "transitions": transitions}
                # No target to cancel: fall through so compound instructions
                # like "stop the old server and run the tests" still classify.
                # CONSTRAINT_RE has no cancel phrases, so "artık gerek yok"
                # alone creates no record.
            if PERMIT_RE.search(text):
                target = self._match_active(session_id, text,
                                            types=("constraint",))
                if target is not None:
                    transitions.append(self.transition(
                        target["id"], "superseded", event_id=event_id,
                        reason="user permitted"))
                    created.append(self.add_record(
                        session_id, "decision", _key(text), text,
                        state="active", source_event=event_id,
                        evidence=[event_id], tags=["permission"]))
                    self._apply_classifier(text, created)
                    return {"event": event_id, "records": created,
                            "transitions": transitions}

            if CONSTRAINT_RE.search(text):
                created.append(self.add_record(
                    session_id, "constraint", _key(text), text,
                    state="active", source_event=event_id,
                    evidence=[event_id], tags=["rule"]))
            else:
                if TASK_RE.search(text):
                    record_id = self.add_record(
                        session_id, "task", _key(text), text,
                        state="open", source_event=event_id,
                        evidence=[event_id], tags=["task"])
                    created.append(record_id)
                    from atomzero.priority import priority_tag
                    tag = priority_tag(text)
                    if tag:
                        self.add_tag(record_id, tag, confidence=0.9,
                                     source="rule")
                if DECISION_RE.search(text):
                    created.append(self.add_record(
                        session_id, "decision", _key(text), text,
                        state="active", source_event=event_id,
                        evidence=[event_id], tags=["decision"]))
                if PREF_RE.search(text):
                    created.append(self.add_record(
                        session_id, "preference", _key(text), text,
                        state="active", source_event=event_id,
                        evidence=[event_id], tags=["preference"]))
        elif STATUS_RE.search(text):
            tags = ["status", source]
            if self.memory_engine and role == "tool":
                tags.extend([
                    "tool_archive",
                    "archive:" + self._archive_ref(text),
                ])
            created.append(self.add_record(
                session_id, "fact", _key(text), text,
                state="active", confidence=0.5, source_event=event_id,
                evidence=[event_id], tags=tags))

        self._apply_classifier(text, created)
        return {"event": event_id, "records": created,
                "transitions": transitions}

    def _apply_classifier(self, text: str, created: list[str]) -> None:
        """Let an optional classifier propose tags; it cannot change state."""
        if not self.classifier or not created:
            return
        try:
            tags = self.classifier(text) or []
            if isinstance(tags, (str, bytes)) or hasattr(tags, "items"):
                return
            tags = list(tags)
        except Exception:
            return
        for record_id in created:
            for tag in tags:
                if str(tag).strip():
                    self.add_tag(record_id, str(tag).strip(),
                                 source="classifier")

    def _match_active(self, session_id: str, text: str,
                      types: tuple[str, ...] = ("task", "constraint")):
        words = _stems(text)
        candidates = self.db.execute(
            "SELECT * FROM records WHERE session_id=? AND valid_to IS NULL"
            " AND type IN (%s) ORDER BY valid_from DESC, rowid DESC" %
            ",".join("?" * len(types)), (session_id, *types)).fetchall()
        low = text.lower()
        explicit = None
        if re.search(r"\b(rule|constraint|policy)\b", low):
            explicit = "constraint"
        elif re.search(r"\btask\b", low):
            explicit = "task"
        if explicit in types:
            candidates = [row for row in candidates
                          if row["type"] == explicit]
            if not candidates:
                return None
        best = None
        best_score = 0.0
        for row in candidates:
            cw = _stems(row["key"] + " " + row["value"])
            score = len(words & cw) / max(len(words | cw), 1)
            if score > best_score:
                best, best_score = row, score
        if best_score >= 0.12:
            return best
        if explicit in types:
            return candidates[0] if candidates else None
        return None

    # ------------------------------------------------------------------ search
    def search(self, session_id: str, query: str, limit: int = 10,
               *, mode: str = "lexical") -> list[dict]:
        """Search typed records.

        ``lexical`` is the FTS5 path. ``hybrid`` reranks a wider candidate
        pool with the deterministic hashed n-gram embedding used by document
        memory, so typos and close paraphrases still surface. ``neural``
        reranks the same pool with the optional local MiniLM embedder
        (``atomzero.neural_embedder``); it is opt-in because the model
        directory is not shipped and raises ``NeuralEmbedderError`` when the
        model is missing.
        """
        if mode not in ("lexical", "hybrid", "neural"):
            raise ValueError("mode must be 'lexical', 'hybrid' or 'neural'")
        words = _tokens(query)
        if not words:
            return []
        pool = limit
        if mode in ("hybrid", "neural"):
            pool = max(limit * 5, 20)
        match = " OR ".join(words)
        fts_failed = False
        try:
            rows = self.db.execute(
                "SELECT r.* FROM records_fts JOIN records r"
                " ON r.id=records_fts.record_id"
                " WHERE records_fts MATCH ? AND r.session_id=?"
                " ORDER BY bm25(records_fts) LIMIT ?",
                (match, session_id, pool)).fetchall()
        except sqlite3.OperationalError:
            rows = []
            fts_failed = True
        if mode in ("hybrid", "neural"):
            seen = {row["id"] for row in rows}
            extra = self.db.execute(
                "SELECT * FROM records WHERE session_id=?"
                " ORDER BY valid_from DESC, rowid DESC LIMIT ?",
                (session_id, pool)).fetchall()
            rows = list(rows) + [row for row in extra
                                 if row["id"] not in seen]
            if mode == "hybrid":
                rows = self._hybrid_rerank(query, rows, limit)
            else:
                rows = self._neural_rerank(
                    query, rows, limit, self._get_neural_embedder())
        elif not rows and fts_failed:
            rows = self.db.execute(
                "SELECT * FROM records WHERE session_id=? "
                "ORDER BY valid_from DESC, rowid DESC"
                " LIMIT ?", (session_id, limit)).fetchall()
        return [dict(r) for r in rows]

    def _get_neural_embedder(self):
        if self.neural_embedder is None:
            from atomzero.neural_embedder import NeuralReranker

            self.neural_embedder = NeuralReranker()
        return self.neural_embedder

    @staticmethod
    def _neural_rerank(query: str, rows, limit: int, embedder):
        if not rows:
            return []
        texts = []
        for row in rows:
            tags = " ".join(json.loads(row["tags"]))
            texts.append(f"{row['key']} {row['value']} {tags}".strip())
        query_vector = embedder.embed([query])[0]
        doc_vectors = embedder.embed(texts)
        scores = (doc_vectors @ query_vector).tolist()
        scored = list(zip(scores, rows))
        from datetime import datetime, timezone
        ranked = []
        for item in scored:
            try:
                raw = str(item[1]["valid_from"] or "").strip()
            except (KeyError, IndexError, TypeError):
                raw = ""
            normalized = (
                raw[:-1] + "+00:00"
                if raw.endswith(("Z", "z"))
                else raw
            )
            try:
                moment = datetime.fromisoformat(normalized)
            except ValueError:
                stamp = float("-inf")
            else:
                if moment.tzinfo is None:
                    moment = moment.replace(tzinfo=timezone.utc)
                stamp = moment.timestamp()
            ranked.append((item[0], stamp, item[1]))
        scored = [
            (score, row) for score, _, row in sorted(
                ranked, key=lambda entry: (-entry[0], entry[1]))]
        return [row for _, row in scored[:limit]]

    @staticmethod
    def _hybrid_rerank(query: str, rows, limit: int):
        from atomzero.doc_memory import embed_text

        query_vector = embed_text(query)
        query_words = set(_tokens(query))
        scored = []
        for row in rows:
            tags = " ".join(json.loads(row["tags"]))
            text = f"{row['key']} {row['value']} {tags}"
            vector = embed_text(text)
            cosine = sum(a * b for a, b in zip(query_vector, vector))
            row_words = set(_tokens(text))
            overlap = (len(query_words & row_words)
                       / max(len(query_words | row_words), 1))
            scored.append((0.5 * cosine + 0.5 * overlap, row))
        from datetime import datetime, timezone
        ranked = []
        for item in scored:
            try:
                raw = str(item[1]["valid_from"] or "").strip()
            except (KeyError, IndexError, TypeError):
                raw = ""
            normalized = (
                raw[:-1] + "+00:00"
                if raw.endswith(("Z", "z"))
                else raw
            )
            try:
                moment = datetime.fromisoformat(normalized)
            except ValueError:
                stamp = float("-inf")
            else:
                if moment.tzinfo is None:
                    moment = moment.replace(tzinfo=timezone.utc)
                stamp = moment.timestamp()
            ranked.append((item[0], stamp, item[1]))
        scored = [
            (score, row) for score, _, row in sorted(
                ranked, key=lambda entry: (-entry[0], entry[1]))]
        return [row for _, row in scored[:limit]]

    # ------------------------------------------------------------ dynamic layer
    def add_tag(self, record_id: str, tag: str, *,
                confidence: float = 0.6, source: str = "user") -> dict:
        row = self.db.execute(
            "SELECT * FROM records WHERE id=?", (record_id,)).fetchone()
        if row is None:
            raise KeyError(record_id)
        tags = json.loads(row["tags"])
        tag = str(tag)[:80]
        if tag not in tags:
            tags.append(tag)
            self.db.execute("UPDATE records SET tags=? WHERE id=?",
                            (json.dumps(tags), record_id))
            self._fts_replace(row["key"], row["value"], tags, record_id)
            self.db.commit()
        return dict(self.db.execute(
            "SELECT * FROM records WHERE id=?", (record_id,)).fetchone())

    def propose_cluster(self, session_id: str, name: str,
                        record_ids: Iterable[str], *,
                        summary: str = "", confidence: float = 0.5,
                        source: str = "classifier") -> str:
        ids = [str(x) for x in record_ids]
        if not ids:
            raise ValueError("cluster needs at least one record")
        placeholders = ",".join("?" * len(ids))
        rows = self.db.execute(
            f"SELECT * FROM records WHERE session_id=? AND id IN ({placeholders})",
            (session_id, *ids)).fetchall()
        if not rows:
            raise ValueError("no matching records")
        if not summary:
            summary = "; ".join(dict.fromkeys(r["value"] for r in rows))[:600]
        cluster_id = "c_" + uuid.uuid4().hex[:16]
        name = str(name)[:120]
        self.db.execute(
            "INSERT INTO clusters(id, session_id, name, summary, confidence,"
            " source, valid_from, tags) VALUES (?,?,?,?,?,?,?,?)",
            (cluster_id, session_id, name, summary, confidence,
             source, _now(), json.dumps([name])))
        for row in rows:
            self.db.execute(
                "INSERT OR IGNORE INTO cluster_members(cluster_id, record_id)"
                " VALUES (?,?)", (cluster_id, row["id"]))
            self.db.execute(
                "INSERT OR IGNORE INTO edges(src, dst, kind) VALUES (?,?,?)",
                (row["id"], cluster_id, "part_of"))
        try:
            self.db.execute(
                "INSERT INTO clusters_fts(cluster_id, name, summary, tags)"
                " VALUES (?,?,?,?)",
                (cluster_id, name, summary, name))
        except sqlite3.OperationalError:
            pass
        self.db.commit()
        return cluster_id

    def clusters(self, session_id: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM clusters WHERE session_id=? AND valid_to IS NULL"
            " ORDER BY valid_from DESC, rowid DESC", (session_id,)).fetchall()]

    def search_clusters(self, session_id: str, query: str,
                        limit: int = 5) -> list[dict]:
        words = _tokens(query)
        if not words:
            return []
        match = " OR ".join(words)
        try:
            rows = self.db.execute(
                "SELECT c.* FROM clusters_fts JOIN clusters c"
                " ON c.id=clusters_fts.cluster_id"
                " WHERE clusters_fts MATCH ? AND c.session_id=?"
                " AND c.valid_to IS NULL"
                " ORDER BY bm25(clusters_fts) LIMIT ?",
                (match, session_id, limit)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        return [dict(r) for r in rows]

    def consolidate(self, session_id: str, *, min_size: int = 3) -> list[str]:
        """Merge records that share a non-generic tag into a summary cluster."""
        generic = {"rule", "task", "decision", "preference", "status",
                   "user", "agent", "tool"}
        rows = [row for row in self.db.execute(
            "SELECT * FROM records WHERE session_id=? AND valid_to IS NULL",
            (session_id,)).fetchall()]
        groups: dict[str, list[str]] = {}
        for row in rows:
            tags = [str(t) for t in json.loads(row["tags"]) if str(t) not in generic]
            if not tags:
                words = _key(row["key"]).split()
                tags = [words[0]] if words else ["misc"]
            for tag in tags:
                groups.setdefault(tag, []).append(row["id"])
        existing = {c["name"] for c in self.clusters(session_id)}
        created: list[str] = []
        for name, ids in groups.items():
            stored = str(name)[:120]
            if len(ids) < min_size or stored in existing:
                continue
            created.append(self.propose_cluster(
                session_id, stored, ids, source="extractive"))
            existing.add(stored)
        return created

    def records(self, session_id: str, type: str | None = None,
                state: str | None = None) -> list[dict]:
        sql = "SELECT * FROM records WHERE session_id=?"
        params: list = [session_id]
        if type:
            sql += " AND type=?"
            params.append(type)
        if state:
            sql += " AND state=?"
            params.append(state)
        sql += " ORDER BY valid_from DESC, rowid DESC"
        return [dict(r) for r in self.db.execute(sql, params).fetchall()]

    def views(self, session_id: str) -> dict[str, list[dict]]:
        """Explicit to-do / done / cancelled / not-to-do views."""
        tasks = self.records(session_id, "task")
        return {
            "todo": [t for t in tasks
                     if t["state"] in ("open", "in_progress", "blocked")],
            "done": [t for t in tasks if t["state"] == "done"],
            "cancelled": [t for t in tasks if t["state"] == "cancelled"],
            "constraints": self.records(session_id, "constraint", "active"),
            "decisions": self.records(session_id, "decision", "active"),
            "preferences": self.records(session_id, "preference", "active"),
            "clusters": self.clusters(session_id),
        }

    # ----------------------------------------------------------------- context
    @staticmethod
    def _bounded_text(text: str, max_chars: int) -> str:
        max_chars = int(max_chars)
        if max_chars <= 0:
            return ""
        marker = "\n[truncated]"
        if len(text) <= max_chars:
            return text
        if max_chars <= len(marker):
            return marker[:max_chars]
        prefix = text[:max_chars - len(marker)]
        return prefix.rsplit("\n", 1)[0] + marker

    def _active_rows(self, session_id: str, type: str,
                     states: tuple[str, ...] | None = None) -> list[dict]:
        sql = ("SELECT * FROM records WHERE session_id=? AND type=?"
               " AND valid_to IS NULL")
        params: list = [session_id, type]
        if states:
            sql += " AND state IN (%s)" % ",".join("?" * len(states))
            params.extend(states)
        sql += " ORDER BY rowid ASC"
        return [dict(row) for row in self.db.execute(
            sql, params).fetchall()]

    def _is_tool_archive_record(self, row) -> bool:
        try:
            raw_tags = row["tags"] if "tags" in row.keys() else "[]"
            tags = json.loads(raw_tags) if raw_tags else []
        except (TypeError, ValueError):
            tags = []
        for tag in tags:
            value = str(tag)
            if value == "tool_archive" or value.startswith("archive:"):
                return True
        event_id = ""
        try:
            event_id = row["source_event"] or ""
        except (KeyError, IndexError):
            event_id = ""
        if event_id:
            event = self.db.execute(
                "SELECT role, source FROM events WHERE id=?",
                (event_id,)).fetchone()
            if event is not None and (
                    event["role"] == "tool" or event["source"] == "tool"):
                return True
        if self.memory_engine:
            digest = hashlib.sha256(
                str(row["value"]).encode("utf-8")).hexdigest()
            hit = self.db.execute(
                "SELECT 1 FROM archive_entries WHERE session_id=?"
                " AND content_hash=? AND kind='tool' LIMIT 1",
                (row["session_id"], digest)).fetchone()
            if hit is not None:
                return True
        return False

    def _engine_context(self, session_id: str, query: str, max_chars: int,
                        include_ids: bool, search_mode: str) -> str:
        constraints = self._active_rows(
            session_id, "constraint", ("active",))
        tasks = self._active_rows(
            session_id, "task", ("open", "in_progress", "blocked"))
        decisions = self._active_rows(
            session_id, "decision", ("active",))[:5]
        prefs = self._active_rows(
            session_id, "preference", ("active",))[:3]
        facts = [
            row for row in self._active_rows(session_id, "fact", ("active",))
            if not self._is_tool_archive_record(row)
        ]
        summaries = (self.search_clusters(session_id, query, 3) if query
                     else self.clusters(session_id)[:3])
        included = {row["id"] for row in
                    [*constraints, *tasks, *decisions, *prefs, *facts]}
        relevant = [
            row for row in self.search(
                session_id, query, 8, mode=search_mode)
            if row["valid_to"] is None
            and row["id"] not in included
            and not self._is_tool_archive_record(row)
        ]
        archive_rows = self._archive_rows(session_id, tool_only=True)
        message_entries = (
            self._message_note_candidates(session_id, query)
            if self.archive_v2 and query else [])

        lines: list[str] = []

        def block(title: str, rows: list[dict]) -> None:
            if not rows:
                return
            lines.append(title)
            for row in rows:
                if include_ids:
                    lines.append(f"- [{row['id']}] {row['value']}")
                else:
                    lines.append(f"- {row['value']}")
            lines.append("")

        block("ACTIVE CONSTRAINTS", constraints)
        block("OPEN TASKS", tasks)
        block("DECISIONS", decisions)
        block("PREFERENCES", prefs)
        block("FACTS", facts)
        if summaries:
            lines.append("TOPIC SUMMARIES")
            for cluster in summaries:
                lines.append(f"- {cluster['name']}: {cluster['summary']}")
            lines.append("")
        block("RELEVANT", relevant)
        if self.archive_v2:
            note_items: list[tuple[int, str, str]] = []
            for entry in archive_rows:
                note_items.append((int(entry["ordinal"]), str(entry["ref"]),
                                   self._archive_note(entry)))
            for entry in message_entries:
                note_items.append((int(entry["ordinal"]), str(entry["ref"]),
                                   self._message_archive_note(entry)))
            note_items.sort(key=lambda item: (item[0], item[1]))
            archive_note_lines: list[str] = []
            used_chars = 0
            for _, _, note_line in note_items:
                extra = len(note_line) + (1 if archive_note_lines else 0)
                if used_chars + extra > 590:
                    continue
                archive_note_lines.append(note_line)
                used_chars += extra
            if archive_note_lines:
                lines.append("ARCHIVE")
                lines.extend(archive_note_lines)
                lines.append("")
        elif archive_rows:
            lines.append("ARCHIVE")
            for entry in archive_rows:
                lines.append(self._archive_note(entry))
            lines.append("")
        if query and archive_rows:
            snippet_budget = min(240, max(0, int(max_chars)))
            snippet = self._archive_excerpt(
                session_id, query, max_chars=snippet_budget, tool_only=True)
            if snippet:
                lines.append("RELEVANT ARCHIVE")
                lines.append(snippet)
                lines.append("")
        text = "\n".join(lines).strip()
        return self._bounded_text(text, max_chars)

    def compact(self, session_id: str = "default",
                max_chars: int = 1200) -> dict:
        """Deterministically reconstruct bounded session state + pointers."""
        max_chars = int(max_chars)
        constraints = self._active_rows(
            session_id, "constraint", ("active",))
        tasks = self._active_rows(
            session_id, "task", ("open", "in_progress", "blocked"))
        decisions = self._active_rows(
            session_id, "decision", ("active",))
        prefs = self._active_rows(
            session_id, "preference", ("active",))
        facts = [
            row for row in self._active_rows(session_id, "fact", ("active",))
            if not self._is_tool_archive_record(row)
        ]
        if self.archive_v2:
            archive_rows = self._archive_rows(session_id, tool_only=False)
        else:
            archive_rows = self._archive_rows(session_id, tool_only=True)
        archive_refs: list[str] = []
        lines: list[str] = []

        def block(title: str, rows: list[dict]) -> None:
            if not rows:
                return
            lines.append(title)
            for row in rows:
                lines.append(f"- {row['value']}")
            lines.append("")

        block("ACTIVE CONSTRAINTS", constraints)
        block("OPEN TASKS", tasks)
        block("DECISIONS", decisions)
        block("PREFERENCES", prefs)
        block("FACTS", facts)
        latest_user = self.db.execute(
            "SELECT text FROM events WHERE session_id=? AND role='user'"
            " ORDER BY rowid DESC LIMIT 1", (session_id,)).fetchone()
        if latest_user is not None:
            lines.append("RECENT USER REQUEST")
            lines.append(f"- {latest_user['text']}")
            lines.append("")
        if archive_rows:
            lines.append("ARCHIVE")
            for entry in archive_rows:
                if self.archive_v2 and str(entry.get("kind") or "") in (
                        "user", "assistant", "system", "message"):
                    lines.append(self._message_archive_note(entry))
                else:
                    lines.append(self._archive_note(entry))
                ref = str(entry["ref"])
                if ref not in archive_refs:
                    archive_refs.append(ref)
            lines.append("")
        text = "\n".join(lines).strip()
        return {
            "context": self._bounded_text(text, max_chars),
            "archive_refs": archive_refs,
        }

    def context(self, session_id: str, query: str = "",
                max_chars: int = 4000, include_ids: bool = True,
                search_mode: str = "lexical") -> str:
        if self.memory_engine:
            return self._engine_context(
                session_id, query, max_chars, include_ids, search_mode)
        active_constraints = self.records(session_id, "constraint", "active")
        open_tasks = [r for r in self.records(session_id, "task")
                      if r["state"] in ("open", "in_progress", "blocked")]
        decisions = self.records(session_id, "decision", "active")[:5]
        prefs = self.records(session_id, "preference", "active")[:3]
        summaries = (self.search_clusters(session_id, query, 3) if query
                     else self.clusters(session_id)[:3])
        included = {row["id"] for row in
                    [*active_constraints, *open_tasks, *decisions, *prefs]}
        relevant = [r for r in self.search(
                        session_id, query, 8, mode=search_mode)
                    if r["valid_to"] is None and r["id"] not in included]

        lines: list[str] = []
        def block(title: str, rows: list[dict]) -> None:
            if not rows:
                return
            lines.append(title)
            for row in rows:
                if include_ids:
                    lines.append(f"- [{row['id']}] {row['value']}")
                else:
                    lines.append(f"- {row['value']}")
            lines.append("")

        block("ACTIVE CONSTRAINTS", active_constraints)
        block("OPEN TASKS", open_tasks)
        block("DECISIONS", decisions)
        block("PREFERENCES", prefs)
        if summaries:
            lines.append("TOPIC SUMMARIES")
            for cluster in summaries:
                lines.append(f"- {cluster['name']}: {cluster['summary']}")
            lines.append("")
        block("RELEVANT", relevant)
        text = "\n".join(lines).strip()
        marker = "\n[truncated]"
        if len(text) <= max_chars:
            return text
        if max_chars <= len(marker):
            return marker[:max_chars]
        prefix = text[:max_chars - len(marker)]
        return prefix.rsplit("\n", 1)[0] + marker

    def export(self, session_id: str) -> dict:
        return {
            "events": [dict(r) for r in self.db.execute(
                "SELECT * FROM events WHERE session_id=? ORDER BY ts",
                (session_id,)).fetchall()],
            "records": self.records(session_id),
            "clusters": self.clusters(session_id),
        }
