# RAG 背后的机器学习：从统计特征到混合检索

为什么检索错误码时，通用报错日志比真正的解决方案排得更靠前？为什么把“无线认证故障”换成“上不去网”，关键词检索就会优先返回电脑借用登记？

这个机器学习课程实验用同一组 15 条中文模拟手册对比 **BM25、BGE 向量近邻检索与 RRF 排名融合**。Streamlit 应用展示从提问到引用原文的完整链路，也能逐条查看词项命中、余弦相似度和两路排名对融合得分的贡献。

## 课件与演示

| 文件 | 内容 |
| --- | --- |
| [PowerPoint 课件](rag_ml_presentation/slides/RAG_ML_Presentation.pptx) | 10 页，包含公式、实验结果、选型对比与演讲备注 |
| [PDF 阅读版](rag_ml_presentation/slides/RAG_ML_Presentation.pdf) | 适合直接阅读或跨设备投影 |
| [两分钟演示视频](rag_ml_presentation/demo_walkthrough.mp4) | 1080p 中文配音和硬字幕，下载后可离线播放 |
| [独立字幕](rag_ml_presentation/video/demo_walkthrough.srt) | 与视频同步的中文 SRT |

视频前 35 秒演示 GPU 算力卡申请。随后依次比较错误码和口语化联网问题，最后拖动 RRF 参数滑块观察分数变化。

## 实测排名

下表显示目标文档的名次，数值越小越靠前。两路均对全部 15 条文档排序，融合参数为 `k = 60`。

| 问题 | 目标文档 | BM25 | Dense | RRF |
| --- | --- | ---: | ---: | ---: |
| 报错代码 ERR-8042 怎么解决？ | DOC-01 容器镜像兼容性记录 | 1 | 3 | **1** |
| 实验室电脑突然上不去网了怎么办？ | DOC-02 校园网无线认证故障指南 | 2 | 1 | **1** |
| 如何申请实验室的 GPU 算力卡？ | DOC-03 实验室 GPU 算力卡申请 | 1 | 1 | **1** |

这三个案例专为展示两路检索的互补性而设计，不能据此推断通用检索准确率。[查看完整得分与排名](rag_ml_presentation/demo/results.json)

![联网案例的 PCA 三维投影，红星代表问题，绿菱形代表目标文档 DOC-02](rag_ml_presentation/slides/assets/pca_3d_demo.png)

虚线连接原始 512 维向量空间中余弦相似度最高的三条文档。PCA 降维会改变距离，图上标注的是降维前的分数。

## 快速运行

建议使用 Python 3.12。以下命令适用于 macOS 和 Linux。Windows 用户可参阅[安装与离线演示指南](rag_ml_presentation/README.md)。

```bash
git clone https://github.com/zyfan666/rag-ml-presentation.git
cd rag-ml-presentation/rag_ml_presentation
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r demo/requirements.txt
python demo/test_retrieval.py
```

首次运行测试需要联网下载 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)。模型缓存保存在本机。预热后，用同一账户在项目目录运行以下命令。

```bash
export HF_HUB_OFFLINE=1
python demo/test_projection.py
python -m streamlit run demo/app.py
```

打开终端显示的本地地址，通常为 <http://127.0.0.1:8501>。默认使用 CPU 检索并从原文生成带引用的回答，无需 API 密钥。手册中的命令、配额与错误码均为教学示例。

## 项目结构

应用、课件和视频位于 [rag_ml_presentation](rag_ml_presentation/) 目录下。

- [demo/](rag_ml_presentation/demo/) 包含语料、检索算法、PCA 可视化、应用和测试。
- [slides/](rag_ml_presentation/slides/) 包含最终课件、图表素材和课件生成脚本。
- [video/](rag_ml_presentation/video/) 包含字幕、配音、浏览器录制与合成脚本。成片单独保存在项目目录中。
- [复现指南](rag_ml_presentation/README.md) 说明如何重新生成课件和视频，以及如何切换到可选的在线生成模式。
