"""Vector stores: pgvector (real) and in-memory (tests, offline).

Search is EXACT cosine similarity (no ANN index): with ~1k rows per strategy it
takes milliseconds, and an approximate index filtered by strategy could return
fewer than k rows or miss true neighbours, which would bias strategy comparisons.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from rag.chunking import Chunk

DIM = 384


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float  # cosine similarity


def _check(chunks: list[Chunk], vectors: np.ndarray) -> None:
    if len(chunks) != len(vectors):
        raise ValueError(f"{len(chunks)} chunks but {len(vectors)} vectors")
    if len(vectors) and vectors.shape[1] != DIM:
        raise ValueError(f"expected {DIM}-dim vectors, got {vectors.shape[1]}")


class MemoryStore:
    def __init__(self) -> None:
        self._data: dict[str, tuple[list[Chunk], np.ndarray]] = {}

    def upsert_strategy(self, strategy: str, chunks: list[Chunk], vectors: np.ndarray) -> None:
        _check(chunks, vectors)
        self._data[strategy] = (list(chunks), np.asarray(vectors, dtype=np.float32))

    def count(self, strategy: str) -> int:
        return len(self._data.get(strategy, ([], None))[0])

    def delete_strategy(self, strategy: str) -> None:
        self._data.pop(strategy, None)

    def all_chunks(self, strategy: str) -> list[Chunk]:
        chunks = self._data.get(strategy, ([], None))[0]
        return sorted(chunks, key=lambda c: (c.doc_id, c.chunk_index))

    def search(self, query: np.ndarray, strategy: str, k: int) -> list[Hit]:
        chunks, vecs = self._data.get(strategy, ([], np.zeros((0, DIM), np.float32)))
        if not chunks:
            return []
        scores = vecs @ query / (np.linalg.norm(vecs, axis=1) * np.linalg.norm(query))
        order = np.argsort(-scores, kind="stable")[:k]
        return [Hit(chunks[i], float(scores[i])) for i in order]

    def close(self) -> None:
        pass


class PgStore:
    def __init__(self, dsn: str) -> None:
        import psycopg
        from pgvector.psycopg import register_vector

        self._conn = psycopg.connect(dsn, autocommit=True, connect_timeout=3)
        try:
            self._conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            register_vector(self._conn)
            self.ensure_schema()  # idempotent: a never-indexed DB answers count/search, not UndefinedTable
        except Exception:
            self._conn.close()
            raise

    def ensure_schema(self) -> None:
        self._conn.execute(f"""
            CREATE TABLE IF NOT EXISTS chunks (
                id          bigserial PRIMARY KEY,
                strategy    text    NOT NULL,
                doc_id      text    NOT NULL,
                chunk_index int     NOT NULL,
                char_start  int     NOT NULL,
                char_end    int     NOT NULL,
                token_start int     NOT NULL,
                token_end   int     NOT NULL,
                anchors     text[]  NOT NULL,
                title       text    NOT NULL,
                url         text    NOT NULL,
                content     text    NOT NULL,
                embedding   vector({DIM}) NOT NULL,
                UNIQUE (strategy, doc_id, chunk_index)
            )""")
        self._conn.execute("CREATE INDEX IF NOT EXISTS chunks_strategy_idx ON chunks (strategy)")

    def upsert_strategy(self, strategy: str, chunks: list[Chunk], vectors: np.ndarray) -> None:
        _check(chunks, vectors)
        with self._conn.transaction():
            self._conn.execute("DELETE FROM chunks WHERE strategy = %s", (strategy,))
            with self._conn.cursor() as cur:
                cur.executemany(
                    """INSERT INTO chunks (strategy, doc_id, chunk_index, char_start, char_end,
                           token_start, token_end, anchors, title, url, content, embedding)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    [(strategy, c.doc_id, c.chunk_index, c.char_start, c.char_end,
                      c.token_start, c.token_end, list(c.anchors), c.title, c.url, c.content,
                      np.asarray(v, dtype=np.float32)) for c, v in zip(chunks, vectors)])

    def count(self, strategy: str) -> int:
        return self._conn.execute(
            "SELECT count(*) FROM chunks WHERE strategy = %s", (strategy,)).fetchone()[0]

    def delete_strategy(self, strategy: str) -> None:
        self._conn.execute("DELETE FROM chunks WHERE strategy = %s", (strategy,))

    def all_chunks(self, strategy: str) -> list[Chunk]:
        rows = self._conn.execute(
            """SELECT doc_id, chunk_index, char_start, char_end, token_start, token_end,
                      title, url, content, anchors
               FROM chunks WHERE strategy = %s
               ORDER BY doc_id COLLATE "C", chunk_index""", (strategy,)).fetchall()  # code-point order, like Python
        return [Chunk(doc_id=r[0], chunk_index=r[1], char_start=r[2], char_end=r[3],
                      token_start=r[4], token_end=r[5], title=r[6], url=r[7],
                      content=r[8], anchors=list(r[9])) for r in rows]

    def search(self, query: np.ndarray, strategy: str, k: int) -> list[Hit]:
        rows = self._conn.execute(
            """SELECT doc_id, chunk_index, char_start, char_end, token_start, token_end,
                      title, url, content, anchors, 1 - (embedding <=> %s) AS score
               FROM chunks WHERE strategy = %s
               ORDER BY embedding <=> %s, id
               LIMIT %s""",
            (np.asarray(query, dtype=np.float32), strategy,
             np.asarray(query, dtype=np.float32), k)).fetchall()
        return [Hit(Chunk(doc_id=r[0], chunk_index=r[1], char_start=r[2], char_end=r[3],
                          token_start=r[4], token_end=r[5], title=r[6], url=r[7],
                          content=r[8], anchors=list(r[9])), float(r[10])) for r in rows]

    def close(self) -> None:
        self._conn.close()
