"""Makes real audio in one browser, moves the file to another, and plays it there.
KOKORO is a local copy of the voice model, e.g. kokoro-v1.0.int8.onnx from github.com/thewh1teagle/kokoro-onnx."""
import functools,http.server,os,re,sys,threading,time,zipfile
from playwright.sync_api import sync_playwright
model=os.environ['KOKORO']; PORT=8766
def page(n,ps): return f'<html xmlns="http://www.w3.org/1999/xhtml"><body><h2>Chapter {n}</h2>'+''.join(f'<p>{x}</p>' for x in ps)+'</body></html>'
def epub(name,title,chapters):
    with zipfile.ZipFile(name,'w') as z:
        z.writestr('mimetype','application/epub+zip')
        z.writestr('META-INF/container.xml','<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="c.opf"/></rootfiles></container>')
        z.writestr('c.opf',f'<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>{title}</dc:title></metadata><manifest>'+''.join(f'<item id="i{i}" href="{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(chapters)))+'</manifest><spine>'+''.join(f'<itemref idref="i{i}"/>' for i in range(len(chapters)))+'</spine></package>')
        for i,c in enumerate(chapters): z.writestr(f'{i}.xhtml',page(i+1,c))
epub('v.epub','Voices',[['Mr. Brown paid $3.50 in 1984.','He <em>smiled</em>, slowly.'],['The end came quietly.']])
epub('w.epub','Other',[['Different words here.']])
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.wasm':'application/wasm'}
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path=='/voice/model': d=open(model,'rb').read()
        elif self.path.endswith('/worker.mjs'): d=re.sub(rb"const MODEL='[^']+'",b"const MODEL='model'",open('../voice/worker.mjs','rb').read())
        else: return super().do_GET()
        self.send_response(200); self.send_header('content-length',str(len(d))); self.send_header('content-type','text/javascript' if self.path.endswith('.mjs') else 'application/octet-stream'); self.end_headers(); self.wfile.write(d)
s=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),functools.partial(H,directory='..')); threading.Thread(target=s.serve_forever,daemon=True).start()
errs=[]
def open_reader(b,book):
    c=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,accept_downloads=True); g=c.new_page()
    g.on('pageerror',lambda e:errs.append(str(e))); g.on('console',lambda m:print('console',m.type,m.text[:200]) if m.type in('error','warning') else None)
    g.goto(f'http://127.0.0.1:{PORT}/')
    for i in range(100):
        try:
            if g.evaluate('crossOriginIsolated&&document.readyState==="complete"'): break
        except Exception: pass
        g.wait_for_timeout(50)
    g.set_input_files('#file',book); g.click('.open'); g.wait_for_selector('#content p'); return g
def until(g,js,secs=20):
    t=time.time()
    while time.time()-t<secs:
        if g.evaluate(js): return
        g.wait_for_timeout(60)
    raise AssertionError((js,g.inner_text('#makenote'),g.evaluate('[line,player.currentTime,chap]')))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--autoplay-policy=user-gesture-required'])
    # laptop: make, pause, carry on, save
    g=open_reader(b,'v.epub'); g.click('#look'); g.click('#voicesetup'); assert g.is_disabled('#savefile')
    g.select_option('#makewhat','all'); g.click('#make'); until(g,"/^Section 1/.test($('#makenote').textContent)",40); g.screenshot(path='s6.png')
    g.click('#make'); until(g,"!making"); assert 'Paused' in g.inner_text('#makenote'); part=g.evaluate("(async()=>(await req(store('audio').getAll())).map(x=>[x.key.slice(0,5),x.segs.length]))()"); print('paused with',part); assert part[0][0]=='part|' and part[0][1]>0
    g.click('#make'); until(g,"!making",40); print(g.inner_text('#makenote')); assert 'Done' in g.inner_text('#makenote')
    recs=g.evaluate("(async()=>(await req(store('audio').getAll())).map(x=>({key:x.key,times:x.times,secs:x.secs,size:x.blob.size,n:x.segs.length})))()"); print(recs); assert len(recs)==2 and recs[0]['n']==3
    real=g.evaluate("(async()=>{const r=(await req(store('audio').getAll()))[0];const a=new Audio(URL.createObjectURL(r.blob));await new Promise((ok,no)=>{a.onloadedmetadata=ok;a.onerror=no});return a.duration})()"); print('player length',real); assert abs(real-recs[0]['secs'])<.15
    with g.expect_download() as d: g.click('#savefile')
    d.value.save_as('v.readeraudio'); print('saved',d.value.suggested_filename,os.path.getsize('v.readeraudio'))
    # phone: wrong book and damaged files are refused, the right one plays through both sections
    g=open_reader(b,'w.epub'); g.click('#look'); g.click('#voicesetup'); g.set_input_files('#audiofile','v.readeraudio'); until(g,"/not this book/.test($('#makenote').textContent)")
    g=open_reader(b,'v.epub'); g.click('#look'); g.click('#voicesetup')
    open('bad.readeraudio','wb').write(open('v.readeraudio','rb').read()[:-500]); g.set_input_files('#audiofile','bad.readeraudio'); until(g,"/damaged/.test($('#makenote').textContent)")
    g.set_input_files('#audiofile','w.epub'); until(g,"/not a Reader audio/.test($('#makenote').textContent)")
    g.set_input_files('#audiofile','v.readeraudio'); until(g,"/Added 2/.test($('#makenote').textContent)"); g.screenshot(path='s7.png'); g.click('#voicebox .close')
    g.click('#listen'); until(g,"player.currentTime>.3&&!player.paused"); assert g.input_value('#voice')=='af_heart'
    shown="[...CSS.highlights.get('speaking')][0].toString()"
    until(g,"line===1"); assert g.evaluate(shown)=='Mr. Brown paid $3.50 in 1984.',g.evaluate(shown); g.screenshot(path='s8.png')
    g.click('#play'); t=g.evaluate('player.currentTime'); g.wait_for_timeout(300); assert g.evaluate('player.paused') and g.evaluate('player.currentTime')==t
    g.click('#fwd1'); assert g.evaluate('line')==2; g.click('#play'); until(g,"!player.paused&&player.currentTime>=clip.times[2]-.05")
    g.click('#back1'); until(g,"line===1&&!player.seeking&&player.currentTime<clip.times[2]"); g.select_option('#rate','2'); assert g.evaluate('player.playbackRate')==2
    until(g,"chap===1&&!player.paused&&player.currentTime>.1"); assert g.evaluate('player.playbackRate')==2
    until(g,"!listening",15); assert 'end of the book' in g.inner_text('#note')
    g.reload(); g.click('.open'); g.wait_for_selector('#content p'); g.click('#listen'); until(g,"player.currentTime>.2&&!player.paused"); g.click('#stop'); assert g.evaluate('player.paused')
    g.on('dialog',lambda d:d.accept()); g.click('#look'); g.click('#voicesetup'); g.click('#dropaudio'); until(g,"/No Heart audio/.test($('#makenote').textContent)"); assert g.evaluate("(async()=>(await req(store('audio').getAllKeys())).length)()")==0
    print('voices ok, page errors',errs); assert not errs
    b.close()
