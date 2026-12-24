/* Makes speech on this device: text -> pronunciation (eSpeak) -> Kokoro voice -> MP3.
   Text never leaves the device; the only download is the voice model. */
import * as ort from './ort.wasm.min.mjs';
import {phonemize} from './phonemizer.js';
import {Mp3Encoder} from './lamejs.js';
const MODEL='https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231/onnx/model_quantized.onnx';
const RATE=24000,KBPS=64,FRAME=192,FRAME_SECS=576/RATE;/* 64 kbps at 24 kHz: every MP3 frame is 192 bytes and 24 ms */
const VOCAB={";":1,":":2,",":3,".":4,"!":5,"?":6,"—":9,"…":10,"\"":11,"(":12,")":13,"“":14,"”":15," ":16,"̃":17,"ʣ":18,"ʥ":19,"ʦ":20,"ʨ":21,"ᵝ":22,"ꭧ":23,"A":24,"I":25,"O":31,"Q":33,"S":35,"T":36,"W":39,"Y":41,"ᵊ":42,"a":43,"b":44,"c":45,"d":46,"e":47,"f":48,"h":50,"i":51,"j":52,"k":53,"l":54,"m":55,"n":56,"o":57,"p":58,"q":59,"r":60,"s":61,"t":62,"u":63,"v":64,"w":65,"x":66,"y":67,"z":68,"ɑ":69,"ɐ":70,"ɒ":71,"æ":72,"β":75,"ɔ":76,"ɕ":77,"ç":78,"ɖ":80,"ð":81,"ʤ":82,"ə":83,"ɚ":85,"ɛ":86,"ɜ":87,"ɟ":90,"ɡ":92,"ɥ":99,"ɨ":101,"ɪ":102,"ʝ":103,"ɯ":110,"ɰ":111,"ŋ":112,"ɳ":113,"ɲ":114,"ɴ":115,"ø":116,"ɸ":118,"θ":119,"œ":120,"ɹ":123,"ɾ":125,"ɻ":126,"ʁ":128,"ɽ":129,"ʂ":130,"ʃ":131,"ʈ":132,"ʧ":133,"ʊ":135,"ʋ":136,"ʌ":138,"ɣ":139,"ɤ":140,"χ":142,"ʎ":143,"ʒ":147,"ʔ":148,"ˈ":156,"ˌ":157,"ː":158,"ʰ":162,"ʲ":164,"↓":169,"→":171,"↗":172,"↘":173,"ᵻ":177};
let session;const styles={};

async function getModel(){
  /* cache name kept from the first voice test, so phones that ran it need not download again */
  const cache=await caches.open('voice-test').catch(()=>null),hit=await cache?.match(MODEL);
  if(hit)return hit.arrayBuffer();
  const r=await fetch(MODEL);if(!r.ok)throw Error('The voice download failed. Check the connection and try again.');
  const total=+r.headers.get('content-length')||92361116,parts=[],reader=r.body.getReader();let got=0;
  for(;;){const {done,value}=await reader.read();if(done)break;parts.push(value);got+=value.length;postMessage({download:Math.min(1,got/total)})}
  const blob=new Blob(parts);
  try{await cache?.put(MODEL,new Response(blob))}catch(e){console.warn(e)}
  return blob.arrayBuffer();
}

/* Text clean-up adapted from kokoro-js (Apache 2.0). */
function year(e){
  if(e.includes(':')){const [h,m]=e.split(':').map(Number);return m===0?`${h} o'clock`:m<10?`${h} oh ${m}`:`${h} ${m}`}
  const n=parseInt(e.slice(0,4),10);if(n<1100||n%1000<10)return e;
  const a=e.slice(0,2),b=parseInt(e.slice(2,4),10),s=e.endsWith('s')?'s':'';
  if(n%1000>=100){if(b===0)return`${a} hundred${s}`;if(b<10)return`${a} oh ${b}${s}`}
  return`${a} ${b}${s}`;
}
function money(e){
  const d=e[0]==='$',unit=d?'dollar':'pound',v=e.slice(1);
  if(isNaN(Number(v)))return`${v} ${unit}s`;
  if(!v.includes('.'))return`${v} ${unit}${v==='1'?'':'s'}`;
  const [a,b]=v.split('.'),c=parseInt(b.padEnd(2,'0'),10);
  return`${a} ${unit}${a==='1'?'':'s'} and ${c} ${d?(c===1?'cent':'cents'):(c===1?'penny':'pence')}`;
}
const tidy=t=>t.replace(/[\u2018\u2019]/g,"'").replace(/[\u201c\u201d\u00ab\u00bb]/g,'"').replace(/[^\S \n]/g,' ').replace(/  +/g,' ')
  .replace(/\bD[Rr]\.(?= [A-Z])/g,'Doctor').replace(/\b(?:Mr\.|MR\.(?= [A-Z]))/g,'Mister').replace(/\b(?:Ms\.|MS\.(?= [A-Z]))/g,'Miss').replace(/\b(?:Mrs\.|MRS\.(?= [A-Z]))/g,'Mrs')
  .replace(/\bSt\.(?= [A-Z])/g,'Saint').replace(/\bProf\.(?= [A-Z])/g,'Professor').replace(/\be\.g\.,?/gi,'for example').replace(/\bi\.e\.,?/gi,'that is').replace(/\betc\.(?! [A-Z])/gi,'etc')
  .replace(/\b(?:[A-Z]\.){2,}(?= [a-z]|,)/g,m=>m.replace(/\./g,'')).replace(/(?<=\b[A-Z])\.(?=[A-Z]\.)/g,'')
  .replace(/(?<![$\u00a3\d,.])(?:\b\d{4}s?\b|\b(?:[1-9]|1[0-2]):[0-5]\d\b)(?![,.]\d)/g,year).replace(/(\d),(?=\d{3})/g,'$1')
  .replace(/[$\u00a3]\d+(?:\.\d+)?(?: hundred| thousand| (?:[bm]|tr)illion)*\b/gi,money)
  .replace(/(\d*)\.(\d+)/g,(_,a,b)=>`${a} point ${[...b].join(' ')}`).replace(/(\d)[-\u2013](?=\d)/g,'$1 to ').trim();
