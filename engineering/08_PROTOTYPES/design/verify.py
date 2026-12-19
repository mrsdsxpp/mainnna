"""Optional developer smoke; uses installed Playwright and a Chromium binary (CHROMIUM env override).
Open index.html itself without any dependencies. Test does not download tools or use the network."""
from pathlib import Path
import json, os, shutil
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent
def lumin(hexcolor):
    c=[int(hexcolor[i:i+2],16)/255 for i in (0,2,4)]
    v=[s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4 for s in c]
    return sum(a*b for a,b in zip(v,(.2126,.7152,.0722)))
def contrast(a,b):
    x,y=sorted((lumin(a),lumin(b)))
    return (y+.05)/(x+.05)
palette=[("body","f1f4ee","181e23",4.5),("muted","acb8b8","252d33",4.5),("action","101418","c3f574",4.5),("control","798989","252d33",3),("focus","91d5ec","252d33",3),("notice","ffd28b","181e23",4.5)]
out={"contrast":{},"checks":[]}
def ck(name,val):
    assert val,name
    out["checks"].append(name)
for name,a,b,m in palette:
    val=contrast(a,b); ck('contrast:'+name,val>=m);out["contrast"][name]=round(val,2)
with sync_playwright() as pw:
    path=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
    args={"headless":True}
    if path:args["executable_path"]=path
    browser=pw.chromium.launch(**args);out["engine"]=browser.version
    ctx=browser.new_context(viewport={"width":1280,"height":840},offline=True)
    p=ctx.new_page(); errors=[];web=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('request',lambda r:web.append(r.url) if r.url.startswith(('http://','https://')) else None)
    p.goto((base/'index.html').as_uri())
    ck('offline-entry',p.title()=='KINETRA · CUTLINE' and p.locator('#title').inner_text()=='Видеостудия')
    ck('initial-revision',p.locator('#status').inner_text().endswith('r0') and p.locator('#commit').is_disabled())
    p.locator('#split').focus();p.keyboard.press('ArrowRight')
    ck('keyboard-split',p.locator('#split').input_value()=='66' and 'Есть правки' in p.locator('#status').inner_text())
    ck('monitor-split',p.locator('.source').evaluate('(e)=>e.style.height')=='66%' and p.locator('.lower').evaluate('(e)=>e.style.height')=='34%')
    p.locator('#commit').click();ck('commit-sample-only',p.locator('#status').inner_text().endswith('r1') and p.locator('#commit').is_disabled())
    p.locator('#seed').fill('0');ck('invalid-seed',p.locator('#commit').is_disabled() and p.locator('#seed').get_attribute('aria-invalid')=='true')
    p.locator('#undo').click();ck('revert-last-snapshot',p.locator('#seed').input_value()=='37' and p.locator('#split').input_value()=='66')
    p.locator('[data-mode=motion]').click();ck('motion-view',p.locator('#motionView').is_visible() and p.locator('#videoView').is_hidden())
    def dots():return p.locator('#motionBalls').inner_html()
    a=dots();p.locator('#time').focus();p.keyboard.press('ArrowRight');b=dots();p.keyboard.press('ArrowLeft');ck('frame-repeatability',a!=b and a==dots())
    p.locator('#seed').fill('453');ck('changed-seed',a!=dots())
    p.locator('#lang').click();ck('switch-language-no-state-loss',p.locator('html').get_attribute('lang')=='en' and p.locator('#title').inner_text()=='Motion Studio' and p.locator('#seed').input_value()=='453')
    p.locator('[data-mode=queue]').click();ck('no-fake-job',p.locator('#queueView').is_visible() and 'No real jobs' in p.locator('#queueView').inner_text())
    p.locator('#back').click();ck('return-focus',p.evaluate("document.activeElement.dataset.mode==='video'"))
    for width in (360,768,1024,1440):
        p.set_viewport_size({"width":width,"height":840})
        for v in ('video','motion','queue'):
            p.locator('[data-mode='+v+']').click()
            ck(f'no-page-overflow-{width}-{v}',p.evaluate('document.documentElement.scrollWidth <= window.innerWidth'))
    p.locator('#lang').click();p.locator('[data-mode=video]').click()
    p.set_viewport_size({"width":1280,"height":840})
    p.reload();ck('explicit-ephemeral-reset',p.locator('#status').inner_text().endswith('r0'))
    # Optional screenshot output for manual inspection.
    target=os.environ.get('SCREENSHOT_DIR')
    if target:
        d=Path(target);d.mkdir(exist_ok=True,parents=True)
        for k in ('video','motion'):
            p.locator('[data-mode='+k+']').click();p.screenshot(path=str(d/(k+'.png')),full_page=True)
    ck('no-external-requests',not web);ck('no-js-errors',not errors);browser.close()
print(json.dumps(out,ensure_ascii=False,indent=2))
