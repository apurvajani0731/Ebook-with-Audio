import json, shutil
from PIL import Image, ImageDraw
h=open('app.html').read()
z=open('node_modules/jszip/dist/jszip.min.js').read().replace('</script','<\\/script')
d='../'
open(d+'index.html','w').write(h.replace('/*JSZIP*/',z))
json.dump({"name":"Reader","short_name":"Reader","start_url":"./","display":"standalone","background_color":"#f7f8f6","theme_color":"#f7f8f6","icons":[{"src":"icon.png","sizes":"512x512","type":"image/png"}]},open(d+'manifest.webmanifest','w'),indent=1)
for f in ['onnxruntime-web/dist/ort.wasm.min.mjs','onnxruntime-web/dist/ort-wasm-simd-threaded.mjs','onnxruntime-web/dist/ort-wasm-simd-threaded.wasm','phonemizer/dist/phonemizer.js','@breezystack/lamejs/dist/lamejs.js']:
    shutil.copyfile('node_modules/'+f,d+'voice/'+f.split('/')[-1])
open(d+'sw.js','w').write('''const C='reader-v2',F=['./','index.html','manifest.webmanifest','icon.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('reader-')&&n!==C).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
// these headers let the voice maker use several processor cores; GitHub Pages cannot send them itself
const share=r=>{if(!r||!r.status)return r;const h=new Headers(r.headers);h.set('Cross-Origin-Opener-Policy','same-origin');h.set('Cross-Origin-Embedder-Policy','require-corp');h.set('Cross-Origin-Resource-Policy','same-origin');return new Response(r.body,{status:r.status,statusText:r.statusText,headers:h})};
// network first, so an update on GitHub reaches the phone; cache when offline
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;e.respondWith(fetch(e.request).then(r=>{if(r.status===200){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})).then(share))});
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
## Better voices
Aa > Better voices makes Heart or Michael audio for a book on the device itself. Text is never uploaded;
the voice model (about 90 MB) is downloaded once from Hugging Face. A laptop is best for a whole book:
make the audio, tap Save audio file, copy the file to the phone, and add it to the same book there.

Includes JSZip (MIT), ONNX Runtime Web (MIT), Kokoro voices and text rules from kokoro-js (Apache 2.0),
lamejs (LGPL 3.0) and phonemizer.js (Apache 2.0), which contains eSpeak NG (GPL 3.0).
''')
