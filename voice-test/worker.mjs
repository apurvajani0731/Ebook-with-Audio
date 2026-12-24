import * as ort from './ort.wasm.min.mjs';
import lines from './lines.mjs';
let session;const styles={};
onmessage=async({data:m})=>{
  try{
    if(m.model){
      ort.env.wasm.numThreads=m.threads;ort.env.wasm.wasmPaths=new URL('./',import.meta.url).href;
      session=await ort.InferenceSession.create(new Uint8Array(m.model),{executionProviders:['wasm']});
      postMessage({ready:true});return;
    }
    const style=styles[m.voice]??=new Float32Array(await (await fetch(m.voice+'.bin')).arrayBuffer());
    const t=lines[m.line].tokens,ids=BigInt64Array.from([0,...t,0],BigInt),at=Math.min(t.length,509)*256;
    const start=performance.now();
    const out=await session.run({
      [session.inputNames.find(n=>n==='input_ids'||n==='tokens')]:new ort.Tensor('int64',ids,[1,ids.length]),
      style:new ort.Tensor('float32',style.slice(at,at+256),[1,256]),
      speed:new ort.Tensor('float32',new Float32Array([1]),[1])});
    const audio=Float32Array.from(out[session.outputNames[0]].data);
    postMessage({audio,ms:performance.now()-start},[audio.buffer]);
  }catch(e){postMessage({error:String(e?.message||e)})}
};
