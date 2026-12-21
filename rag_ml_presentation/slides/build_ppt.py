"""Build a 10-slide PowerPoint with editable text, table and speaker notes."""
import os
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
from generate_charts import HERE, ASSETS, FONT, BG, INK, GRAY, EDGE, O, B, G, R, data, generate

deck=Presentation()
deck.slide_width,deck.slide_height=12192000,I(7.5)
deck.core_properties.title="RAG 背后的机器学习：从统计特征到混合检索"
deck.core_properties.author="郑宇璠、林锦瀚"
WHITE="#FFFFFF"
RAG="Lewis 等，Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks，https://arxiv.org/abs/2005.11401"
BM="Robertson 与 Zaragoza，The Probabilistic Relevance Framework: BM25 and Beyond，https://doi.org/10.1561/1500000019"
BGE="BAAI，bge-small-zh-v1.5 模型卡，https://huggingface.co/BAAI/bge-small-zh-v1.5"
RRF="Cormack、Clarke 与 Buettcher，SIGIR 2009，https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf"
SB="Reimers 与 Gurevych，Sentence-BERT，https://arxiv.org/abs/1908.10084"
EXP="配套实验 demo/results.json，demo/test_retrieval.py 在 15 条模拟手册上运行的结果，k = 60。"


def rgb(s):
    return RGBColor.from_string(s.lstrip("#"))


def style(run,sz,c,bold):
    f=run.font
    f.name,f.size,f.bold,f.color.rgb=FONT,Pt(sz),bold,rgb(c)
    props=run._r.get_or_add_rPr()
    props.set("lang","zh-CN")
    ea=OxmlElement("a:ea")
    ea.set("typeface",FONT)
    props.append(ea)


def txt(x,y,w,h,s,sz=16,c=INK,bold=False,center=False,role=None):
    shape=slide.shapes.add_textbox(I(x),I(y),I(w),I(h))
    shape.name=role or ("Panel heading" if bold and sz>=18 else s[:22])
    frame=shape.text_frame
    frame.auto_size=MSO_AUTO_SIZE.NONE
    frame.word_wrap=False
    frame.vertical_anchor=MSO_ANCHOR.MIDDLE
    frame.margin_left=frame.margin_right=frame.margin_top=frame.margin_bottom=0
    for n,line in enumerate(s.split("\n")):
        p=frame.add_paragraph() if n else frame.paragraphs[0]
        p.alignment=PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        p.line_spacing=Pt(sz*1.48)
        p.space_before=p.space_after=Pt(0)
        r=p.add_run()
        r.text=line
        style(r,sz,c,bold)
    return shape


def card(x,y,w,h,color=EDGE,fill=WHITE):
    shape=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,I(x),I(y),I(w),I(h))
    shape.name="内容背景"
    shape.shadow.inherit=False
    shape.fill.solid()
    shape.fill.fore_color.rgb=rgb(fill)
    shape.line.color.rgb=rgb(color)
    shape.line.width=Pt(1)


def pic(name,x,y,w):
    image=slide.shapes.add_picture(str(ASSETS/(name+".png")),I(x),I(y),width=I(w))
    image.name=name


def page(title=None,sub=None):
    global slide
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb=rgb(BG)
    if title:
        txt(.61,.36,12.1,.62,title,30,INK,True,role="Title")
        if sub:
            txt(.64,1.08,12,.41,sub,16,GRAY,role="Subtitle")
        if len(deck.slides)==10:
            number()


def number():
    num=txt(12.11,6.71,.46,.28,str(len(deck.slides)),13,GRAY,False,True,"页码")
    run=num.text_frame.paragraphs[0].runs[0]._r
    run.tag=qn("a:fld")
    run.set("type","slidenum")
    run.set("id","{1AF12A6C-690B-43F1-91EA-A8F70F926F1A}")


