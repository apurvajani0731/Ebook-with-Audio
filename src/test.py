import os,zipfile,io,functools,threading,http.server
from playwright.sync_api import sync_playwright
def ch(n): return f'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><h2 id="s">Chapter {n}</h2>'+''.join(f'<p>Paragraph {i}. The river moved slowly past the old town, and nobody on the bank was in any hurry to leave before evening.</p>' for i in range(30))+'<script>window.pwned=1</script><img src="x.png" onerror="window.pwned=1"/><a href="javascript:window.pwned=1">bad</a></body></html>'
with zipfile.ZipFile('t.epub','w') as z:
    z.writestr('mimetype','application/epub+zip')
    z.writestr('META-INF/container.xml','<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>')
    z.writestr('O/c.opf','<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>The Slow River</dc:title><dc:creator>Test Author</dc:creator></metadata><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="b.xhtml" media-type="application/xhtml+xml"/><item id="n" href="t.ncx" media-type="application/x-dtbncx+xml"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
    z.writestr('O/a.xhtml',ch(1)); z.writestr('O/b.xhtml',ch(2))
    z.writestr('O/t.ncx','<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap><navPoint><navLabel><text>The bank</text></navLabel><content src="a.xhtml"/></navPoint><navPoint><navLabel><text>Evening</text></navLabel><content src="b.xhtml#s"/></navPoint></navMap></ncx>')
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory='..'); H.log_message=lambda *a:None
s=http.server.ThreadingHTTPServer(('127.0.0.1',8765),H); threading.Thread(target=s.serve_forever,daemon=True).start()
def settle(pg):  # the first visit reloads once, when sw.js takes over
    for i in range(100):
        try:
            if pg.evaluate('crossOriginIsolated&&document.readyState==="complete"'): return
        except Exception: pass
        pg.wait_for_timeout(50)
    raise AssertionError('not isolated')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM')); pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto('http://127.0.0.1:8765/'); settle(pg); pg.screenshot(path='s0.png')
    pg.set_input_files('#file','t.epub'); pg.wait_for_selector('.book'); pg.screenshot(path='s1.png')
    pg.click('.open'); pg.wait_for_selector('#content p'); w=lambda:pg.inner_text('#where'); print(w())
    pg.screenshot(path='s2.png')
    pg.click('#next'); print(w()); pg.click('#prev')
    for i in range(12): pg.click('#next')
    print(w(),pg.inner_text('#chapter'))
    pg.click('#look'); pg.click('.themes [data-theme=night]'); pg.click('#bigger'); pg.wait_for_timeout(600); pg.screenshot(path='s3.png'); pg.click('#lookbox .close'); print(w())
    pg.click('#contents'); pg.click('#toc li:first-child button'); pg.wait_for_timeout(200); print(w())
    pg.click('#next'); pg.wait_for_timeout(100); before=w(); pg.reload(); pg.click('.open'); pg.wait_for_selector('#content p'); print(before,'|',w())
    # read aloud, with a simulated voice: finish() ends the current sentence
    pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script('''
      const V=(name,lang,localService=true)=>({name,lang,localService,voiceURI:name});
      const list=[V('Grandma','en-US'),V('Cloud','en-US',false),V('Amelie','fr-CA'),V('Karen','en-AU'),V('Daniel','en-GB'),V('Samantha','en-US'),V('Moira','en-IE')];
      window.said=[];
      class U{constructor(t){this.text=t}}
      const s={speaking:false,pending:false,paused:false,cur:null,getVoices:()=>list,addEventListener(){},
        speak(u){this.cur=u;this.speaking=true;said.push(u)},cancel(){const u=this.cur;this.cur=null;this.speaking=false;setTimeout(()=>u?.onerror?.({error:'canceled'}))}};
      Object.defineProperty(window,'speechSynthesis',{value:s});window.SpeechSynthesisUtterance=U;
      window.finish=()=>{const u=s.cur;s.cur=null;s.speaking=false;u.onend()};
    ''')
    pg.goto('http://127.0.0.1:8765/'); settle(pg); pg.set_input_files('#file','t.epub'); pg.click('.open'); pg.wait_for_selector('#content p')
    last=lambda:pg.evaluate("said.at(-1).text"); count=lambda:pg.evaluate("said.length"); shown=lambda:pg.evaluate("[...CSS.highlights.get('speaking')][0].toString()")
    def until(t):  # the CSP blocks wait_for_function
        for i in range(100):
            if last()==t: return
            pg.wait_for_timeout(20)
        raise AssertionError((t,last()))
    pg.click('#listen'); assert last()=='Chapter 1' and shown()=='Chapter 1',last()
    assert pg.locator('#voice option').all_inner_texts()==['Samantha, female','Daniel, male','Karen, female','Better voices…'],pg.locator('#voice option').all_inner_texts()
    pg.evaluate('finish()'); assert last()=='Paragraph 0.',last()
    pg.evaluate('finish()'); assert last().startswith('The river'); pg.screenshot(path='s4.png')
    pg.click('#fwd1'); assert last()=='Paragraph 1.'; pg.click('#back1'); assert last().startswith('The river')
    n=count(); pg.click('#play'); pg.wait_for_timeout(50); assert count()==n and not pg.evaluate('speechSynthesis.speaking')
    pg.click('#play'); assert count()==n+1 and last().startswith('The river')
    pg.select_option('#rate','1.5'); pg.select_option('#voice','Daniel'); assert pg.evaluate("[said.at(-1).rate,said.at(-1).voice.name]")==[1.5,'Daniel']
    first=w(); pg.keyboard.press('ArrowLeft'); assert w()==first  # arrow keys in the voice menu do not turn pages
    pg.evaluate("document.activeElement.blur()"); pg.keyboard.press('ArrowRight'); assert w()!=first
    on=lambda:pg.evaluate("(()=>{const r=[...CSS.highlights.get('speaking')][0].getClientRects()[0];return r.left>=0&&r.left<innerWidth})()"); assert on()
    seen=set()
    for i in range(400):
        if 'Evening' in pg.inner_text('#chapter'): break
        pg.evaluate('finish()'); pg.wait_for_timeout(5); assert on(),last(); seen.add(w())
    until('Chapter 2'); assert len(seen)>3
    pg.set_viewport_size({'width':844,'height':390}); pg.wait_for_timeout(300); assert on(); pg.screenshot(path='s5.png')
    pg.click('#stop'); assert not pg.evaluate("speechSynthesis.speaking||CSS.highlights.has('speaking')") and pg.is_visible('#listen')
    pg.click('#listen'); pg.click('#contents'); pg.click('#toc li:first-child button'); until('Chapter 1')
    pg.click('#contents'); pg.click('#toc li:last-child button'); until('Chapter 2')
    for i in range(200):
        if not pg.is_visible('#player'): break
        pg.evaluate('finish()'); pg.wait_for_timeout(5)
    assert 'end of the book' in pg.inner_text('#note')
    pg.click('#listen'); pg.click('#back'); assert not pg.evaluate('speechSynthesis.speaking')
    pg.reload(); pg.click('.open'); pg.click('#listen'); assert pg.evaluate("[said.at(-1).rate,said.at(-1).voice.name]")==[1.5,'Daniel']
    # sentence splitting: abbreviations, inline tags, note markers, line breaks, ornaments
    pg.click('#stop')
    got=pg.evaluate('''()=>{content.innerHTML='<p>Mr. Brown <em>met</em>\\nJ. Smith.<sup><a>4</a></sup> He left!</p><p>* * *</p><p>One line<br>two</p><div>Out<p>in</p>after</div>';return readLines().map(l=>[l.text.slice(l.a,l.b),span(l,l.a,l.b).toString().replace(/\\s/g,' ')])}''')
    print(got); assert [g[0] for g in got]==['Mr. Brown met J. Smith.','He left!','One line','two','Out','in','after']
    print('read aloud ok')
    print('pwned',pg.evaluate('window.pwned'),'errors',errs)
    b.close()
