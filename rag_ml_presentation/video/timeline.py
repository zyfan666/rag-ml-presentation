"""Fit narration to the chapter markers and prepare ASS and SRT subtitles."""
import wave, json, subprocess
from narration import chapters,work,root
import numpy as np

def read(path):
    with wave.open(str(path)) as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()),dtype='<i2')


def stamp(t,srt=False):
    v=round(t*100)
    m,s=divmod(v,6000)
    return f'00:{m:02}:{s//100:02},{s%100:02}0' if srt else f'0:{m:02}:{s//100:02}.{s%100:02}'


def make():
    ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Voice,PingFang SC,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Part,PingFang SC,38,&H00FDC593,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    srt=''
    voice=np.zeros(120*24000,dtype='<i2')
    timeline=[]
    for ix,(a,b,texts) in enumerate(chapters):
        label=['全流程透视','精确错误码','口语化提问','参数对比'][ix]
        ass+=f'Dialogue: 0,{stamp(a)},{stamp(b)},Part,,0,0,0,,{{\\pos(48,1030)}}0{ix+1}   {label}\n'
        start=len(timeline)
        paths=[work/f'{start+j:02}.wav' for j in range(len(texts))]
        duration=sum(len(read(p)) for p in paths)/24000
        speed=duration/(b-a-(len(paths)+1)*.32)
        clips=[]
        for p in paths:
            subprocess.run(['ffmpeg','-loglevel','error','-y','-i',p,'-af',f'atempo={speed}','-ar','24000',work/'fit.wav'],check=True)
            clips.append(read(work/'fit.wav'))
        gap=(b-a-sum(len(x) for x in clips)/24000)/(len(clips)+1)
        t=a+gap
        for line,wav in zip(texts,clips):
            offset=round(t*24000)
            voice[offset:offset+len(wav)]=wav
            end=t+len(wav)/24000
            timeline.append(dict(start=t,end=end,text=line))
            print(len(timeline)-1,round(t,2),round(end,2),line)
            sub=line.rstrip('。')
            ass+=f'Dialogue: 0,{stamp(t-.07)},{stamp(end+.11)},Voice,,0,0,0,,{{\\pos(1094,1030)}}{sub}\n'
            srt+=f'{len(timeline)}\n{stamp(t,True)} --> {stamp(end,True)}\n{line}\n\n'
            t=end+gap
        assert abs(t-b)<.001
    with wave.open(str(work/'speech.wav'),'wb') as f:
        f.setparams((1,2,24000,len(voice),'NONE','not compressed'))
        f.writeframes(voice.tobytes())
    (work/'sub.ass').write_text(ass,encoding='utf8')
    (root/'demo_walkthrough.srt').write_text(srt.rstrip()+'\n',encoding='utf8')
    (work/'timeline.json').write_text(json.dumps(timeline,ensure_ascii=False),encoding='utf8')

if __name__=='__main__':
    make()