def notes(cues,*sources):
    frame=slide.notes_slide.notes_text_frame
    frame.clear()
    def line(s,head=False,first=False):
        p=frame.paragraphs[0] if first else frame.add_paragraph()
        if not s:
            return
        if not head:
            props=p._p.get_or_add_pPr()
            props.set("marL","228600")
            props.set("indent","-190500")
            b=OxmlElement("a:buChar")
            b.set("char","•")
            props.append(b)
        r=p.add_run()
        r.text=s
        style(r,14,INK,head)
    line("演讲提示",True,True)
    for s in cues:
        line(s)
    if sources:
        line("")
        line("")
        line("资料来源",True)
        for s in sources:
            line(s)


def heading(x,y,w,s,c=INK):
    txt(x,y,w,.43,s,19,c,True)


def pair(x,y,w,title,body,c):
    card(x,y,w,2.20)
    heading(x+.31,y+.25,w-.52,title,c)
    txt(x+.31,y+.89,w-.5,1,body,16,GRAY)


def takeaway(body):
    card(.62,6.57,12.09,.61,"#D0E4FA","#EAF3FF")
    txt(.84,6.65,1.12,.40,"核心结论",15,B,True)
    txt(2.03,6.65,10.02,.40,body,14.5,INK,True)
    number()


def table(content, widths, x, y, height, size=14, ranking=False):
    t=slide.shapes.add_table(len(content),len(widths),I(x),I(y),I(sum(widths)),I(height)).table
    for i,w in enumerate(widths):
        t.columns[i].width=I(w)
    for a,row in enumerate(content):
        for b,value in enumerate(row):
            cell=t.cell(a,b)
            cell.fill.solid()
            cell.fill.fore_color.rgb=rgb(INK if a==0 else WHITE)
            cell.vertical_anchor=MSO_ANCHOR.MIDDLE
            cell.margin_left=cell.margin_right=I(.025)
            p=cell.text_frame.paragraphs[0]
            p.alignment=PP_ALIGN.CENTER
            r=p.add_run()
            r.text=value
            style(r,size,WHITE if a==0 else (R if ranking and b and value!="#1" else INK),a==0 or b==0 or ranking)
            for side in ("L","R","T","B"):
                ln=OxmlElement("a:ln"+side)
                ln.set("w","10000")
                fill=OxmlElement("a:solidFill")
                col=OxmlElement("a:srgbClr")
                col.set("val",EDGE[1:])
                fill.append(col)
                ln.append(fill)
                cell._tc.get_or_add_tcPr().append(ln)