const MARKS=/(\s*[;:,.!?\u00a1\u00bf\u2014\u2026"()[\]{}]+\s*)+/g;
async function sounds(text){
  const t=tidy(text);let out='',at=0;
  const say=async s=>{if(/[\p{L}\p{N}]/u.test(s))out+=(await phonemize(s,'en-us')).join(' ')};
  for(const m of t.matchAll(MARKS)){await say(t.slice(at,m.index));out+=m[0].replace(/[[{]/g,'(').replace(/[\]}]/g,')');at=m.index+m[0].length}
  await say(t.slice(at));
  return out.replace(/\u02b2/g,'j').replace(/r/g,'\u0279').replace(/x/g,'k').replace(/\u026c/g,'l').replace(/ z(?=[;:,.!?\u2014\u2026" ]|$)/g,'z').trim();
}
/* Kokoro takes at most 510 sounds at once: break longer sentences at a comma or a space */
function pieces(p){
  const out=[];
  while([...p].length>500){
    const s=p.slice(0,500);let k=Math.max(...[...',;:\u2014'].map(c=>s.lastIndexOf(c)))+1;
    if(k<150)k=s.lastIndexOf(' ')+1;if(k<1)k=500;
    out.push(p.slice(0,k));p=p.slice(k);
  }
  return out.concat(p);
}
async function speak(text,voice){
  const style=styles[voice]??=new Float32Array(await (await fetch(voice+'.bin')).arrayBuffer()),out=[];
  for(const p of pieces(await sounds(text))){
    const t=[...p].map(c=>VOCAB[c]).filter(n=>n!=null);if(!t.length)continue;
    const at=Math.min(t.length,509)*256,ids=BigInt64Array.from([0,...t,0],BigInt);
    const r=await session.run({
      [session.inputNames.find(n=>n==='input_ids'||n==='tokens')]:new ort.Tensor('int64',ids,[1,ids.length]),
      style:new ort.Tensor('float32',style.slice(at,at+256),[1,256]),speed:new ort.Tensor('float32',new Float32Array([1]),[1])});
    out.push(r[session.outputNames[0]].data);
  }
  return out;
}
/* every sentence is its own MP3 run, so runs can simply be joined and their lengths added up */
function mp3(chunks,gap){
  const enc=new Mp3Encoder(1,RATE,KBPS),out=[];let n=0;
  for(const c of [...chunks,new Float32Array(Math.round(RATE*gap))]){
    const pcm=new Int16Array(c.length);for(let i=0;i<c.length;i++)pcm[i]=Math.max(-1,Math.min(1,c[i]))*32767;
    for(let i=0;i<pcm.length;i+=1152){const b=enc.encodeBuffer(pcm.subarray(i,i+1152));if(b.length){out.push(new Uint8Array(b));n+=b.length}}
  }
  const b=enc.flush();if(b.length){out.push(new Uint8Array(b));n+=b.length}
  const all=new Uint8Array(n);let o=0;for(const x of out){all.set(x,o);o+=x.length}
  if(n%FRAME)throw Error('Unexpected MP3 frame size.');
  return{data:all,secs:n/FRAME*FRAME_SECS};
}
onmessage=async({data:m})=>{
  try{
    if(m.threads){
      ort.env.wasm.numThreads=m.threads;ort.env.wasm.wasmPaths=new URL('./',import.meta.url).href;
      session=await ort.InferenceSession.create(new Uint8Array(await getModel()),{executionProviders:['wasm']});
      postMessage({ok:true});
    }else{
      const r=mp3(await speak(m.text,m.voice),m.gap);
      postMessage({ok:true,...r},[r.data.buffer]);
    }
  }catch(e){postMessage({error:String(e?.message||e)})}
};
