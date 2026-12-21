"""Script for the four chapters. Each cue starts a matching browser action."""
from pathlib import Path
import asyncio, subprocess, sys, json, wave
import edge_tts

# Each pair contains the on-screen text and optional unambiguous TTS pronunciation.
chapters = [
(0,35,[
"申请实验室的 GPU 算力卡，要找谁审批？",
"我们用这个问题，跑一遍检索增强生成的流程。",
"系统先在十五条手册里查找相关段落。",
"第一条讲首次申请，第二条讲续租。",
"接着，系统把两段原文和问题一起放进提示词。",
"这里要求模型只依据手册回答，并标明来源。",
"离线演示直接摘录原文。看第一条，导师审批通过后就能领取。",
"每次最长四十八小时，显存配额也能在原文里核对。"]),
(35,68,[
"换个问题。如果要查一个报错代码呢？",
"看左栏，BM25 保留了完整编号，把兼容性记录排在第一。",
"中间的向量检索却优先返回通用日志，正确文档只排第三。",
"右边融合两路排名，把它带回第一。",
"下方是三维投影。红星代表问题，绿菱形代表正确文档。",
"转动视角，虚线连着原始空间里的三个近邻。",
"它们都在讲报错，但只有绿色这条包含完整编号。这就是字面漂移。"]),
(68,103,[
"再看一个口语问题，实验室电脑突然上不去网了怎么办？",
"左栏匹配到“实验室电脑”，借用登记抢了第一。",
"真正的无线认证指南，只排第二。",
"向量检索理解了断网的意思，把指南排到第一。融合后也保持第一。",
"这张图把融合得分拆开了。橙色来自关键词，蓝色来自向量。",
"再看三维投影。红星旁边的绿菱形，就是无线认证指南。",
"两种说法用词不同，语义却接近。实际排名以降维前的相似度为准。"]),
(103,120,[
"最后，拖动左侧的平滑参数 k，观察两种颜色的数值。",
"k 越小，靠前的名次越占优势。调大以后，名次之间的贡献差就缩小了。",
"精确编号靠关键词，口语表达靠语义。混合检索把两种线索结合起来。"])
]
root=Path(__file__).resolve().parent
work=root/'work'
work.mkdir(exist_ok=True)

async def make(i,sub):
    audio=work/f'{i:02}.mp3'
    spoken=sub.replace('BM25','B M 二十五').replace('GPU','G P U')
    if not audio.exists() or audio.stat().st_size<3000:
        for retry in range(5):
            try:
                await edge_tts.Communicate(spoken,'zh-CN-YunxiNeural',rate='+8%').save(str(audio))
                break
            except Exception:
                if retry==4:raise
                await asyncio.sleep(2+retry)
    wav=audio.with_suffix('.wav')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',audio,'-af',
                    'silenceremove=start_periods=1:start_threshold=-52dB:start_silence=0.06,areverse,silenceremove=start_periods=1:start_threshold=-52dB:start_silence=0.09,areverse','-ar','24000',wav],check=True)
    with wave.open(str(wav)) as f:
        return f.getnframes()/24000

async def main():
    i=0
    for a,b,cues in chapters:
        durations=[]
        for sub in cues:
            d=await make(i,sub)
            print(i,round(d,2),sub,flush=True)
            durations.append(d)
            i+=1
        print('CHAPTER',a,'audio',sum(durations),'target',b-a,'speed',sum(durations)/(b-a-len(cues)*.28),flush=True)

if __name__=='__main__':
    asyncio.run(main())
