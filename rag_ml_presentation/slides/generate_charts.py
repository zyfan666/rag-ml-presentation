"""All figure dimensions are the physical sizes used by build_ppt.py."""
from pathlib import Path
import json
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.patches import Rectangle, Arc, Circle, FancyArrowPatch

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
ASSETS.mkdir(exist_ok=True)
FONTS = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((x for x in ("PingFang SC","Microsoft YaHei","Noto Sans CJK SC",
                         "Source Han Sans SC","Hiragino Sans GB","SimHei") if x in FONTS), None)
if not FONT:
    raise RuntimeError("请安装 Noto Sans CJK SC 或微软雅黑后重试。")
mpl.rcParams.update({"font.family":FONT,"axes.unicode_minus":False,"font.size":15})
BG, INK, GRAY, EDGE = "#F8FAFC","#0F172A","#475569","#E2E8F0"
O,B,G,R = "#D97706","#2563EB","#059669","#DC2626"


def data():
    return json.loads((HERE.parent/"demo/results.json").read_text(encoding="utf8"))


def canvas(w,h):
    fig = plt.figure(figsize=(w,h), dpi=100)
    ax = fig.add_axes([0,0,1,1], xlim=(0,w), ylim=(0,h))
    ax.axis("off")
    return ax


def save(ax, name):
    ax.figure.savefig(ASSETS/(name+".png"), dpi=300, transparent=True)
    plt.close(ax.figure)


def label(ax,x,y,s,size=15,color=INK,bold=False,ha="center"):
    ax.text(x,y,s,ha=ha,va="center",fontsize=size,color=color,
            weight=600 if bold else "normal")


def arrow(ax,a,b,color=GRAY,width=2):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=15,
                                shrinkA=0,shrinkB=0,lw=width,color=color))


def box(ax,x,y,w,h,c,title,desc):
    ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,fc="white",ec=c,lw=1.3))
    label(ax,x,y+.19,title,17,c,True)
    label(ax,x,y-.19,desc,14,GRAY)


def pipeline():
    ax=canvas(12,2.93)
    ax.set_ylim(-.24,2.69)
    for i,(t,d,c) in enumerate([("文档切分","手册段落",INK),("特征提取","词项与向量",B),
                                ("检索","相关片段",R),("Prompt 拼接","指令与证据",INK),
                                ("生成","带引用的回答",G)]):
        x=1.1+i*2.45
        box(ax,x,1.25,1.91,1.23,c,t,d)
        if i<4:
            arrow(ax,(x+1.03,1.25),(x+1.41,1.25))
    ax.add_patch(Rectangle((4.945,.50),2.11,1.50,fc="none",ec=R,lw=1.7,ls=(0,(4,3))))
    label(ax,6,2.40,"用户问题",15,INK,True)
    arrow(ax,(6,2.23),(6,2.025),R,1.4)
    label(ax,2.3,.22,"离线建库",14,GRAY)
    label(ax,8.45,.22,"查询与回答",14,GRAY)
    save(ax,"rag_pipeline")


def hybrid():
    ax=canvas(12,2.7)
    box(ax,1,1.35,1.9,1.0,INK,"Query","同一个问题")
    for y,c,t,d in [(2.02,O,"BM25","按词项得分排序"),(.68,B,"Dense KNN","按余弦相似度排序")]:
        box(ax,4.46,y,2.85,1.03,c,t,d)
        ax.plot([1.95,2.48,2.48],[1.35,1.35,y],color=c,lw=2)
        arrow(ax,(2.48,y),(3,y),c)
        ax.plot([5.89,6.5,6.5],[y,y,1.35],color=c,lw=2)
    arrow(ax,(6.5,1.35),(7.08,1.35),G)
    box(ax,8.25,1.35,2.25,1.15,G,"RRF 融合","累加排名贡献")
    arrow(ax,(9.44,1.35),(10.04,1.35),G)
    box(ax,11.05,1.35,1.8,1,G,"Top-K","候选文档")
    save(ax,"hybrid_rrf_arch")


