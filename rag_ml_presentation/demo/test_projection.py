"""Regression checks: project the current vectors, keep labels on original ranks."""
import numpy as np
from dataset import CASES
from projection import projection
from retriever import HybridRetriever


def test_projection():
    e = HybridRetriever()
    for query, target in CASES + [("如何办理门禁卡？", None)]:
        rows = e.hybrid(query)
        fig, variance = projection(e, query, rows)
        assert 0 < variance < 1
        paths = [tr for tr in fig.data if tr.mode == 'lines']
        assert len(paths) == 3
        assert sum(len(tr.x) for tr in fig.data if tr.mode == 'markers') == 16
        positions = {tr.marker.symbol: tr for tr in fig.data if tr.mode == 'markers'}
        if target:
            assert positions['diamond'].text[0].startswith(target)
        else:
            assert 'diamond' not in positions
        labels = fig.layout.scene.annotations
        assert labels[-1].text == '★'
        for rank, (tr, hit) in enumerate(zip(paths, e.dense(query))):
            assert hit['doc']['id'] in labels[rank].text
            assert f"{hit['dense_score']:.4f}" in labels[rank].text
            for axis in "xyz":
                assert np.isclose(tr[axis][0], labels[-1][axis])
                assert np.isclose(tr[axis][1], labels[rank][axis])
        print(query, f"{variance:.1%}", "OK")


if __name__ == '__main__':
    test_projection()
