import json
from PIL import Image, ImageDraw
h=open('app.html').read()
z=open('node_modules/jszip/dist/jszip.min.js').read().replace('</script','<\\/script')
d='../'
open(d+'index.html','w').write(h.replace('/*JSZIP*/',z))
json.dump({"name":"Reader","short_name":"Reader","start_url":"./","display":"standalone","background_color":"#f7f8f6","theme_color":"#f7f8f6","icons":[{"src":"icon.png","sizes":"512x512","type":"image/png"}]},open(d+'manifest.webmanifest','w'),indent=1)
open(d+'sw.js','w').write('''const C='reader-v1',F=['./','index.html','manifest.webmanifest','icon.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
// network first, so an update on GitHub reaches the phone; cache when offline
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
''')
S=2048; im=Image.new('RGB',(S,S),'#2f6f73'); g=ImageDraw.Draw(im)
def page(pts): g.polygon([(x*4,y*4) for x,y in pts],fill='#f7f8f6')
page([(96,150),(170,138),(246,168),(246,384),(170,354),(96,366)])
page([(416,150),(342,138),(266,168),(266,384),(342,354),(416,366)])
im.resize((512,512),Image.LANCZOS).save(d+'icon.png')
open(d+'README.md','w').write('''# Reader

A private EPUB reader. It runs fully in the browser: no server, account or API cost.
Books are stored only on the device you add them on. Do not commit books to this repo.

## Publish on GitHub Pages
1. Create a repository and upload index.html, sw.js, manifest.webmanifest and icon.png to its root.
2. In Settings > Pages, choose "Deploy from a branch", branch main, folder / (root).
3. Open the Pages address in Safari, tap Share, then Add to Home Screen.
4. Open it from the home screen and add your books there.

The site is public on a free GitHub account, but your books are not on it.
Includes JSZip (MIT licence).
''')
