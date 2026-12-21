"""Run from the project directory with streamlit run demo/app.py."""
import os
import re
from html import escape as esc

import plotly.graph_objects as go
import streamlit as st
from dataset import DOCUMENTS, CASES

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
st.set_page_config(page_title="RAG 检索实验室", layout="wide")
ORANGE, BLUE, GREEN = "#D97706", "#2563EB", "#059669"
st.markdown("""
<style>
.stMainBlockContainer {padding: 2.8rem 3.6vw 4rem; max-width:1680px}
[data-testid="stSidebarUserContent"] {padding-top:2.6rem}
[data-testid="stHeader"] {height:2.25rem; background:transparent}
.stApp {font-family:"PingFang SC","Microsoft YaHei",sans-serif}
.stApp p, .stApp input, .stApp button p {font-size:17px}
.stTabs [role=tab] p {font-size:20px;font-weight:650}
.stTabs [role=tablist] {gap:2.3rem;margin-bottom:12px}
.stApp h1 {font-size:34px;letter-spacing:0;padding:0 0 6px}
.stApp h2 {font-size:23px;padding:0 0 6px}
.panel,.hit {background:white;color:#0f172a;border:1px solid #e2e8f0;
 border-radius:10px;padding:18px 21px;font-size:17px;line-height:1.65}
.hit {padding:14px 16px;margin-bottom:12px;min-height:147px}
.step,.method {font-size:20px;font-weight:650;margin-bottom:9px;line-height:1.4}
.method {border-top:5px solid var(--c);padding:12px 0 1px}
small,.muted {color:#475569;font-size:15px;font-weight:400}
.label {font-size:15px;font-weight:650;color:#2563eb;display:block;margin-top:10px}
.score {display:flex;justify-content:space-between;align-items:center;gap:5px;
 font-variant-numeric:tabular-nums;font-size:16px;font-weight:600;color:#334155}
.hit strong {font-size:18px;display:block;line-height:1.45;margin:6px 0}
mark {background:#fef3c7;color:#92400e;padding:0 1px;border-radius:3px}
.rail {height:7px;background:#e2e8f0;margin:10px 0;border-radius:5px}
.rail i {display:block;background:#2563eb;height:100%;border-radius:5px}
.snip {display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.ctx {background:#eff6ff;padding:9px 13px;border-left:3px solid #2563eb;margin:6px 0}
@media(min-width:761px){.hit {height:164px;overflow:auto}}
@media(max-width:1000px){.stApp button p {font-size:15px}.stTabs [role=tab] p{font-size:17px}}
</style>""", unsafe_allow_html=True)


@st.cache_resource(show_spinner="正在加载中文模型，建立 15 条文档的索引…")
def index():
    from retriever import HybridRetriever
    return HybridRetriever()


def fill(key, case):
    st.session_state[key] = CASES[case-1][0]


def highlight(text, terms):
    if not terms:
        return esc(text)
    pattern = "(" + "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)) + ")"
    chunks = re.split(pattern, text, flags=re.I)
    return "".join(f"<mark>{esc(x)}</mark>" if i % 2 else esc(x)
                   for i, x in enumerate(chunks))


def panel(title, text, color=BLUE):
    st.html(f'<div class="panel"><div class="step" style="color:{color}">{title}</div>{text}</div>')


SYSTEM = "请仅依据下列手册片段回答问题。逐条标注 [来源: DOC-XX]，证据不足时请明确说明。"