def vectors():
    ax=canvas(6.3,3.95)
    x,y,r=1.52,.56,2.92
    def at(a,size=r):
        return x+size*np.cos(np.deg2rad(a)),y+size*np.sin(np.deg2rad(a))
    ax.add_patch(Arc((x,y),2*r,2*r,theta1=0,theta2=114,color="#CBD5E1",ls="--"))
    arrow(ax,(.23,y),(6.12,y),"#94A3B8",1.3)
    arrow(ax,(x,.16),(x,3.83),"#94A3B8",1.3)
    ax.add_patch(Circle(at(32),.84,facecolor="#DBEAFE",edgecolor=B,ls="--"))
    for angle,c in [(110,GRAY),(18,G),(46,G),(32,B)]:
        arrow(ax,(x,y),at(angle),c,2.5)
    ax.add_patch(Arc((x,y),2.5,2.5,theta1=32,theta2=46,color=O,lw=2.4))
    label(ax,*at(39,1.55),"θ",16,O,True)
    label(ax,.62,3.61,"无关文档",14,GRAY)
    label(ax,3.56,3.31,"相关文档 A",14,G,True)
    label(ax,5.47,2.15,"查询向量 q",15,B,True)
    label(ax,5.36,1.36,"相关文档 B",14,G,True)
    label(ax,5.28,3.55,"Top-2 邻域",15,B,True)
    label(ax,3.65,.22,"单位向量的二维示意",13,GRAY)
    save(ax,"cosine_knn")


def comparison():
    ax=canvas(6.15,3.85)
    cases=data()[:2]
    for j,(name,c) in enumerate(zip(["BM25","Dense","RRF"],[O,B,G])):
        x=1.92+1.66*j
        label(ax,x,3.50,name,16,c,True)
        for i,row in enumerate(cases):
            y=2.58-1.38*i
            rank=row["ranks"][j]
            ax.add_patch(Rectangle((x-.77,y-.61),1.54,1.22,
                                   fc=c if rank==1 else "white",ec=c,lw=1))
            label(ax,x,y,f"#{rank}",26,"white" if rank==1 else INK,True)
    for y,t in [(2.58,"错误码"),(1.20,"联网")]:
        label(ax,.52,y,t,15,INK,True)
    label(ax,3.4,.22,"实色表示目标文档排在首位",13,GRAY)
    save(ax,"case_comparison")


def features():
    rng=np.random.default_rng(8042)
    for c,name in [(O,"sparse"),(B,"dense")]:
        ax=canvas(5.1,1.07)
        for i in range(22):
            v=({2:.67,8:.33,14:1,18:.45}.get(i,0) if c==O else rng.uniform(-1,1))
            x=.12+i*.23
            ax.add_patch(Rectangle((x-.085,.13),.17,.79,fc="#F1F5F9",ec="none"))
            ax.add_patch(Rectangle((x-.085,.13 if c==O else .52),.17,
                                   v*(.78 if c==O else .4),fc=c,ec="none"))
        save(ax,name)


def saturation():
    fig,ax=plt.subplots(figsize=(5.5,2.55))
    fig.subplots_adjust(left=.14,right=.97,top=.94,bottom=.28)
    x=np.linspace(0,12,180)
    ax.plot(x,2.5*x/(x+1.5),color=O,lw=3)
    ax.axhline(2.5,ls="--",c=GRAY)
    ax.set(xlim=(0,12),ylim=(0,2.7),yticks=[0,1,2,2.5],xticks=[0,3,6,9,12])
    ax.set_xlabel("词频",fontsize=14,color=GRAY)
    ax.tick_params(colors=GRAY,labelsize=13)
    ax.spines[["right","top"]].set_visible(False)
    ax.spines[["left","bottom"]].set_color("#94A3B8")
    label(ax,7.8,.76,"单词贡献逐渐饱和",14,O,True)
    save(ax,"saturation")


def cover():
    # Two families of paths gradually share a direction and a common colour.
    from matplotlib.collections import LineCollection
    from matplotlib.colors import to_rgb
    ax=canvas(6.55,7.5)
    x=np.linspace(0,1,220)
    blend=(1/(1+np.exp(-(x-.72)*17)))[:,None]
    for sign,c in [(1,O),(-1,B)]:
        colors=(1-blend)*np.array(to_rgb(c))+blend*np.array(to_rgb(G))
        for j in range(48):
            a=(j-23.5)/23.5
            y=3.75+sign*(1.77*np.cos(np.pi*x*1.7+.15)*(1-x**1.6)+.19)+a*(
                .73+.43*np.sin(2*np.pi*x+sign*a)-.34*x)
            y+=sign*.66*np.sin(2*np.pi*x+.2)*a*(1-x)
            points=np.column_stack([x*6.8+.07,y])
            start=int((1-np.cos(j*.41))*8)+j%4
            seg=np.stack([points[:-1],points[1:]],axis=1)[start:]
            ax.add_collection(LineCollection(seg,colors=colors[start:],linewidths=1.05,alpha=.74))
            ax.scatter(*points[start],s=13,color=c,marker="s" if sign==1 else "o")
    save(ax,"cover")


def generate():
    for fn in (pipeline,hybrid,vectors,comparison,features,saturation,cover):
        fn()


if __name__=="__main__":
    generate()
