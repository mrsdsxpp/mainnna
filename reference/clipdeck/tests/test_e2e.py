"""Offline release smoke test. Run: python tests/test_e2e.py [--keep-demo qa/clipdeck-demo.mp4].
For the actual JavaScript controllers with simulated DOM: --ui-logic (Node.js 18+).
Extra UI tests: --browser (requires Playwright plus its Chromium, or Chromium on PATH).
Only synthetic inputs; no TikTok account and no network traffic outside loopback.
"""
from __future__ import annotations

import argparse
import array
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time
import wave
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
# Windows users may put FFmpeg next to the server under bin/.
if (ROOT / 'bin').is_dir():
    os.environ['PATH'] = str(ROOT / 'bin') + os.pathsep + os.environ.get('PATH', '')
N = 0


def check(ok, label):
    global N
    if not ok:
        raise AssertionError(label)
    N += 1
    print(f'{N:02d}. OK: {label}', flush=True)


def tool(*args):
    return sp.check_output(args, stderr=sp.PIPE, timeout=100)


def ff(*args):
    return tool('ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin',
                '-filter_threads', '1', '-threads', '1', *args)


def fixtures(d):
    # A hand-drawn, synthetic, animated "night drive"; no media or fonts to download.
    main = d/'stream.mp4'
    low = d/'lower.mp4'
    w, h, hz = 320, 180, 15
    horizon = 99
    rnd = random.Random(511)
    sky = bytearray()
    for y in range(h):
        u = min(1, y/horizon)
        col = (int(8+75*u*u), int(12+13*u), int(35+49*u))
        sky.extend(bytes(col if y < horizon else (17, 15, 33))*w)

    def stripe(buf, y, x1, x2, col):
        x1, x2 = max(x1, 0), min(x2, w)
        if 0 <= y < h and x2 > x1:
            ofs = (y*w+x1)*3
            buf[ofs:ofs+(x2-x1)*3] = bytes(col)*(x2-x1)

    for _ in range(150):
        x, y = rnd.randrange(w), rnd.randrange(85)
        stripe(sky, y, x, x+rnd.choice([1, 1, 2]), (96,107,153))
    for y in range(41, 98):
        dy = y-68
        r = 28
        if abs(dy) > r or (y>75 and y%5<2):
            continue
        dx = int(math.sqrt(r*r-dy*dy))
        stripe(sky,y,160-dx,160+dx,(255, int(197-(y-40)*1.6), 86))
    for x in range(w):
        ridge = int(88 + 3*math.sin(x*.07) + 4*math.sin(x*.04+.6))
        for y in range(ridge,horizon):
            stripe(sky,y,x,x+1,(54,31,76))
    for _ in range(60):
        x = rnd.randrange(w); width = rnd.randrange(2, 8)
        height = rnd.randrange(2,12) + int(abs(x-160)*.07)
        for y in range(horizon-height,horizon):
            stripe(sky,y,x,x+width,(24,21,48))
            if y%4==0 and width>3:
                stripe(sky,y,x+1,x+2,(215,118,123))
    # Calibration tone first; the deliverable uses the following composed synth phrase.
    wav=d/'night-drive.wav'
    sr=24000
    notes=(60,67,72,70,65,68,72,67,60,67,75,72,65,68,72,67)
    pcm=array.array('h')
    for j in range(7*sr):
        t=j/sr
        if t<1.7:
            y=.126*math.sin(2*math.pi*440*t)
        else:
            t-=1.7
            beat=int(t/.30)
            n=notes[beat%len(notes)]
            f=440*2**((n-69)/12)
            q=t%0.30; env=min(1,q/.013)*math.exp(-q*10)
            pluck=env*(math.sin(2*math.pi*f*q)+.19*math.sin(4*math.pi*f*q))
            bass=(65.406 if (beat//4)%2==0 else 87.307)
            low_wave=math.sin(2*math.pi*bass*t)*min(1,t/.09)
            pulse=(t%.60)
            kick=math.exp(-pulse*23)*math.sin(2*math.pi*(44*pulse+2*(1-math.exp(-pulse*24))))
            y=.18*pluck+.095*low_wave+.13*kick
        pcm.append(round(32767*y))
    if sys.byteorder!='little':
        pcm.byteswap()
    with wave.open(str(wav),'wb') as sound:
        sound.setparams((1,2,sr,0,'NONE',''));sound.writeframes(pcm.tobytes())
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-filter_threads','1',
           '-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(hz),'-i','pipe:0',
           '-i',str(wav),
           '-t','7','-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-preset','veryfast','-c:a','aac',str(main)]
    with sp.Popen(cmd, stdin=sp.PIPE) as enc:
        for i in range(7*hz):
            t = i/hz
            frame = sky.copy()
            if t < 0.8:
                frame[:] = bytes((216,32,49))*(w*h)
            else:
                for y in range(horizon, h):
                    z = (y-horizon+1)/(h-horizon)
                    cx = int(160+7*math.sin(t*.8)*z*z)
                    for k in (-1.88,-1.3,-.88,-.43,0,.43,.88,1.3,1.88):
                        x = int(cx + k*z*130)
                        if abs(k) == .88 or abs(k)>1:
                            stripe(frame,y,x,x+max(1,int(2*z)),(75,49,114) if abs(k)>1 else (35,205,214))
                        elif int(2/max(.035,z)-t*4)%3 < 1:
                            stripe(frame,y,x,x+max(1,int(3*z)),(255,136,155))
                    if int(4/max(.03,z)-t*6) != int(4/max(.03,z-.002)-t*6):
                        stripe(frame,y,0,int(cx-.9*z*130),(116,58,136))
                        stripe(frame,y,int(cx+.9*z*130),w,(116,58,136))
            enc.stdin.write(frame)
        enc.stdin.close()
        if enc.wait(timeout=45):
            raise RuntimeError('fixture encoding failed')
    ff('-f','lavfi','-i','color=c=0x18cf38:s=192x128:r=30:d=0.4',
       '-f','lavfi','-i','sine=frequency=880:sample_rate=48000:duration=0.4',
       '-c:v','libx264','-threads','2','-c:a','aac','-t','0.4',str(low))
    return main, low


def media_info(path):
    return json.loads(tool('ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)))


def pixel(path, t, x, y):
    raw = ff('-ss',str(t),'-i',str(path),'-vf',f'crop=4:4:{x}:{y},scale=1:1:flags=area',
             '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1')
    if len(raw) != 3:
        raise ValueError(f'No sample frame from {path.name} at {t}s')
    return tuple(raw)


def bottom(path, t):
    return ff('-ss',str(t),'-i',str(path),'-vf','crop=1080:620:0:1290,scale=96:54:flags=area',
              '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1')


def tone_ratio(path):
    data = array.array('h')
    data.frombytes(ff('-ss','0.15','-t','0.35','-i',str(path),'-vn',
                      '-ac','1','-ar','8000','-c:a','pcm_s16le','-f','s16le','pipe:1'))
    if sys.byteorder != 'little':
        data.byteswap()
    def magnitude(freq):
        a = 2*math.pi*freq/8000
        return math.hypot(sum(x*math.sin(a*i) for i,x in enumerate(data)),
                          sum(x*math.cos(a*i) for i,x in enumerate(data)))
    return magnitude(440)/max(1,magnitude(880))


def verify_media(path, seconds, title):
    info = media_info(path)
    v = next(s for s in info['streams'] if s['codec_type']=='video')
    a = next(s for s in info['streams'] if s['codec_type']=='audio')
    check((v['width'],v['height'],v['codec_name'],v['pix_fmt'],v['avg_frame_rate']) ==
          (1080,1920,'h264','yuv420p','30/1'), f'{title}: H.264 / yuv420p / 1080×1920 / 30 fps')
    check(a['codec_name']=='aac' and abs(float(info['format']['duration'])-seconds)<.11,
          f'{title}: AAC, expected duration {seconds:g}s')
    b = path.read_bytes()
    check(0 < b.find(b'moov') < b.find(b'mdat'), f'{title}: MP4 fast start')


class API:
    def __init__(self,url):
        self.url = url.rstrip('/')
        self.client = build_opener(ProxyHandler({}))

    def call(self,path,data=None,headers=None):
        headers = dict(headers or {})
        if isinstance(data,dict):
            data = json.dumps(data).encode()
            headers['Content-Type'] = 'application/json'
        if data is not None:
            headers['Origin'] = self.url
        req = Request(self.url+path,data=data,headers=headers)
        try:
            resp = self.client.open(req,timeout=125)
        except HTTPError as exc:
            resp = exc
        with resp:
            body = resp.read()
            if resp.headers.get_content_type()=='application/json':
                body = json.loads(body)
            return resp.status, resp.headers, body

    def export(self, payload, dest):
        status, _, job = self.call('/api/jobs',payload)
        assert status==202, (status,job)
        first = time.monotonic()
        progress = -1
        while time.monotonic()-first<180:
            sc,_,state = self.call('/api/jobs/'+job['id'])
            assert sc==200 and state['status'] in ('queued','running','done'), state
            assert progress <= state['progress'] <= 100, state
            progress = state['progress']
            if state['status']=='done':
                break
            time.sleep(.15)
        else:
            raise TimeoutError('export did not complete')
        check(progress==100, dest.stem+': queued export completed')
        status, headers, body = self.call(state['url'])
        check(status==200 and headers.get_content_type()=='video/mp4' and
              'attachment' in headers['Content-Disposition'], dest.stem+': MP4 download')
        dest.write_bytes(body)
        return state['url']


def browser_test(url,main,lower,tmp):
    # Developer-side UI check of our own application, no user sessions or account.
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        argv = {'headless':True}
        browser = os.environ.get('CLIPDECK_TEST_CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser')
        if browser:
            argv['executable_path'] = browser
        with pw.chromium.launch(**argv) as br:
            page = br.new_page(viewport={'width':1280,'height':920},locale='ru-RU')
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(url)
            page.locator('#mainFile').set_input_files(str(main))
            expect(page.locator('#exportOne')).to_be_enabled(timeout=20000)
            page.locator('#suggestPanel summary').click()
            page.locator('#clipLength').fill('2')
            page.locator('#clipCount').fill('2')
            page.locator('#suggest').click()
            page.locator('#candidates li').first.wait_for()
            check(page.locator('#candidates li').count() == 2, 'Chromium: import main and find two candidates')
            page.locator('#lowerFile').set_input_files(str(lower))
            page.locator('#removeLower').wait_for()
            page.locator('#start').fill('0.2')
            page.locator('#end').fill('1.8')
            page.locator('#framing').select_option('contain')
            page.locator('#exportOne').click()
            href = page.locator('#jobs a[href*="/download"]').first
            href.wait_for(timeout=150000)
            with page.expect_download() as downloaded:
                href.click()
            dest = tmp/'via_browser.mp4'
            downloaded.value.save_as(dest)
            verify_media(dest,1.6,'Browser download')
            page.set_viewport_size({'width':390,'height':844})
            check(page.locator('#exportOne').is_visible() and
                  page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),
                  'Chromium: 390px mobile layout, no horizontal overflow')
            check(not errors, f'Chromium: no uncaught JS errors ({errors!r})')


def suite(d, url, main, low, args):
    api = API(url)
    status, _, health = api.call('/api/health')
    check(status==200 and health['ok'] and health['ffmpeg'], 'Loopback HTTP server, FFmpeg and ffprobe ready')
    _, _, html = api.call('/')
    check('Студия клипов' in html.decode() and '/app.js' in html.decode(), 'Russian studio HTML at /')
    for asset in ('/app.js','/app.css'):
        code, _, data = api.call(asset)
        check(code==200 and len(data)>100, 'UI asset '+asset)
    def upload(path,kind,display):
        raw = path.read_bytes()
        code, _, obj = api.call('/api/media?'+urlencode({'kind':kind,'name':display}),raw,
                                {'Content-Type':'application/octet-stream'})
        check(code==201 and obj['has_audio'] and obj['name']==display and obj['duration']>0 and
              obj['width']>0 and obj['height']>0, 'Import '+kind+', Unicode name and video/audio metadata')
        return obj
    top = upload(main,'main','Стрим №1.mp4')
    lower = upload(low,'lower','Нижний экран.mp4')
    code, h, data = api.call(top['url'],headers={'Range':'bytes=12-75'})
    check(code==206 and data==main.read_bytes()[12:76] and h['Content-Range'].startswith('bytes 12-75/'),
          'Source seeking: byte range and actual bytes')
    code, _, _ = api.call(top['url'],headers={'Range':'bytes=999999999-'})
    check(code == 416, 'Out-of-range seek rejected')
    code,_,res = api.call('/api/highlights',{'media_id':top['id'],'length':2,'count':2})
    assert code==200, res
    cs = sorted(res['clips'], key=lambda x:x['start'])
    check(len(cs)==2 and all(0<=c['start']<c['end']<=top['duration']+.02 for c in cs)
          and cs[0]['end'] <= cs[1]['start']+.02, 'Two non-overlapping in-bounds clip suggestions')
    invalid = [
        ('/api/media?kind=main&name=bad.mp4', b'not a video',422),
        ('/api/jobs', {'media_id':top['id'],'start':2,'end':1},400),
        ('/api/jobs', {'media_id':top['id'],'start':0,'end':99},400),
        ('/api/jobs', {'media_id':top['id'],'start':0,'end':1,'split':1.2},400),
        ('/api/jobs', {'media_id':'a'*32,'start':0,'end':1},404),
        ('/api/highlights', {'media_id':top['id'],'count':0,'length':2},400),
    ]
    for ix,(route,payload,expected) in enumerate(invalid):
        sc,_,error = api.call(route,payload)
        check(sc==expected and bool(error.get('error')), f'Invalid input {ix+1}: {route} -> {expected}')
    one = d/'own-lower.mp4'
    done_url = api.export({'media_id':top['id'],'lower_id':lower['id'],'start':.1,'end':1.7,
                           'split':.6,'framing':'cover'},one)
    verify_media(one,1.6,'Own lower')
    red = pixel(one,.2,540,530)
    green1, green2 = pixel(one,.1,540,1590),pixel(one,1.35,540,1590)
    check(red[0]>2*red[1] and red[0]>red[2]*2, 'Top panel shows selected opening calibration slate')
    check(all(g>max(r,b)*2 for r,g,b in (green1,green2)), 'Own 0.4s lower repeats under 1.6s clip')
    ratio = tone_ratio(one)
    check(ratio>15, f'Main 440 Hz retained, lower 880 Hz excluded (ratio {ratio:.0f}:1)')
    two = d/'built-in-orbit.mp4'
    api.export({'media_id':top['id'],'start':1.2,'end':6.2,'split':.6,'framing':'contain','loop':'orbit'},two)
    verify_media(two,5.0,'Built-in loop')
    dark = pixel(two,.3,540,50)
    sunset = pixel(two,.3,540,503)
    check(max(dark)<65 and sunset[0]>110 and sunset[0]>sunset[2]*1.4,
          f'Contain bars plus movie sunset after 1.2s trim: {dark}, {sunset}')
    a,b = bottom(two,.3), bottom(two,.8)
    diff = sum(abs(x-y) for x,y in zip(a,b))/len(a)
    check(diff>.45 and max(a)-min(a)>60, f'Built-in bottom contains moving nonblank imagery (mean Δ={diff:.2f})')
    if args.ui_logic:
        script = ROOT/'tests'/'test_ui_logic.cjs'
        out = sp.check_output(['node',str(script),url,str(main),str(low),str(d)],text=True,timeout=200)
        check('two completed' in out, 'Real UI JS with simulated DOM: preview/import/select/batch/download')
        for n in (1, 2):
            verify_media(d/f'batch-{n}.mp4',2,f'JS batch #{n}')
    if args.browser:
        browser_test(url,main,low,d)
    if args.keep_demo:
        demo = d/'night-drive-demo.mp4'
        api.export({'media_id':top['id'],'start':1.85,'end':6.85,'split':.60,
                    'framing':'cover','loop':'orbit'},demo)
        verify_media(demo,5,'Release demo')
    code,_,obj = api.call('/api/clear',{})
    check(code==200 and obj.get('ok') and api.call(top['url'])[0]==404 and api.call(done_url)[0]==404,
          'Clear session removes imported copies and exports')
    check(main.exists() and low.exists(), 'Original files remain after session clear')
    if args.keep_demo:
        args.keep_demo.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(demo,args.keep_demo)


def main_cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--keep-demo',type=Path)
    p.add_argument('--browser',action='store_true')
    p.add_argument('--ui-logic',action='store_true')
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='clipdeck-qa-') as name:
        d=Path(name)
        main,low=fixtures(d)
        with (d/'server.log').open('w',encoding='utf-8') as log:
            env=dict(os.environ,PYTHONIOENCODING='utf-8')
            proc=sp.Popen([sys.executable,'-u',str(ROOT/'server.py'),'--port','0','--no-browser',
                           '--data-dir',str(d/'session')],cwd=ROOT,env=env,stdout=sp.PIPE,stderr=log,
                          encoding='utf-8')
            try:
                line=proc.stdout.readline()
                hit=re.search(r'http://127\.0\.0\.1:\d+/',line)
                if not hit:
                    raise RuntimeError('Server did not announce loopback URL: '+line)
                suite(d,hit.group(0),main,low,args)
            except Exception:
                log.flush()
                print((d/'server.log').read_text(encoding='utf-8',errors='replace')[-2400:],file=sys.stderr)
                raise
            finally:
                if os.name=='posix' and proc.poll() is None:
                    proc.send_signal(signal.SIGINT)
                elif proc.poll() is None:
                    proc.terminate()
                try:
                    proc.communicate(timeout=10)
                except sp.TimeoutExpired:
                    proc.kill();proc.communicate()
    print(f'PASS: {N} checks')


if __name__=='__main__':
    main_cli()
