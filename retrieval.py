"""
El recuperador de la Etapa 3, empaquetado para reusarlo en las Etapas 4-6.

    from retrieval import Retriever, RetrievalConfig, BEST_CONFIG
    ret = Retriever.load(ART)                       # índice y modelos de la Etapa 3, verificados
    out = ret.retrieve("¿qué dice el art. 8 de la ley 24.240?", BEST_CONFIG)
    passages, used = ret.deliver(out["units"], BEST_CONFIG)

Public API:
    EMBEDDERS, RERANKER, GENERATOR, BEST_CONFIG, RetrievalConfig, Retriever,
    strip_accents, lexical_norm, marker, rrf, top_n, system_ram

QUÉ GARANTIZA
-------------
Las funciones de recuperación son COPIA de `03_retrieval.py` (canales, normalización
léxica, RRF, reranker, filtro, entrega por presupuesto). Este módulo NO construye el índice:
lee `index/chunks.jsonl` y `index/parents.jsonl` de la Etapa 3, verifica en su manifiesto que
salieron del mismo `documents.jsonl`, y carga el embedder y el reranker en las REVISIONES
exactas que la Etapa 3 registró en `run_report.json`. Con las mismas revisiones, los mismos
textos y el mismo encoder, `store.cached_matrix` reusa las matrices de embeddings ya guardadas
en vez de recalcularlas. Cada etapa que lo use debería comprobar que reproduce los rankings
guardados en `results/03_retrieval.jsonl` (la Etapa 4 lo hace).
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

EMBEDDERS = {"full": ("BAAI/bge-m3", "", ""),
             "smoke": ("intfloat/multilingual-e5-small", "query: ", "passage: ")}
RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
GENERATOR = "qwen3:8b"           # solo su tokenizer, para contar los tokens entregados
EMBED_MAX_SEQ = 512
RERANK_MAX_LEN = 512
N_CANDIDATES = 100
RRF_K = 60
RERANK_TOP = 50
MAX_SCAN = 60

STOP = sorted({"".join(ch for ch in unicodedata.normalize("NFD", w) if unicodedata.category(ch) != "Mn")
               for w in "de la que el en y los se del las un por con no una su para es al lo como más".split()})
SUFFIXES = r"bis|ter|quater|quinquies|sexies|septies|octies"
CORE_NAMES = {
    "LEY-20744": [r"contrato de trabajo", r"\blct\b"],
    "LEY-24430": [r"constitucion"],
    "LEY-26994": [r"codigo civil y comercial", r"\bccyc\b"],
    "LEY-340": [r"codigo (?:civil )?de velez", r"velez sarsfield"],
    "LEY-24240": [r"defensa del consumidor"],
    "LEY-19550": [r"ley general de sociedades", r"ley de sociedades"],
}


@dataclass(frozen=True)
class RetrievalConfig:
    dense: bool = True
    prefix: bool = False
    lexical: bool = False
    rerank: bool = False
    parent: bool = False
    metadata_filter: bool = False
    budget_tokens: int = 3000


# La configuración elegida en D-016 (fila `+parent` de la Etapa 3).
BEST_CONFIG = RetrievalConfig(prefix=True, lexical=True, rerank=True, parent=True)


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", text) if unicodedata.category(ch) != "Mn")


def lexical_norm(text: str) -> str:
    t = strip_accents(text.lower())
    t = re.sub(r"(?<=\d)\s*[º°ª]", "", t)                     # 8º -> 8
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)                 # 24.240 -> 24240
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", t)                 # 1.000.000 (segunda pasada)
    t = re.sub(rf"\b(\d+)\s+({SUFFIXES})\b", r"\1\2", t)       # 8 bis -> 8bis
    t = re.sub(r"\barts?\.\s*", "articulo ", t)
    t = re.sub(r"\bn(?:ro\.?|[º°])\s*", " ", t)                # N° / Nro.
    return re.sub(r"[ \t]+", " ", t)


def marker(doc_id: str, section_id: str) -> str:
    return f"[{doc_id} · {section_id}]"


def rrf(ranked_lists: list[list[int]], k: int = RRF_K) -> list[int]:
    scores: dict[int, float] = {}
    for ranking in ranked_lists:
        for rank, idx in enumerate(ranking, start=1):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)


def top_n(scores: np.ndarray, n: int) -> list[int]:
    n = min(n, int(np.isfinite(scores).sum()))
    if n == 0:
        return []
    idx = np.argpartition(-scores, n - 1)[:n] if n < len(scores) else np.arange(len(scores))
    return [int(i) for i in idx[np.argsort(-scores[idx], kind="stable")] if np.isfinite(scores[i])]


def system_ram() -> str:
    """RAM libre de la máquina y la que ocupa este proceso, para ver dónde se llena."""
    import os

    import psutil

    vm = psutil.virtual_memory()
    rss = psutil.Process(os.getpid()).memory_info().rss
    return f"RAM libre {vm.available / 1e9:.1f} de {vm.total / 1e9:.1f} GB · este proceso {rss / 1e9:.1f} GB"


class Retriever:
    """El índice de la Etapa 3 cargado en memoria, con sus dos canales y el reranker."""

    def __init__(self):
        self.documents = []
        self.docs_by_id = {}
        self.children: list[dict] = []
        self.parents: dict[str, dict] = {}

    # --- carga ---------------------------------------------------------------------------------
    @classmethod
    def load(cls, art_dir: str | Path, *, smoke: bool = False) -> "Retriever":
        import environment
        import llm
        import schema
        import store
        from schema import Document

        self = cls()
        art = Path(art_dir)
        self.smoke = smoke
        self.documents = store.read_jsonl(art / "documents.jsonl", Document)
        self.docs_by_id = {d.doc_id: d for d in self.documents}
        corpus_sha = schema.documents_hash(self.documents)

        chunks, parents = art / "index" / "chunks.jsonl", art / "index" / "parents.jsonl"
        manifest = store.read_manifest(chunks)
        if manifest is None:
            raise FileNotFoundError(f"{chunks}: falta el índice. Corré primero la Etapa 3.")
        if manifest["spec"]["corpus_sha256"] != corpus_sha:
            raise store.ManifestMismatch("el índice de la Etapa 3 se construyó con otro documents.jsonl")
        store.check_manifest(chunks, manifest["spec"])
        store.check_manifest(parents, manifest["spec"])
        self.index_spec = manifest["spec"]
        self.children = store.read_jsonl(chunks)
        self.parents = {p["parent_id"]: p for p in store.read_jsonl(parents)}
        self.child_idx = {c["chunk_id"]: i for i, c in enumerate(self.children)}
        self.section_doc = {c["section_id"]: c["doc_id"] for c in self.children}
        self.doc_of_child = np.array([c["doc_id"] for c in self.children])
        self.plain_texts = [self._child_body(c) for c in self.children]
        self.prefixed_texts = [c["prefix"] + "\n" + t for c, t in zip(self.children, self.plain_texts)]

        # las revisiones exactas que usó la Etapa 3
        report = store.read_json(art / "run_report.json")["03_retrieval"]
        models = report["notes"]["models"]
        self.embedder_name, self.query_prefix, self.passage_prefix = EMBEDDERS["smoke" if smoke else "full"]
        if models["embedder"] != self.embedder_name or models["reranker"] != RERANKER:
            raise RuntimeError(f"la Etapa 3 usó otros modelos: {models}")
        self.embedder_rev, self.reranker_rev = models["embedder_revision"], models["reranker_revision"]
        self.index_key = report["notes"]["index"]["key"]

        from sentence_transformers import CrossEncoder, SentenceTransformer
        device = environment.device()
        self.embedder = SentenceTransformer(self.embedder_name, revision=self.embedder_rev, device=device)
        self.embedder.max_seq_length = EMBED_MAX_SEQ
        if device == "cuda":
            self.embedder.half()
        self.reranker = CrossEncoder(RERANKER, revision=self.reranker_rev, max_length=RERANK_MAX_LEN,
                                     device=device)
        encoder_spec = {"model": self.embedder_name, "revision": self.embedder_rev,
                        "max_seq_length": EMBED_MAX_SEQ, "dtype": "fp16" if device == "cuda" else "fp32",
                        "normalize": True, "passage_prefix": self.passage_prefix}
        ids = [c["chunk_id"] for c in self.children]
        self.M_plain = store.cached_matrix("children-plain", encoder_spec, ids, self.plain_texts,
                                           self._encode_passages, art_dir=art)
        self.M_prefix = store.cached_matrix("children-prefix", encoder_spec, ids, self.prefixed_texts,
                                            self._encode_passages, art_dir=art)

        import bm25s
        import Stemmer
        self._stemmer = Stemmer.Stemmer("spanish")
        self._bm25s = bm25s
        self.bm25_plain, self.bm25_prefix = bm25s.BM25(), bm25s.BM25()
        self.bm25_plain.index(self._lex_tokens(self.plain_texts), show_progress=False)
        self.bm25_prefix.index(self._lex_tokens(self.prefixed_texts), show_progress=False)

        self.families: dict[str, set[str]] = defaultdict(set)
        for d in self.documents:
            self.families[d.doc_id].add(d.doc_id)
            for target in getattr(d.metadata, "modifies", None) or []:
                self.families[target].add(d.doc_id)
        self.n_gen = lambda text: llm.count_tokens(text, GENERATOR)
        print(f"recuperador de la Etapa 3: {len(self.children):,} hijos, {len(self.parents):,} padres, "
              f"índice {self.index_key}, {self.embedder_name}@{self.embedder_rev[:10]} · {system_ram()}")
        return self

    def release_models(self) -> None:
        """Libera el embedder, el reranker, las matrices y BM25 (RAM y VRAM).

        Después de esto `retrieve` ya no funciona, pero `passage`, `section_passages` y
        `deliver` sí (solo necesitan los documentos y el índice). Se llama antes de cargar el
        generador: en Colab (~13 GB de RAM) el recuperador y Ollama con qwen3:8b no entran juntos.
        """
        import environment

        for name in ("embedder", "reranker", "M_plain", "M_prefix", "bm25_plain", "bm25_prefix",
                     "plain_texts", "prefixed_texts"):
            setattr(self, name, None)
        environment.free_gpu()
        print(f"recuperador liberado · {system_ram()}")

    def _child_body(self, c: dict) -> str:
        return self.docs_by_id[c["doc_id"]].text[c["start"]:c["end"]].strip()

    def _parent_body(self, p: dict) -> str:
        return self.docs_by_id[p["doc_id"]].text[p["start"]:p["end"]].strip()

    def _encode_passages(self, texts: list[str]):
        return self.embedder.encode([self.passage_prefix + t for t in texts], batch_size=32,
                                    normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)

    def _encode_query(self, text: str) -> np.ndarray:
        return self.embedder.encode([self.query_prefix + text], normalize_embeddings=True,
                                    convert_to_numpy=True, show_progress_bar=False)[0].astype(np.float32)

    def _lex_tokens(self, texts: list[str], return_ids: bool = True):
        return self._bm25s.tokenize([lexical_norm(t) for t in texts], stopwords=STOP, stemmer=self._stemmer,
                                    token_pattern=r"(?u)\b\w+\b", return_ids=return_ids, show_progress=False)

    def _bm25_scores(self, index, query: str) -> np.ndarray:
        tokens = [t for t in self._lex_tokens([query], return_ids=False)[0] if t in index.vocab_dict]
        if not tokens:
            return np.zeros(len(self.children), dtype=np.float32)
        return np.asarray(index.get_scores(tokens), dtype=np.float32)

    # --- recuperación ---------------------------------------------------------------------------
    def parse_filter(self, question: str) -> set[str] | None:
        q = lexical_norm(question)
        named = {core for core, pats in CORE_NAMES.items() if any(re.search(p, q) for p in pats)}
        for num in re.findall(r"\bley\s+(\d{3,5})\b", q):
            if f"LEY-{num}" in self.docs_by_id:
                named.add(f"LEY-{num}")
        if not named:
            return None
        return set().union(*(self.families[n] for n in named))

    def retrieve(self, query: str, cfg: RetrievalConfig) -> dict:
        if self.embedder is None:
            raise RuntimeError("los modelos del recuperador se liberaron (release_models): "
                               "recuperá antes de liberarlos")
        if not (cfg.dense or cfg.lexical):
            raise RuntimeError("a row needs at least one channel")
        mask = None
        if cfg.metadata_filter:
            allowed = self.parse_filter(query)
            if allowed is not None:
                mask = np.isin(self.doc_of_child, list(allowed))
        channels: dict[str, list[int]] = {}
        top_dense = None
        if cfg.dense:
            s = (self.M_prefix if cfg.prefix else self.M_plain) @ self._encode_query(query)
            if mask is not None:
                s = np.where(mask, s, -np.inf)
            channels["dense"] = top_n(s, N_CANDIDATES)
            top_dense = float(s[channels["dense"][0]]) if channels["dense"] else None
        if cfg.lexical:
            s = self._bm25_scores(self.bm25_prefix if cfg.prefix else self.bm25_plain, query)
            s = np.where(s > 0, s, -np.inf)
            if mask is not None:
                s = np.where(mask, s, -np.inf)
            channels["bm25"] = top_n(s, N_CANDIDATES)
        order = rrf(list(channels.values())) if len(channels) > 1 else next(iter(channels.values()))
        channels["fused"] = order
        top_rerank = None
        if cfg.rerank and order:
            head = order[:RERANK_TOP]
            texts = self.prefixed_texts if cfg.prefix else self.plain_texts
            scores = self.reranker.predict([(query, texts[i]) for i in head], show_progress_bar=False)
            ranked = [head[i] for i in np.argsort(-np.asarray(scores), kind="stable")]
            order = ranked + order[RERANK_TOP:]
            top_rerank = float(np.max(scores))
            channels["rerank"] = ranked
        units, seen = [], set()
        for i in order:
            c = self.children[i]
            uid = c["parent_id"] if cfg.parent else c["chunk_id"]
            if uid not in seen:
                seen.add(uid)
                units.append(uid)
        sections = list(dict.fromkeys(self.children[i]["section_id"] for i in order))
        return {"units": units, "order": order, "sections": sections, "channels": channels,
                "top_dense": top_dense, "top_rerank": top_rerank}

    def passage(self, uid: str, parent: bool) -> dict:
        """Un pasaje listo para el prompt: marcador + texto, con sus tokens del generador."""
        if parent:
            p = self.parents[uid]
            body, tokens = self._parent_body(p), p["gen_tokens"]
        else:
            p = self.children[self.child_idx[uid]]
            body, tokens = self._child_body(p), p["gen_tokens"]
        return {"unit_id": uid, "doc_id": p["doc_id"], "section_id": p["section_id"],
                "text": marker(p["doc_id"], p["section_id"]) + "\n" + body, "tokens": tokens}

    def section_passages(self, section_id: str) -> list[dict]:
        """Los padres de una sección, en orden (para la fila oráculo)."""
        return [self.passage(pid, True) for pid, p in self.parents.items() if p["section_id"] == section_id]

    def deliver(self, units: list[str], cfg: RetrievalConfig) -> tuple[list[dict], int]:
        """Igual que en la Etapa 3: en orden, salteando lo que no entra en el presupuesto."""
        delivered, used = [], 0
        for uid in units[:MAX_SCAN]:
            item = self.passage(uid, cfg.parent)
            if used + item["tokens"] > cfg.budget_tokens:
                continue
            delivered.append(item)
            used += item["tokens"]
        return delivered, used
