"""Use the measured audio timeline and the recorded Playwright frame sequence."""
import json, subprocess, os
from pathlib import Path
from narration import work,root

def compose():
    seq=set(json.loads((work/'sequence.json').read_text()))
    assert 0 in seq and max(seq) == 2999
    sub='ass=sub.ass'
    if os.getenv('FONT_DIR'):
        sub+=':fontsdir='+os.environ['FONT_DIR']
    out=root.parent/'demo_walkthrough.mp4'
    args=['ffmpeg','-y','-hide_banner','-loglevel','error',
          '-f','image2pipe','-framerate','25','-c:v','mjpeg','-i','pipe:0',
          '-i','speech.wav','-vf',
          'pad=1920:1080:0:0:0x0F172A,'+sub+',format=yuv420p',
          '-c:v','libx264','-threads','6','-preset','veryfast','-crf','15',
          '-af','loudnorm=I=-16:TP=-1.5:LRA=9','-ar','48000',
          '-c:a','aac','-b:a','160k','-movflags','+faststart','-t','120',
          '-metadata','title=RAG 背后的机器学习：检索实验室',
          '-metadata','artist=郑宇璠、林锦瀚',out]
    with subprocess.Popen(args,stdin=subprocess.PIPE,cwd=work) as encoder:
        for i in range(3000):
            if i in seq:
                frame=(work/'frames'/f'{i:04}.jpg').read_bytes()
            encoder.stdin.write(frame)
        encoder.stdin.close()
        if encoder.wait()!=0:
            raise RuntimeError("ffmpeg failed")
    print(out)
if __name__=='__main__':
    compose()