def generate(query, docs, settings):
    # The offline response is extractive. Never invent a missing rule or cite an unseen document.
    context = [f"[{d['id']}] {d['title']}\n{d['content']}" for d in docs]
    prompt = "检索上下文\n" + "\n\n".join(context) + "\n\n用户问题\n" + query
    if settings:
        from openai import OpenAI
        base, key, model = settings
        with OpenAI(base_url=base, api_key=key or "local", timeout=25, max_retries=0) as client:
            response = client.chat.completions.create(model=model, messages=[
                {"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}])
        answer = response.choices[0].message.content
        if not answer:
            raise ValueError("empty response")
        return answer
    main, extra = docs
    return (f"主要依据为《{main['title']}》\n{main['content']} [来源: {main['id']}]\n\n"
            f"另见《{extra['title']}》\n{extra['content'].split('。')[0]}。 [来源: {extra['id']}]")


def render_pipeline(query, k, settings, clicked):
    if not query:
        st.info("请输入问题。")
        return
    rows = index().hybrid(query, k)[:2]
    docs = [r["doc"] for r in rows]
    panel("Step 1 · 用户提问", esc(query))
    st.html('<div class="step">Step 2 · 混合检索命中</div>')
    for col, r in zip(st.columns(2), rows):
        d = r["doc"]
        with col:
            panel(f"{d['id']}　{d['title']}", f'<b>RRF {r["rrf_score"]:.6f}</b>　'
                  f'<small>BM25 #{r["bm25_rank"]} + Dense #{r["dense_rank"]}</small>'
                  f'<br>{esc(d["content"])}', GREEN)
    blocks = "".join(f'<div class="ctx">[{d["id"]}] {d["title"]}<br>{esc(d["content"])}</div>'
                     for d in docs)
    panel("Step 3 · Prompt 组装", f'<b class="label">System Prompt</b>{SYSTEM}'
          f'<b class="label">检索上下文</b>{blocks}<b class="label">用户问题</b>{esc(query)}')
    cache_key = (query, k, tuple(d["id"] for d in docs), settings[0], settings[2]) if settings else None
    mode = "离线摘录"
    if settings and clicked:
        st.session_state.pop("online_answer", None)
        try:
            with st.spinner("正在请求模型…"):
                st.session_state.online_answer = (cache_key, generate(query, docs, settings))
        except Exception:
            st.warning("在线生成失败，已切回本次离线摘录。请核对地址、密钥和模型名。")
    cached = st.session_state.get("online_answer")
    if settings and cached and cache_key == cached[0]:
        answer, mode = cached[1], "在线回答"
    else:
        answer = generate(query, docs, None)
    body = esc(answer).replace("\n", "<br>")
    if mode == "在线回答":
        body += "<br><small>提供给模型的资料：" + "、".join(d["id"] for d in docs) + "</small>"
    panel(f"Step 4 · 模型生成　{mode}", body, GREEN)


def hit_card(r, method, k):
    d = r["doc"]
    rank, score = r[method+"_rank"], r[method+"_score"]
    title = esc(d["title"])
    if method == "bm25":
        terms = r["matched_terms"]
        title = highlight(d["title"], terms)
        content = d["content"]
        start = max(0, min([content.lower().find(t) for t in terms if t in content.lower()] or [0])-6)
        detail = '<div class="muted snip">' + ("…" if start else "") + highlight(content[start:], terms) + "</div>"
        value = f"{score:.3f}"
    elif method == "dense":
        detail = (f'<div class="rail"><i style="width:{max(0,min(100,score*100))}%"></i></div>'
                  f'<small>余弦相似度　{score:.4f}</small>')
        value = f"{score:.4f}"
    else:
        detail = (f'<div class="muted">BM25 #{r["bm25_rank"]} + Dense #{r["dense_rank"]}'
                  f' → <b style="color:#047857">RRF #{rank}</b></div>'
                  f'<small>1 / {k+r["bm25_rank"]} + 1 / {k+r["dense_rank"]}</small>')
        value = f"{score:.6f}"
    return (f'<div class="hit"><div class="score"><span>#{rank}　{d["id"]}</span>'
            f'<span>{value}</span></div><strong>{title}</strong>{detail}</div>')


def chart(rows, k):
    fig = go.Figure()
    for name, color in [("BM25", ORANGE), ("Dense", BLUE)]:
        ranks = [r[name.lower()+"_rank"] for r in rows]
        fig.add_bar(name=name, marker_color=color, orientation="h",
                    y=[r["doc"]["title"] for r in rows], x=[1/(k+n) for n in ranks],
                    customdata=ranks, texttemplate="%{x:.6f}", textposition="inside",
                    insidetextanchor="middle", textfont=dict(color="white", size=16),
                    hovertemplate=name+" #%{customdata}　贡献 %{x:.7f}<extra></extra>")
    fig.update_layout(template="plotly_white", paper_bgcolor="#F8FAFC",plot_bgcolor="#F8FAFC",barmode="stack", height=400, bargap=.32, font_size=16,
                      margin=dict(l=0,r=8,t=40,b=5), legend=dict(orientation="h",y=1.16,traceorder="normal"),
                      yaxis=dict(autorange="reversed"), xaxis_title="RRF 得分")
    st.plotly_chart(fig, theme=None, width="stretch", config={"displayModeBar": False})


with st.sidebar:
    st.header("检索设置")
    k = st.slider("RRF 平滑参数 k", 10, 100, 60, 5)
    st.caption("k 越大，相邻名次的贡献越接近。")
    top = st.selectbox("实验室显示数量 Top-K", [3,5,10,15], index=1)
    with st.expander("知识库预览（15 条）"):
        for doc in DOCUMENTS:
            st.markdown(f"**{doc['id']}　{doc['title']}**")
            st.caption(doc["category"])
            st.write(doc["content"])
    with st.expander("在线 LLM 配置（可选）"):
        online = st.toggle("启用在线生成", value=False)
        st.caption("仅在启用并点击运行时，才会将问题和前两条资料发送给所填服务。")
        base = st.text_input("base_url", "https://api.openai.com/v1")
        key = st.text_input("api_key", type="password")
        model = st.text_input("model", "gpt-4o-mini")
    st.caption("BAAI/bge-small-zh-v1.5　·　CPU")
    st.caption("教学模拟手册，命令与配额仅供示例。")

st.title("RAG 检索实验室")
pipeline, lab = st.tabs(["全流程透视", "检索实验室"])
with pipeline:
    st.session_state.setdefault("pipeline_query", CASES[2][0])
    a, b, c = st.columns([5,2,2], vertical_alignment="bottom")
    q = a.text_input("用户问题", key="pipeline_query").strip()
    b.button("填入 Case 3: GPU 申请", on_click=fill, args=("pipeline_query",3), width="stretch")
    clicked = c.button("运行 RAG 全流程", type="primary", width="stretch")
    st.caption("在线模式待提交，点击运行后请求模型。" if online else "离线模拟模式　系统按原文摘录回答，无需调用外部 API。")
    if clicked or "last_query" not in st.session_state:
        st.session_state.last_query = q
    if q != st.session_state.last_query:
        st.info("问题已更改。点击运行以更新下方结果。")
    render_pipeline(st.session_state.last_query, k, (base,key,model) if online else None, clicked)

with lab:
    st.session_state.setdefault("lab_query", CASES[0][0])
    a,b,c = st.columns([4,3,2.5], vertical_alignment="bottom")
    query = a.text_input("检索问题（回车更新）", key="lab_query").strip()
    b.button("Case 1: 精确错误码 (ERR-8042)", on_click=fill, args=("lab_query",1), width="stretch")
    c.button("Case 2: 口语化联网故障", on_click=fill, args=("lab_query",2), width="stretch")
    if query:
        rows = index().hybrid(query, k)
        for col, (name, title, sub, color) in zip(st.columns(3), [
            ("bm25","BM25","稀疏统计特征",ORANGE),
            ("dense","Dense Vector","稠密语义 + KNN",BLUE),
            ("rrf","Hybrid RRF","多路集成",GREEN)]):
            ordered = sorted(rows, key=lambda r: r[name+"_rank"])
            col.html(f'<div class="method" style="--c:{color}">{title}　<small>{sub}</small></div>'
                     + "".join(hit_card(r,name,k) for r in ordered[:top]))
        st.header("混合检索前五名的得分构成")
        st.write(f"每一路贡献 1 / ({k} + 名次)。将鼠标移到色块上可查看原始名次。")
        chart(rows[:5], k)
        from projection import projection
        st.header("高维语义空间 3D 投影（PCA 降维）")
        fig, variance = projection(index(), query, rows)
        st.write(f"前三个主成分保留 {variance:.1%} 的方差。虚线连接原始向量空间的 Dense 前三名，图中距离仅供参考。")
        st.plotly_chart(fig, key="pca", theme=None, width="stretch",
                        config={"displaylogo": False, "scrollZoom": False})
        st.markdown("**Case 1 · 字面漂移**　通用日志与编译诊断排在前两名，含精确编号的 DOC-01 排第三。  "
                    "\n**Case 2 · 语义聚合**　“上不去网”与无线认证故障语义相近，DOC-02 在向量检索中排第一。")
    else:
        st.info("输入问题，或选择右侧案例。")
