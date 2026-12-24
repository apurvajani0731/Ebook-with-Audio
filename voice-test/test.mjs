import lines from './lines.mjs';
const MODEL='https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231/onnx/model_quantized.onnx';
const RATE=24000,$=s=>document.querySelector(s);
const save=(k,v)=>{try{v==null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch{}};
const load=k=>{try{return localStorage.getItem(k)}catch{return null}};
/* written before each risky step, so a page killed by the phone can report where it stopped */
const stage=s=>{save('voice-test-stage',s);if(s)$('#status').textContent=s};

async function prepare(){
  if('serviceWorker' in navigator&&!crossOriginIsolated&&!sessionStorage.getItem('reloaded')){
    try{
      const r=await navigator.serviceWorker.register('sw.js',{scope:'./'}),w=r.installing||r.waiting;
      if(w)await Promise.race([new Promise(ok=>w.addEventListener('statechange',()=>w.state==='activated'&&ok())),new Promise(ok=>setTimeout(ok,5000))]);
      sessionStorage.setItem('reloaded','1');location.reload();return;
    }catch(e){console.warn(e)}
  }
  const died=load('voice-test-stage');
  if(died){
    $('#crash').hidden=false;
    $('#crash').textContent='Last time, the page stopped here: '+died+' Please send a screenshot of this. The next try will use one core, which needs less memory.';
    save('voice-test-single','1');stage(null);
  }
  $('#start').disabled=false;$('#start').textContent='Start the test';
}

async function getModel(){
  const cache=await caches.open('voice-test').catch(()=>null),hit=await cache?.match(MODEL);
  if(hit)return hit.arrayBuffer();
  const r=await fetch(MODEL);if(!r.ok)throw Error('The voice download failed ('+r.status+').');
  const total=+r.headers.get('content-length')||92361271,parts=[],reader=r.body.getReader();let got=0;
  for(;;){
    const {done,value}=await reader.read();if(done)break;
    parts.push(value);got+=value.length;$('#bar').value=Math.min(1,got/total);
    $('#status').textContent=`Downloading the voices: ${Math.round(got/1e6)} of ${Math.round(total/1e6)} MB`;
  }
  const blob=new Blob(parts);parts.length=0;
  try{await cache?.put(MODEL,new Response(blob))}catch(e){console.warn(e)}
  return blob.arrayBuffer();
}

const ask=(w,m,move=[])=>new Promise((ok,no)=>{
  w.onmessage=e=>e.data.error?no(Error(e.data.error)):ok(e.data);
  w.onerror=e=>no(Error(e.message||'The voice engine could not start.'));
  w.postMessage(m,move);
});
async function engine(threads){
  stage(`Loading the voices with ${threads} core${threads>1?'s':''}.`);
  const w=new Worker('worker.mjs',{type:'module'}),model=await getModel();
  try{await ask(w,{model,threads},[model]);return w}catch(e){w.terminate();throw e}
}
function wav(chunks){
  const n=chunks.reduce((s,c)=>s+c.length,0),b=new DataView(new ArrayBuffer(44+n*2));
  const str=(o,s)=>[...s].forEach((c,i)=>b.setUint8(o+i,c.charCodeAt(0)));
  str(0,'RIFF');b.setUint32(4,36+n*2,true);str(8,'WAVEfmt ');b.setUint32(16,16,true);b.setUint16(20,1,true);b.setUint16(22,1,true);
  b.setUint32(24,RATE,true);b.setUint32(28,RATE*2,true);b.setUint16(32,2,true);b.setUint16(34,16,true);str(36,'data');b.setUint32(40,n*2,true);
  let o=44;for(const c of chunks)for(const x of c){b.setInt16(o,Math.max(-1,Math.min(1,x))*32767,true);o+=2}
  return new Blob([b],{type:'audio/wav'});
}

$('#start').onclick=async()=>{
  $('#start').disabled=true;$('#start').textContent='Testing…';$('#busy').hidden=false;$('#crash').hidden=true;
  let lock,w;
  try{lock=await navigator.wakeLock?.request('screen')}catch{}
  try{
    stage('Downloading the voices.');await getModel();
    let threads=crossOriginIsolated&&!load('voice-test-single')?Math.min(4,navigator.hardwareConcurrency||1):1,t=performance.now();
    try{w=await engine(threads)}catch(e){if(threads===1)throw e;console.warn(e);threads=1;t=performance.now();w=await engine(1)}
    const ready=performance.now()-t;let made=0,spent=0,first=0,slowest=Infinity;
    $('#bar').value=0;let n=0;
    for(const [id,voice] of [['heart','af_heart'],['michael','am_michael']]){
      const chunks=[];
      for(let line=0;line<lines.length;line++){
        stage(`Making ${id==='heart'?'Heart':'Michael'}, sentence ${line+1} of ${lines.length}, with ${threads} core${threads>1?'s':''}.`);
        const {audio,ms}=await ask(w,{voice,line});
        const secs=audio.length/RATE;made+=secs;spent+=ms/1000;first||=ms/1000;slowest=Math.min(slowest,secs/(ms/1000));
        chunks.push(audio,new Float32Array(RATE*.25));$('#bar').value=++n/(lines.length*2);
      }
      $('#'+id+' audio').src=URL.createObjectURL(wav(chunks));$('#'+id).hidden=false;
    }
    const speed=made/spent;
    $('#result').textContent=`${speed>=2.4?'Fast enough, even for 2× reading.':speed>=1.3?'Fast enough for normal reading, not for 2×.':'Too slow to read live.'}
Makes ${speed.toFixed(1)} seconds of speech per second (slowest sentence ${slowest.toFixed(1)})
First sentence ready in ${first.toFixed(1)} s
Voices loaded in ${(ready/1000).toFixed(1)} s
Cores used: ${threads}`;
    $('#done').hidden=false;$('#busy').hidden=true;
  }catch(e){
    console.error(e);$('#result').textContent='The test stopped: '+e.message;$('#done').hidden=false;$('#busy').hidden=true;
  }
  stage(null);w?.terminate();lock?.release().catch(()=>{});
  $('#start').disabled=false;$('#start').textContent='Run again';
};
prepare();
