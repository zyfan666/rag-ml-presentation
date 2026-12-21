# RAG 检索实验室安装与复现指南

10 页 [PowerPoint](slides/RAG_ML_Presentation.pptx) 含演讲备注，第 3、8 页标有切换演示的时机。[PDF 备用版](slides/RAG_ML_Presentation.pdf) 可在投影电脑缺少中文字体时使用。汇报人为郑宇璠、林锦瀚。

[两分钟讲解视频](demo_walkthrough.mp4) 为 1080p，含云希中文配音和硬字幕，可直接离线播放。[独立字幕](video/demo_walkthrough.srt) 可供检索或再次剪辑。

## 已完成预热的 Mac 快速启动

首次使用请先完成下一节的安装和模型预热。在 macOS 上双击 `启动离线演示.command`，或在本目录执行下面一行。启动器会从项目目录或上一级目录寻找已安装的虚拟环境，并禁止 Hugging Face 联网。保持终端打开，结束时按 Control+C。

```bash
./启动离线演示.command
```

## 新电脑安装与预热

使用 Python 3.10+，建议 3.12。从仓库根目录执行 `cd rag_ml_presentation` 后，再运行下列命令。先联网完成安装和模型预热，投影时仍需使用预热时的系统账户与模型缓存。只复制项目目录不会带走 Python 环境或模型权重。

**macOS / Linux**

```bash
python3.12 -m venv .venv && source .venv/bin/activate && python -m pip install -r demo/requirements.txt -r slides/requirements.txt
```

