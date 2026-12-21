"""Capture real Playwright interactions at cue-aligned frame positions."""
import os, json, math
from playwright.sync_api import sync_playwright
from narration import work

fps = 25
cues = json.loads((work/'timeline.json').read_text(encoding='utf8'))
frames=work/'frames'
frames.mkdir(exist_ok=True)
url=os.environ.get("DEMO_URL","http://127.0.0.1:8517")

def t(i):
    return cues[i]["start"]

def middle(el):
    b=el.bounding_box()
    return b['x']+b['width']/2,b['y']+b['height']/2

def shot(sec):
    n=round(sec*fps)
    assert n>=seq[-1] if seq else True
    if not seq or n!=seq[-1]:
        seq.append(n)
    p.screenshot(path=frames/f'{n:04}.jpg',type='jpeg',quality=97,timeout=15000)

def focus(el=None,color='#2563eb'):
    p.evaluate("()=>document.querySelectorAll('.filmfocus').forEach(e=>{e.style.outline='';e.classList.remove('filmfocus')})")
    if el is not None:
        el.evaluate("(e,c)=>{e.classList.add('filmfocus');e.style.outline='3px solid '+c}",color)

def motion(start, duration, end, scroll=None, drag=False):
    global pos
    x0,y0=pos
    x1,y1=end
    top=p.locator('main').evaluate('e=>e.scrollTop')
    if drag: p.mouse.down()
    n=max(1,round(duration*fps))
    for j in range(1,n+1):
        k=(1-math.cos(j*math.pi/n))/2
        if scroll is not None:
            p.locator('main').evaluate('(e,y)=>e.scrollTop=y',top+(scroll-top)*k)
        p.mouse.move(x0+(x1-x0)*k,y0+(y1-y0)*k)
        shot(start+j/fps)
    pos=end
    if drag:
        p.mouse.up()
        p.wait_for_timeout(520)
        shot(start+duration+.09)

def click(start,el,dur=.48):
    motion(start,dur,middle(el))
    p.mouse.down()
    shot(start+dur+.07)
    p.mouse.up()
    p.wait_for_timeout(450)
    shot(start+dur+.18)

def look(start,el,dx,dy,color='#2563eb',duration=.58):
    focus()
    b=el.bounding_box()
    motion(start,duration,(b['x']+dx,b['y']+dy))
    focus(el,color)
    shot(start+duration+.05)

def lab(n):
    return p.locator('.hit').nth(n)

def slide(start,dx):
    el=p.get_by_role('slider')
    xy=(26+248*(int(el.input_value())-10)/90,202)
    motion(start,.51,xy)
    motion(start+.56,.85,(xy[0]+dx,xy[1]),drag=True)
    p.wait_for_timeout(550)
    print('slider:',el.input_value(),flush=True)
    shot(start+1.7)

