import zipfile,io,functools,threading,http.server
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
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto('http://127.0.0.1:8765/'); pg.screenshot(path='s0.png')
    pg.set_input_files('#file','t.epub'); pg.wait_for_selector('.book'); pg.screenshot(path='s1.png')
    pg.click('.open'); pg.wait_for_selector('#content p'); w=lambda:pg.inner_text('#where'); print(w())
    pg.screenshot(path='s2.png')
    pg.click('#next'); print(w()); pg.click('#prev')
    for i in range(12): pg.click('#next')
    print(w(),pg.inner_text('#chapter'))
    pg.click('#look'); pg.click('.themes [data-theme=night]'); pg.click('#bigger'); pg.wait_for_timeout(600); pg.screenshot(path='s3.png'); pg.click('#lookbox .close'); print(w())
    pg.click('#contents'); pg.click('#toc li:first-child button'); pg.wait_for_timeout(200); print(w())
    pg.click('#next'); pg.wait_for_timeout(100); before=w(); pg.reload(); pg.click('.open'); pg.wait_for_selector('#content p'); print(before,'|',w())
    print('pwned',pg.evaluate('window.pwned'),'errors',errs)
    b.close()
