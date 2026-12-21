"""Run from the command line to refresh the measured slide data."""
import json
from pathlib import Path
import numpy as np
from dataset import CASES, DOCUMENTS
from retriever import HybridRetriever, tokenize


def test_retrieval():
    assert len({d["id"] for d in DOCUMENTS}) == len(DOCUMENTS) == 15
    assert all(80 <= len(d["content"]) <= 120 for d in DOCUMENTS)
    assert sum("ERR-8042" in str(d) for d in DOCUMENTS) == 1
    assert all(t not in str(DOCUMENTS[1]) for t in ("电脑", "上不去网", "连不上"))
    assert "err-8042" in tokenize(CASES[0][0])
    engine = HybridRetriever()
    assert np.allclose(np.linalg.norm(engine.vectors, axis=1), 1)
    report = []
    for n, (query, target) in enumerate(CASES, 1):
        print(f"\nCase {n}  {query}  {target}")
        rows = engine.hybrid(query)
        assert len(rows) == 15
        for r in rows:
            assert r["rrf_score"] == 1/(60+r["bm25_rank"]) + 1/(60+r["dense_rank"])
        hit = next(r for r in rows if r["doc"]["id"] == target)
        ranks = []
        for method in ("bm25", "dense", "rrf"):
            key = method + "_rank"
            ranks.append(hit[key])
            first = sorted(rows, key=lambda r: r[key])[:3]
            print(f"{method:6} 目标 #{hit[key]}  ", "  ".join(
                f"#{r[key]} {r['doc']['title']} ({r[method+'_score']:.6f})" for r in first))
        report.append(dict(query=query, target=target, ranks=ranks, results=rows))
    a, b, c = [row["ranks"] for row in report]
    assert a[0] == a[2] == 1 and a[1] >= 3, a
    assert b[0] >= 2 and b[1:] == [1, 1], b
    assert c == [1, 1, 1], c
    if __name__ == "__main__":
        Path(__file__).with_name("results.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    print("全部通过。")


if __name__ == "__main__":
    test_retrieval()