def play():
    global pos
    p.goto(url)
    p.get_by_text('Step 4 · 模型生成',exact=False).first.wait_for(timeout=60000)
    p.wait_for_timeout(650)
    p.evaluate("""()=>{
    const f=document.createElement('div');f.id='voicepointer';
    f.style.cssText='position:fixed;top:0;left:0;z-index:9999999;pointer-events:none;width:36px;height:36px;border-radius:50%;background:#2563eb25;border:1.5px solid #2563eb90;display:grid;place-items:center';
    f.innerHTML='<svg width="26" height="26" viewBox="0 0 26 26"><path fill="#0f172a" stroke="white" stroke-width="1.8" d="M6 3 L22 15 L15 16 L12 23 Z"/></svg>';
    document.body.append(f);
    window.addEventListener('mousemove',e=>f.style.transform='translate('+(e.clientX-11)+'px,'+(e.clientY-8)+'px)',true);
    window.addEventListener('mousedown',()=>{f.style.background='#fbbf2488';f.style.boxShadow='0 0 0 9px #fbbf2444'},true);
    window.addEventListener('mouseup',()=>{f.style.background='#2563eb25';f.style.boxShadow='none'},true)
    }""")
    if os.getenv('RESUME_K') and (frames/'0000.jpg').exists():
        seq.extend(sorted(int(f.stem) for f in frames.glob('*.jpg') if int(f.stem)<2588))
        p.get_by_role('tab').nth(1).click()
        p.get_by_text('Case 2: 口语化联网故障').click()
        p.get_by_text('前三个主成分保留 38.4%',exact=False).wait_for()
        p.locator('main').evaluate('e=>e.scrollTop=1160')
        pos=(315,209)
        p.mouse.move(*pos)
        p.wait_for_timeout(650)
    else:
        pos=(845,225)
        p.mouse.move(*pos)
        shot(0)
        click(.78,p.get_by_text('填入 Case 3: GPU 申请'))
        click(t(1)-.12,p.get_by_text('运行 RAG 全流程'))
        panels=p.locator('.panel')
        look(t(2)-.15,panels.nth(1),360,45,'#059669')
        look(t(3)+.95,panels.nth(2),339,42,'#059669')
        focus()
        motion(t(4)-.22,.88,(672,210),scroll=627)
        look(t(4)+1.0,panels.nth(3),415,160)
        motion(t(5),.65,(820,135))
        look(t(6)-.22,panels.nth(4),360,70,'#059669')
        motion(t(7)-.12,.60,(726,634))
        focus()
        motion(34.18,.77,(557,124),scroll=0)
        click(35,p.get_by_role("tab").nth(1),.12)
        p.locator('.hit').first.wait_for()
        click(35.85,p.get_by_text('Case 1: 精确错误码 (ERR-8042)'))
        assert "ERR-8042" in lab(0).inner_text()
        print('case 1',flush=True)
        look(t(9)-.16,lab(0),150,110,'#D97706')
        look(t(10)-.20,lab(5),266,61)
        look(t(10)+2.52,lab(7),232,58)
        look(t(11)-.18,lab(10),267,98,'#059669')
        focus()
        motion(t(12)-.26,1.09,(1250,490),scroll=2000)
        motion(t(12)+2.2,.55,(962,354))
        motion(t(12)+3.7,.55,(952,463))
        motion(t(13)-.25,.43,(1104,433))
        motion(t(13)+.24,1.11,(1061,448),drag=True)
        motion(t(13)+1.65,1.04,(1104,433),drag=True)
        motion(t(14)+1,.55,(882,517))
        motion(67.25,.93,(1370,229),scroll=0)
        click(68.25,p.get_by_text('Case 2: 口语化联网故障'),.18)
        p.get_by_text('前三个主成分保留 38.4%',exact=False).wait_for()
        assert 'DOC-02' in lab(5).inner_text()
        print('case 2',flush=True)
        look(t(16)-.17,lab(0),316,63,'#D97706')
        look(t(17)-.19,lab(1),314,52,'#D97706')
        look(t(18)-.15,lab(5),267,65)
        look(t(18)+3.52,lab(10),283,108,'#059669')
        focus()
        motion(t(19)-.22,.91,(636,158),scroll=1160)
        motion(t(19)+1.9,.56,(765,227))
        motion(t(19)+3.35,.75,(1240,227))
        motion(t(20)-.3,.8,(1150,479),scroll=2000)
        motion(t(20)+1.03,.60,(845,448))
        motion(t(20)+2.8,.68,(904,439))
        motion(t(21)+1.5,.78,(855,344))
        motion(t(21)+3.33,.9,(1257,86))
        motion(102.65,.64,(315,209),scroll=1160)
    print('parameter',flush=True)
    slider=p.get_by_role("slider")
    slide(103.52,-110)
    assert int(slider.input_value())==20
    slide(t(23)+2.24,193)
    assert int(slider.input_value())==90
    slide(t(24)-.07,-83)
    assert int(slider.input_value())==60
    motion(t(24)+1.81,.95,(1343,421),scroll=0)
    focus(lab(10),'#059669')
    shot(117.02)
    motion(117.6,.55,(1452,398))
    shot(119.96)
    assert not p.locator('[data-testid="stException"]').count()
    assert not errors,errors
    (work/'sequence.json').write_text(json.dumps(seq))

if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
            args=['--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
        seq=[]
        errors=[]
        p=b.new_page(viewport={'width':1600,'height':820},device_scale_factor=1.2)
        p.on('pageerror',lambda e:errors.append(str(e)))
        play()
        b.close()
        print(len(seq),'unique frames')
