"""Project for display only. Retrieval always uses the original BGE vectors."""
import numpy as np
import plotly.graph_objects as go
from sklearn.decomposition import PCA
from dataset import CASES

BLUE, GREEN, RED = "#2563EB", "#059669", "#DC2626"


def projection(engine, query, rows):
    matrix = np.vstack([engine.vectors, engine.query_vector(query)])
    pca = PCA(n_components=3)
    xyz = pca.fit_transform(matrix)
    q = xyz[-1]
    target = dict(CASES).get(query)
    points = {d["id"]: xyz[i] for i, d in enumerate(engine.docs)}
    top = sorted(rows, key=lambda r: r["dense_rank"])[:3]
    fig = go.Figure()
    labels = []

    def point(v):
        return dict(zip("xyz", map(float, v)))

    for hit in top:
        name = hit["doc"]["id"]
        v = points[name]
        c = GREEN if name == target else BLUE
        fig.add_trace(go.Scatter3d(
            **{a: [q[i], v[i]] for i, a in enumerate("xyz")},
            mode="lines", line=dict(color=c, width=6, dash="longdash"),
            showlegend=False, hoverinfo="skip"))
        # Offset labels in screen pixels, leaving projected coordinates untouched.
        offsets = [(104, -10), (-85, -36), (-70, 48)]
        if target == "DOC-02":
            offsets = [(-70, -56), (100, 30), (-70, 53)]
        ax, ay = offsets[hit["dense_rank"]-1]
        labels.append(dict(**point(v), text=f"<b>{name}</b>   {hit['dense_score']:.4f}",
                           font=dict(size=18, color=c), bgcolor="rgba(255,255,255,.94)",
                           borderpad=3, ax=ax, ay=ay, arrowhead=0, arrowcolor=c))
    for special in [False, True]:
        group = [r for r in rows if (r["doc"]["id"] == target) == special]
        if not group:
            continue
        coords = np.array([points[r["doc"]["id"]] for r in group])
        fig.add_trace(go.Scatter3d(
            x=coords[:, 0], y=coords[:, 1], z=coords[:, 2], mode="markers",
            name="目标文档" if special else "普通文档",
            marker=dict(size=11 if special else 7, color=GREEN if special else "#93C5FD",
                        symbol="diamond" if special else "circle",
                        line=dict(color="#047857" if special else "#3B82F6", width=1)),
            text=[f"{r['doc']['id']}　{r['doc']['title']}<br>Dense #{r['dense_rank']}　"
                  f"余弦相似度 {r['dense_score']:.4f}" for r in group],
            hovertemplate="%{text}<extra></extra>"))
    # Scatter3d lacks a star marker. A 3D annotation follows the exact query
    # coordinates on rotation and zoom, using a filled five-point Unicode star.
    labels.append(dict(**point(q), text="★", font=dict(size=40, color=RED),
                       showarrow=False, xanchor="center", yanchor="middle"))
    fig.add_trace(go.Scatter3d(x=[q[0]], y=[q[1]], z=[q[2]], mode="markers",
                               showlegend=False, marker=dict(size=4,color=RED),
                               hovertext=[query], hovertemplate="%{hovertext}<extra></extra>"))
    axis = dict(showbackground=True, backgroundcolor="#EFF5FD", gridcolor="#CBD5E1",
                zeroline=False, showticklabels=False, nticks=6)
    axes = {a+"axis": dict(**axis, title=dict(text=f"PC{i+1}",font=dict(size=16)))
            for i,a in enumerate("xyz")}
    eye = dict(x=-1.63,y=-1.02,z=1.15) if target == "DOC-01" else dict(x=1.42,y=-1.35,z=1.03)
    fig.update_layout(
        height=580, template="plotly_white", paper_bgcolor="white", uirevision=query,
        margin=dict(l=0,r=0,t=0,b=0), font=dict(size=17,color="#334155"),
        scene=dict(**axes, annotations=labels, dragmode="orbit",
                   aspectmode="data", camera=dict(eye=eye)),
        showlegend=False)
    legend = "●  普通文档"
    for i,(s,c) in enumerate([(legend,"#4285D9"),("◆  目标文档",GREEN),("★  当前问题",RED)]):
        if i == 1 and not target:
            continue
        fig.add_annotation(x=.025,y=.955-.073*i,xref="paper",yref="paper",
                           xanchor="left",yanchor="top",text=s,font=dict(color=c,size=18),
                           showarrow=False)
    return fig, float(pca.explained_variance_ratio_.sum())
