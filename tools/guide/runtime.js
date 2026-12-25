function renderer(code) {
 let bytes,heap=21000000;
 const env={
   g_malloc0(n) {
     const p=heap;
     heap+=Math.ceil(Number(n)/16)*16;
     if(heap>bytes.length) throw Error('Renderer memory exceeded');
     bytes.fill(0,p,heap);
     return BigInt(p);
   },
   g_free(){},fflush(){return 0},
   powf:Math.pow,tanhf:Math.tanh,sqrtf:Math.sqrt,cosf:Math.cos,
   memset(p,x,n){bytes.fill(Number(x),Number(p),Number(p)+Number(n));return p},
   __multi3(dest,a,b,c,d){
      const value=(BigInt.asUintN(64,a)+(b<<64n))*(BigInt.asUintN(64,c)+(d<<64n));
      const view=new DataView(bytes.buffer);
      view.setBigUint64(dest,value,true);view.setBigUint64(dest+8,value>>64n,true);
   }
 };
 const wasm=new WebAssembly.Instance(new WebAssembly.Module(code),{env}).exports;
 const mem=wasm.memory.buffer;
 bytes=new Uint8Array(mem);
 const args=new Uint32Array(mem,2000000,7),ptr=new Uint32Array(mem,2004000,10);
 let priorSeed=-1,priorProfile=-1,priorOrdinal=-1;
 function frame(seed,age,mask=63,profile=629,absolute=false,ordinal=0){
    const step=priorSeed<0?0:priorSeed!==seed?1:(priorProfile!==profile||priorOrdinal!==ordinal)?2:3;
    if(step===1)heap=27000000;
    if(step>1)heap=34000000;
    args.set([seed,age,mask,step,absolute?1:0,profile,ordinal]);
    if(wasm.render()!==0)throw Error('Renderer stopped');
    priorSeed=seed;priorProfile=profile;priorOrdinal=ordinal;
    return {pixels:new Uint8ClampedArray(mem,3000000,17039360),start:ptr[0],duration:ptr[1],rise:ptr[2],
     clouds:new Uint8Array(mem,ptr[3],4*487424),glow:new Uint8Array(mem,ptr[4],121856),bolt:new Uint8Array(mem,ptr[5],121856),
     letters:new Uint8Array(mem,ptr[6],121856),masks:new Uint8Array(mem,ptr[7],3290),counts:new Uint8Array(mem,ptr[8],94),field:ptr[9],
     trace:new Uint8Array(mem,2006000,ptr[1]*4),schedule:new Uint32Array(mem,2010000,480),heap};
 }
 return frame;
}
