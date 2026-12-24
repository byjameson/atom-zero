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
                 neural_embedder=None):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.classifier = classifier
        self.neural_embedder = neural_embedder
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    def set_neural_embedder(self, embedder) -> None:
        """Install an embedder exposing ``embed(list[str]) -> tensor``."""
        self.neural_embedder = embedder

    def set_classifier(self, classifier) -> None:
        """Install an optional tag proposer: ``callable(text) -> list[str]``."""
        self.classifier = classifier

    def close(self) -> None:
        self.db.close()

    # ------------------------------------------------------------------ events
    def add_event(self, session_id: str, source: str, role: str,
                  text: str, meta: dict | None = None) -> str:
        event_id = "e_" + uuid.uuid4().hex[:16]
        text = str(text)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.db.execute(
            "INSERT INTO events(id, session_id, ts, source, role, text, hash, meta)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (event_id, session_id, _now(), source, role, text, digest,
             json.dumps(meta or {}, ensure_ascii=False)))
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
                 source: str = "user") -> dict:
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
            created.append(self.add_record(
                session_id, "fact", _key(text), text,
                state="active", confidence=0.5, source_event=event_id,
                evidence=[event_id], tags=["status", source]))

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
    def context(self, session_id: str, query: str = "",
                max_chars: int = 4000, include_ids: bool = True,
                search_mode: str = "lexical") -> str:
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