def build():
    generate()
    rows=data()[:2]
    page()
    pic("cover",13+1/3-6.55,0,6.55)
    txt(.7,2.29,6.04,1.38,"RAG 背后的机器学习：\n从统计特征到混合检索",32,INK,True,role="Title")
    txt(.73,3.99,6.03,.49,"大模型时代，经典机器学习如何解决“找不准”的难题",16,GRAY,role="Subtitle")
    txt(.73,6.49,6.3,.42,"配套交付：离线交互 Demo 源码 + 带讲解演示视频",13.5,GRAY)
    txt(.73,5.96,6.45,.5,"机器学习课程汇报  |  汇报人："+os.getenv("PRESENTER","郑宇璠、林锦瀚")+"  |  2026",15,GRAY)
    notes(["先问大家，查一个错误码和描述一次断网，哪种问题更适合搜关键词？",
           "今天固定同一份手册，观察改变文本表示之后，正确文档为什么会换位置。"],EXP)

    page("为什么大模型与 Agent 离不开 RAG？","检索增强生成（RAG）让模型在回答前查阅外部资料，给出的结论也能追溯到原文")
    for x,title,c,items in [
        (.62,"只靠模型记忆，哪里会出错？",R,[
            ("幻觉","模型可能编出一条听起来合理的审批流程。"),
            ("知识过时","训练结束后调整的配额，模型可能仍按旧值回答。"),
            ("缺少私有数据","校内手册里的具体规定可能从未进入训练集。")]),
        (6.81,"Agent 如何调用外部知识？",B,[
            ("大模型负责推理","模型识别出用户想申请算力，决定查阅哪类资料。"),
            ("RAG 提供外部记忆","检索器从授权知识库中取回相关的手册段落。"),
            ("模型依据原文作答","回答列出审批人和配额，并附上对应的文档编号。")])]:
        card(x,1.73,5.90,4.55)
        heading(x+.28,1.98,5.35,title,c)
        for j,(a,b) in enumerate(items):
            y=2.77+j*1.08
            txt(x+.28,y,5.36,.34,a,16,INK,True)
            txt(x+.28,y+.43,5.36,.39,b,15,GRAY)
    takeaway("RAG 让模型在回答前查证校内规定。文档更新后，检索索引也要同步更新。")
    notes(["约 1 分钟。让同学想象学校昨天刚改了显存配额。怎样才能核实回答采用的是新规？",
           "这里讨论需要查阅外部事实的 Agent。检索到资料后，还要核对版本、访问权限与引用。"],RAG,"示例规则来自 demo/dataset.py 的 DOC-03。")

    page("RAG 全流程与核心瓶颈","文档先建索引。用户提问后，检索器选出的片段会进入模型的提示词")
    pic("rag_pipeline",.67,1.53,12)
    card(.64,4.44,12.04,1.40,R,"#FFF7F7")
    heading(.9,4.55,11.25,"检索错误会传到生成环节（Garbage In, Garbage Out）",R)
    txt(.91,5.02,11.4,.68,"首次申请应查 DOC-03，其中说明导师审批和 24 GB 显存配额。若只取回 DOC-10，模型就只能读到续租规则。\n本例把排名前两条的原文、来源编号和问题一起交给生成模块，便于核查每条回答的依据。",14.5,INK)
    txt(.66,5.98,12,.38,"▶ 全流程动态演示见附件视频 00:00–00:35",14,B,True)
    takeaway("排在前面的片段决定模型能看到哪些证据。回答偏题时，先检查检索结果是否覆盖问题。")
    notes(["第一次演示，约 30 秒。切到“全流程透视”，点“填入 Case 3: GPU 申请”，运行全流程。",
           "指出 DOC-03 给出首次申请规则，DOC-10 只补充续租信息。对照 Prompt 和回答中的来源编号。"],RAG,"demo/dataset.py，DOC-03、DOC-10。")

    page("落脚点：检索本质是 ML 的特征表示问题","同一个问题可以表示为词项权重，也可以表示为神经网络学到的向量")
    for x,c,a,b,img,d in [
        (.62,O,"路径 A　稀疏统计特征","词表中的每个词对应一个维度。\n稀有词的逆文档频率高，匹配时更有区分力。","sparse","大多数维度为零，少数词项决定匹配结果。"),
        (6.81,B,"路径 B　稠密语义表示","编码器把整段文字映射到固定维度的向量。\n本例用 BGE 将每段文本编码成 512 维向量。","dense","许多维度共同表达“上不去网”的含义。")]:
        card(x,1.84,5.9,4.37)
        heading(x+.31,2.15,5.32,a,c)
        txt(x+.31,2.93,5.32,.73,b,16,GRAY)
        pic(img,x+.39,3.96,5.1)
        txt(x+.31,5.39,5.36,.42,d,15,INK)
    takeaway("特征表示决定保留哪些信息，相似度度量决定哪些文档排在前面。")
    notes(["两幅小图只示意非零分量如何分布。稀疏向量维度通常随词表增长，稠密向量的维度由编码器确定。",
           "接下来固定文档集合，分别看两种表示如何产生排序。"],BM,SB,BGE)

    page("方案一：传统统计 ML（TF-IDF 与 BM25）","TF-IDF 用词频和逆文档频率衡量词项的重要性。BM25 进一步限制重复词的收益，并校正文档长度的影响")
    card(.64,1.68,12.05,1.35)
    txt(.83,1.78,11.70,.45,"BM25(q, d) = ∑ₜ IDF(t) × f(t,d) × (k₁ + 1) / [ f(t,d) + k₁ × (1 − b + b × |d| / avgdl) ]",17,INK,True,True)
    txt(.82,2.39,11.69,.38,"对查询 q 中各词 t 求和。f(t,d) 为词频，|d| 为文档词数，avgdl 为全库平均文档长度。",14.5,GRAY,False,True)
    heading(.72,3.20,5.58,"同一个词重复出现，增益会递减",O)
    pic("saturation",.65,3.76,5.06)
    txt(.78,5.99,5.65,.34,"示例取 k₁ = 1.5，文档等长，IDF = 1。",13.5,GRAY)
    card(6.02,3.25,6.66,3.04)
    txt(6.27,3.46,6.16,.40,"k₁ 控制词频饱和，b 控制长度归一化",17,O,True)
    txt(6.27,3.99,6.13,.91,"k₁ 越小，词频带来的收益越快趋于饱和。\nb = 0 时忽略长度。b 越大，长文档因词多而占的优势越小。\n本例使用 k₁ = 1.5、b = 0.75。",14.5,GRAY)
    txt(6.27,5.10,6.06,.60,"ERR-8042 仅出现于 DOC-01，匹配时区分力很强。\n换成同义说法时，缺少共同词项就可能漏检。",14.5,INK)
    txt(6.27,5.84,6.06,.31,"Robertson & Zaragoza, 2009",13,GRAY)
    takeaway("BM25 擅长定位错误码、型号等稀有词项，但仅凭词频难以识别同义表达。")
    notes(["沿曲线比较第 1 次和第 10 次重复的增益。平均文档长度下，词频项为 (k₁+1)f/(k₁+f)。",
           "演示将完整错误码保留为一个词项。分词若拆散编号，精确匹配优势也会减弱。"],BM,EXP)

    page("方案二：表示学习与 KNN（Embedding）","编码器把问题和文档映射到同一空间，K 近邻检索选出与问题最接近的 K 条文档")
    pic("cosine_knn",.53,1.63,6.1)
    txt(.53,5.48,6.12,.40,"cos θ = (q · d) / (‖q‖₂ × ‖d‖₂)",18,B,True,True)
    txt(.52,5.99,6.15,.33,"q 和 d 分别为问题向量与文档向量，θ 为两者夹角。",13.5,GRAY,False,True)
    pair(6.86,1.69,5.85,"L2 归一化后，余弦相似度等于内积","将每个向量除以自身长度，分母就变为 1。\n本例计算问题与全部 15 条文档的内积，\n按得分降序取出 K 个最近邻。",B)
    pair(6.86,4.10,5.85,"PCA 三维投影揭示字面漂移","查询含 ERR-8042，通用日志却以 0.5939\n排在首位。含精确编号的 DOC-01 得 0.5646，\n排第三。投影图的连线标注原始余弦分数。",R)
    takeaway("稠密向量可以关联同义表达，也可能弱化具体编号。降维图用于解释，排名以原始向量为准。")
    notes(["先观察两条绿色向量与蓝色查询向量的夹角。归一化之后，余弦相似度就等于点积。",
           "本例对 15 条文档逐条计算相似度，取前 K 条。这是近邻检索，不涉及分类投票。"],SB,BGE,EXP)

    page("主流破局：混合检索与集成学习思想","倒数排名融合（RRF）把每一路的名次换算成贡献值，再将同一文档的贡献相加")
    pic("hybrid_rrf_arch",1.07,1.59,11.20)
    txt(.64,4.15,12.03,.39,"RRF(d) = 1 / (k + BM25 名次) + 1 / (k + Dense 名次)",18,G,True,True)
    txt(.67,4.65,12,.34,"DOC-01 的两路名次为 #1 和 #3。取 k = 60 时，1/61 + 1/63 ≈ 0.032266（Cormack 等，SIGIR 2009）。",14,GRAY,False,True)
    card(.66,5.16,12,1.14,G,"#ECFDF5")
    txt(.89,5.31,11.53,.75,"工业搜索常同时处理产品编号和口语描述。两路并行召回能覆盖不同需求，代价是维护两套索引和增加查询开销。\nBM25 没有统一的得分上限，余弦相似度介于 −1 和 1 之间。RRF 只使用名次，无需校准两路原始分数。",14.5)
    takeaway("当查询既含精确术语又有自然语言描述时，混合检索可以利用两路互补的证据。")
    notes(["先请同学判断，BM25 得 2.57 分和余弦相似度 0.56 哪个更高？这两个数不能直接比较。",
           "用错误码目标文档代入公式。1/61 加 1/63 约为 0.032266。增大 k 会缩小相邻名次的贡献差。",
           "RRF 无需监督标签，但它不能保证排第一。如果两路同时漏掉关键证据，融合也无法补回。"],RRF,EXP,"Azure AI Search，https://learn.microsoft.com/en-us/azure/search/hybrid-search-overview","Elastic，https://www.elastic.co/docs/solutions/search/hybrid-search")

    page("白盒对比实验：谁能稳居第一？","同一组 15 条中文文档，固定 k = 60。下表记录目标文档在三种方法中的名次，数字越小越靠前")
    for n,item in enumerate(rows):
        txt(.66,1.81+.45*n,5.62,.38,f"{item['target']}　{item['query']}",15,INK,True)
    table([["目标文档","BM25","Dense","RRF"]]+[
          [r["target"]]+[f"#{n}" for n in r["ranks"]] for r in rows],
          [1.76,1.27,1.29,1.16],.65,2.90,1.53,15,True)
    txt(.67,4.68,5.62,.99,"错误码题中，向量检索把通用日志排在首位。\n联网题中，BM25 优先返回电脑借用登记。\n向量检索则将无线认证指南排在首位。",15,GRAY)
    card(6.41,1.70,6.29,4.13)
    pic("pca_3d_demo",6.56,1.76,5.97)
    txt(.65,5.99,6.5,.34,"▶ 三栏对比、3D 向量空间与参数交互见附件视频 00:35–02:00",13,B,True)
    txt(7.1,5.99,5.62,.34,"联网案例中，红星与绿色 DOC-02 的余弦相似度为 0.6566。",12.5,GRAY)
    takeaway("两道题的目标文档经融合后都排第一。这组示例说明两路可以互补，不能代表总体准确率。")
    notes(["第二次演示，约 85 秒。切到“检索实验室”，默认 k = 60，Top-K = 5。",
           "先点 Case 1，指出橙栏的编号高亮和蓝栏第三名。再点 Case 2，比较借用登记和无线认证指南。",
           "下拉查看堆叠图，悬停核对两段贡献。切换 k 后恢复 60。若无法切屏，直接使用本页图表。",
           "这两道题为展示互补性而设计，不能据此推断整体检索准确率。"],EXP,BGE)

    page("前沿演进：精排与统一表示模型","当候选已经包含正确答案时，精排可以改善顺序。若候选本身缺少证据，就要先改进召回")
    for x,title,c,body,source in [
        (.62,"双塔召回与交叉编码器精排",B,
         "双塔分别编码查询和文档，可以提前计算文档向量。\n交叉编码器将查询和候选一起输入，用相关性标注\n学习排序。只重排前 K 条，能控制额外推理开销。",
         "Sentence-BERT, 2019　　Passage Re-ranking with BERT, 2019"),
        (6.81,"学习稀疏权重与统一表示",G,
         "SPLADE 学习词项权重，并扩展原文未出现的相关词。\nBGE-M3 能同时输出稠密向量、稀疏权重和多向量表示，\n同一模型可以支持多种检索方式。",
         "SPLADE, Formal et al., SIGIR 2021　 BGE-M3, Chen et al., 2024")]:
        card(x,1.68,5.9,2.22)
        txt(x+.19,1.84,5.51,.39,title,17,c,True)
        txt(x+.19,2.31,5.57,.89,body,13.5,INK)
        txt(x+.19,3.42,5.54,.30,source,12.5,GRAY)
    txt(.64,4.02,11.9,.35,"工业检索架构选型　以下为典型权衡，实际延迟与精度取决于语料、硬件和候选数量",14.5,GRAY,True)
    table([["架构","相对延迟","检索精度特点","专有名词敏感度","适用场景"],
           ["BM25","低","精确匹配强，同义改写易漏","高，依赖分词","错误码、料号查询"],
           ["向量近邻","受编码成本影响","语义匹配强，编号可能混淆","取决于训练语料","口语问答、相似内容"],
           ["混合检索","双路并行有开销","兼顾词项与语义","较高","企业知识库、商品搜索"],
           ["混合检索加精排","较高","可改善前列顺序，受召回限制","取决于候选与标注","高精度问答、复杂请求"]],
           [2.07,2.05,3.27,2.14,2.55],.63,4.52,1.84,13)
    takeaway("先用真实查询验证召回是否充分，再根据延迟预算决定是否增加精排。")
    notes(["如果正确文档已在候选里却排得太低，可以用标注过的问题与文档对训练精排模型。",
           "如果召回阶段已经漏掉目标，就需要改善特征表示或扩大候选集。SPLADE 侧重稀疏扩展，BGE-M3 支持多种表示。"],
          SB,"Nogueira 与 Cho，Passage Re-ranking with BERT，https://arxiv.org/abs/1901.04085",
          "Formal 等，SPLADE，https://arxiv.org/abs/2107.05720",
          "Chen 等，M3-Embedding，https://arxiv.org/abs/2402.03216")

    page("总结与思考：回归机器学习的本质","判断一个检索系统是否可靠，先看它如何表示问题，再看它如何选择证据")
    for x,c,title,sub,body in [
        (.63,O,"没有银弹","特征各有适用范围","查错误码要保留编号。\n处理口语问题要捕捉同义表达。\n两种表示能弥补彼此的遗漏。"),
        (4.74,B,"权衡的艺术","精度、召回率与延迟","扩大候选集可能找回更多证据，\n也会增加精排的计算量。\n选择 K 时要同时衡量两者。"),
        (8.85,G,"底层决定上限","证据质量影响回答","特征表示决定能捕捉哪些信息。\n相似度度量和排名融合决定\n哪些证据最终交给模型。")]:
        card(x,2.02,3.85,3.6)
        heading(x+.26,2.38,3.4,title,c)
        txt(x+.26,3.18,3.36,.4,sub,16,INK,True)
        txt(x+.26,3.94,3.43,1.13,body,15,GRAY)
    txt(.65,5.74,12,.40,"工程延伸思考：两路都找不到合适证据时，如何排查？",18,B,True)
    txt(.66,6.24,11.42,.72,"先检查切分粒度，避免把条件与答案拆开。再改写或扩展查询，补充同义词并保留原始编号。\n如果正确段落已进入候选却排名靠后，就引入精排。如果知识库本身缺少答案，就补全资料并重建索引。",14.5,INK)
    notes(["请大家回想两次失误各自丢掉了什么信息。最后的问题可以从切分、词项保留和向量训练三个方向回答。",
           "真正评估时要换成独立测试集，按问题类型比较 Recall@K、首个正确结果的排名和端到端延迟。"],EXP,RRF)
    assert len(deck.slides)==10
    dest=HERE/"RAG_ML_Presentation.pptx"
    deck.save(dest)
    print(dest)


if __name__=="__main__":
    build()
