"""Exact search on a small corpus. No query-specific weights or boosts."""
from functools import lru_cache
import logging
import re
import jieba
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from dataset import DOCUMENTS

MODEL = "BAAI/bge-small-zh-v1.5"
REV = "7999e1d3359715c523056ef9478215996d62a620"
jieba.setLogLevel(logging.WARNING)
STOP = set("的 了 怎么 怎么办 如何 请 在 与 和 是 时".split())


def tokenize(text):
    terms = []
    for part in re.findall(r"[a-z0-9]+(?:[.-][a-z0-9]+)*|[一-鿿]+", text.lower()):
        terms.extend(jieba.lcut(part, HMM=False) if part[0] >= "一" else [part])
    return [w for w in terms if w not in STOP]


def load_encoder():
    # A warmed machine must not wait on a Hub request, even with Wi-Fi enabled.
    try:
        return SentenceTransformer(MODEL, revision=REV, device="cpu", local_files_only=True)
    except (OSError, ValueError):
        return SentenceTransformer(MODEL, revision=REV, device="cpu")


class HybridRetriever:
    def __init__(self, docs=DOCUMENTS):
        self.docs = docs
        texts = [d["title"] + "。 " + d["content"] for d in docs]
        self.tokens = list(map(tokenize, texts))
        self.index = BM25Okapi(self.tokens)
        self.model = load_encoder()
        self.vectors = self.encode(texts)

    def encode(self, texts):
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False,
                                 convert_to_numpy=True)

    def bm25(self, query):
        terms = tokenize(query)
        scores = self.index.get_scores(terms)
        return [dict(doc=self.docs[i], bm25_score=float(scores[i]),
                     matched_terms=sorted(set(terms).intersection(self.tokens[i])))
                for i in np.argsort(-scores, kind="stable")]

    @lru_cache(maxsize=128)
    def query_vector(self, query):
        return self.encode([query])[0]

    def dense(self, query):
        scores = self.vectors @ self.query_vector(query)
        return [dict(doc=self.docs[i], dense_score=float(scores[i]))
                for i in np.argsort(-scores, kind="stable")]

    def hybrid(self, query, k=60):
        if k < 0:
            raise ValueError("k 必须非负")
        rows = {}
        for name, hits in [("bm25", self.bm25(query)), ("dense", self.dense(query))]:
            for rank, hit in enumerate(hits, 1):
                row = rows.setdefault(hit["doc"]["id"], {})
                row.update(hit)
                row[name + "_rank"] = rank
        for r in rows.values():
            r["rrf_score"] = 1/(k+r["bm25_rank"]) + 1/(k+r["dense_rank"])
        result = sorted(rows.values(), key=lambda r: (-r["rrf_score"], r["doc"]["id"]))
        for rank, r in enumerate(result, 1):
            r["rrf_rank"] = rank
        return result