如果用 uv，可改用以下命令。

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate && uv pip install -r demo/requirements.txt -r slides/requirements.txt
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r demo/requirements.txt -r slides/requirements.txt
```

**联网预热**。第一次测试会下载 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)，用 CPU 编码全部文档和问题。模型版本固定在 `demo/retriever.py` 的 REV，默认缓存位于用户目录的 `.cache/huggingface/hub`。也可以先执行下面的显式下载命令，随后运行测试。

```bash
hf download BAAI/bge-small-zh-v1.5 --revision 7999e1d3359715c523056ef9478215996d62a620 --exclude "pytorch_model.bin"
python demo/test_retrieval.py
```

**离线复验与启动**。macOS / Linux 执行以下三行。Windows 将第一行换成 `$env:HF_HUB_OFFLINE="1"`。离线复验成功后，浏览器打开终端显示的本地地址，通常为 <http://127.0.0.1:8501>。第一次加载需要等待模型初始化。

```bash
export HF_HUB_OFFLINE=1
python demo/test_retrieval.py
python -m streamlit run demo/app.py
```

离线复验若报告缺少模型文件，请恢复联网，取消离线变量（macOS / Linux 用 `unset HF_HUB_OFFLINE`，PowerShell 用 `Remove-Item Env:HF_HUB_OFFLINE`），在同一账户下重新预热。jieba 可能提示 pkg_resources 弃用，依赖清单已限定兼容的 setuptools 版本。

## 课堂演示

手册、配额、命令和错误码均为虚构的教学示例。`labctl` 是演示集群的示例命令，请勿在真实主机执行。默认使用本地真实检索和确定性原文摘录，生成步骤不调用外部模型。

1. **第 3 页，约 35 秒**。选择“全流程透视”，点击“填入 Case 3: GPU 申请”，运行全流程。请同学对照 DOC-03 的导师审批、48 小时和 24 GB，指出 DOC-10 讲的是续租。向下滚动查看 Prompt、两条原文与引用。
2. **第 7 页**。用错误码目标文档计算一次融合得分。两路名次从 1 开始，k = 60 时，1/61 + 1/63 ≈ 0.032266。k 越大，相邻名次的贡献越接近。Top-K 只控制三栏展示数量，全流程固定取两条，底图固定取前五条。
3. **第 8 页，约 85 秒**。切到“检索实验室”，按 Case 1、Case 2 的顺序演示。先看橙栏中完整的错误码，再比较蓝栏的通用报错日志。联网问题中，留意电脑借用登记为何抢占橙栏首位。悬停堆叠条，查看两路名次与贡献。向下滚动查看 PCA 图，拖动旋转三维视角。调整 k 后恢复 60。切屏不便时使用本页静态图。
4. **第 10 页**。讨论两路均漏掉目标时可以如何改进切分、分词或表示学习。三个案例经过教学设计，不用于推断通用模型的平均表现。

| 测试问题 | 目标 | BM25 | Dense | RRF |
|---|---|---:|---:|---:|
| 报错代码 ERR-8042 怎么解决？ | DOC-01 | 1 | 3 | 1 |
| 实验室电脑突然上不去网了怎么办？ | DOC-02 | 2 | 1 | 1 |
| 如何申请实验室的 GPU 算力卡？ | DOC-03 | 1 | 1 | 1 |

## 实现与复现

- `demo/dataset.py` 含 15 条手册和 3 组问题。检索器只索引标题与正文，目标编号用于评测和可视化，不参与检索打分。
- BM25Okapi 使用 jieba 和保留英文编号的分词规则。向量检索对归一化向量做点积，穷举 15 条记录找近邻。两路均给所有文档排名，单路同分时按输入顺序，融合同分时按编号。得分采用完整精度排序，界面做了四舍五入。
- 测试打印三路前 3 名，断言通过后写入 `demo/results.json`。更改语料后先重跑测试，再生成课件。测试不会为了通过断言而自动覆盖语料。脚本默认使用苹方，缺失时尝试微软雅黑、Noto Sans CJK SC 等。算法图由 Matplotlib 按 300 DPI 输出，三维投影图来自浏览器截图，正文、对比表和演讲备注可在 PowerPoint 中编辑。
- 仅运行 `python slides/generate_charts.py` 可以刷新图像。下方命令会自动重绘并覆盖同名 PPTX，请先另存手动编辑过的版本。设置环境变量 `PRESENTER` 可以替换封面姓名。PDF 是随附快照，改动后请在 PowerPoint 中重新导出。

```bash
python demo/test_retrieval.py
python slides/build_ppt.py
```

## 可选在线模式

展开“在线 LLM 配置”，填入可信 OpenAI 兼容服务的 base_url、api_key 和 model，开启在线生成，再点击运行。只有此操作会向所填服务发送问题和两条命中文档。凭证仅在当前界面输入，不写入项目文件。请求超时或接口失败时，界面会提示并回退到原文摘录。课堂断网时保持开关关闭。


## 三维投影与视频时间轴

标签页底部用 scikit-learn 将 15 个文档向量与当前问题向量按行拼接，对 16 × 512 的矩阵拟合三个主成分。红星代表问题，绿菱形表示预设案例的目标，浅蓝圆点代表其他文档。自定义问题没有人工标注目标，因此不显示绿菱形。虚线和分数取自原始向量的 Dense 前三名。查询变化会重新拟合 PCA，不能跨图比较坐标或用三维距离代替原始相似度。运行 `python demo/test_projection.py` 可复验连线、目标和分数。

| 视频区间 | 内容 |
|---|---|
| 00:00–00:35 | GPU 申请、检索、提示词与原文引用 |
| 00:35–01:08 | ERR-8042 的三路名次与旋转投影 |
| 01:08–01:43 | 联网故障、分数贡献和语义聚合 |
| 01:43–02:00 | 拖动 k，依次调整为 20、90，最后恢复 60 |

## 重新录制（可选）

成片和演示应用不依赖在线配音。重新制作视频时，edge-tts 会把脚本中的讲解文字提交给在线语音服务。使用 `zh-CN-YunxiNeural`，按逐句音频实测时长生成字幕和操作时间点。Playwright 按时间轴捕获真实浏览器操作帧，FFmpeg 按 25 fps 合成，静止时保持上一帧。硬字幕需要带 libass 及 libx264 的 FFmpeg 和苹方字体。其他系统可将 `video/timeline.py` 中的 PingFang SC 改成本机中文字体。必要时设置 `FONT_DIR` 指向字体目录，并用 `CHROMIUM_PATH` 指定现有 Chromium。

如使用 uv 创建了不含 pip 的环境，请将下方的 `python -m pip install` 换成 `uv pip install`。在项目目录中安装录制依赖。先在单独的终端用 `python -m streamlit run demo/app.py --server.port 8517` 启动应用。若已在其他地址运行，设置环境变量 `DEMO_URL` 即可。

```bash
python -m pip install -r video/requirements.txt
python -m playwright install chromium
python video/capture_pca.py
python video/narration.py
python video/timeline.py
python video/record.py
python video/compose.py
```

脚本在 `video/work/` 缓存配音与帧，修改讲解后请移走旧缓存再运行。成片写入项目根目录。第 8 页引用的高清截图另由 `video/capture_pca.py` 生成，更新截图后重新运行 `python slides/build_ppt.py`。课件及视频讲解与本次实测语料对应，替换语料后也需核对图注和讲解。
