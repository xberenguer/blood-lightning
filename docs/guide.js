'use strict';
const $=id=>document.getElementById(id),el=(tag,cls='',text='')=>{const e=document.createElement(tag);e.className=cls;e.textContent=text;return e};
const clamp=(n,max)=>Math.min(max,Math.max(0,n)),ms=n=>Math.round(n*1000/60)+' ms';
const gallery=$('catalog');
addEventListener('message',e=>{
 const d=e.data;
 if(e.source!==gallery.contentWindow||d?.app!=='blood-lightning'||!Number.isFinite(d.height))return;
 gallery.style.height=clamp(d.height+3,90000)+'px';
 if(Number.isFinite(d.jump))window.scrollTo(0,scrollY+gallery.getBoundingClientRect().top+d.jump-12);
});
gallery.addEventListener('load',()=>gallery.contentWindow.postMessage('measure-gallery','*'));
let paused=false;
function freeze(img){
 if(!img.naturalWidth||!paused||img.hidden)return;
 const c=el('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;
 c.setAttribute('aria-label',img.alt);
 c.getContext('2d').drawImage(img,0,0);img.after(c);img.hidden=true;
}
$('pause').onclick=()=>{
 paused=!paused;$('pause').setAttribute('aria-pressed',paused);
 $('pause').textContent=paused?'Resume motion':'Pause motion';
 for(const img of document.querySelectorAll('img.motion')){
  if(paused)freeze(img);
  else if(img.hidden){img.nextElementSibling.remove();img.hidden=false}
 }
};
for(const img of document.querySelectorAll('img.motion'))img.onload=()=>freeze(img);
if(matchMedia('(prefers-reduced-motion: reduce)').matches)$('pause').click();

const reader=$('reader'),listing=$('listing');
function showSource(file=''){
 const [path,part='']=file.split('#'),range=part.match(/L(\d+)(?:-L(\d+))?/);
 $('filename').textContent=path||'Wallpaper source · Blood Lightning';
 listing.replaceChildren();
 if(!path){
  for(const [key,body] of Object.entries(sources)){
   const b=el('button','',key);b.append(el('small','muted',body.split('\n').length-1+' lines'));b.onclick=()=>showSource(key);listing.append(b);
  }
 }else{
  const content=el('pre');
  sources[path].split('\n').forEach((text,i)=>{
   const line=el('span',range&&i+1>=+range[1]&&i+1<=+(range[2]||range[1])?'marked':'');
   line.append(el('em','',i+1),text);content.append(line);
  });
  listing.append(content);
 }
 if(!reader.open)reader.showModal();
 listing.scrollTop=Math.max(0,(listing.querySelector('.marked')?.offsetTop||0)-130);listing.scrollLeft=0;
}
$('files').onclick=()=>showSource();$('close').onclick=()=>reader.close();
reader.onclick=e=>{if(e.target===reader)reader.close()};
for(const a of document.querySelectorAll('a[data-src],.reading a')){
 const path=a.dataset.src||a.getAttribute('href');
 if(!Object.hasOwn(sources,path.split('#')[0]))continue;
 a.href='#source-'+path.replace('#','-');a.onclick=e=>{e.preventDefault();showSource(path)};
}
const screenCanvas=el('canvas');screenCanvas.width=2560;screenCanvas.height=1664;
const ctx=screenCanvas.getContext('2d',{willReadFrequently:true});
// A browser may downsample a GPU canvas by reading only one sample per
// displayed pixel. At ~512 px that can repeatedly hit the same glyph column.
// Keep exports native and filter the on-screen copy at display resolution.
const displays=new Map();
function fit(src){
 const out=displays.get(src);
 if(!out)return;
 const w=Math.max(1,Math.round(out.getBoundingClientRect().width*devicePixelRatio));
 if(w<2)return;
 copy(src,out,Math.min(w,src.width));
}
for(const id of ['sky','stack']){
 const native=$(id),out=el('canvas');out.id=id+'Screen';native.hidden=true;native.after(out);
 out.setAttribute('aria-label',native.getAttribute('aria-label')||'Sky generated from the current launch seed');
 out.style.aspectRatio='2560/1664';out.onclick=()=>native.click();
 displays.set(native,out);
 let oldWidth=0;
 const observer=new ResizeObserver(()=>{
  const width=Math.round(out.getBoundingClientRect().width*devicePixelRatio);
  if(width!==oldWidth){oldWidth=width;fit(native)}
 });
 observer.observe(out);
}
function paint(f,dest,w=706){
 ctx.putImageData(new ImageData(f.pixels,2560,1664),0,0);
 copy(screenCanvas,dest,w);fit(dest);
}
function copy(src,dest,w){
 dest.width=w||src.width;dest.height=Math.round(dest.width*src.height/src.width);
 const context=dest.getContext('2d',{willReadFrequently:true});context.imageSmoothingQuality='high';context.drawImage(src,0,0,dest.width,dest.height);
}
function figure(parent,name,sub='',img=el('canvas')){
 const fig=el('figure'),cap=el('figcaption','',name);cap.append(el('span','',sub));fig.append(img,cap);$(parent).append(fig);return img;
}
function gray(out,buf,width=512,stride=512,offset=0){
 out.width=width;out.height=238;const brush=out.getContext('2d'),pixels=brush.createImageData(width,238);
 let lo=255,hi=0;
 for(let y=0;y<238;y++)for(let x=0;x<width;x++){const v=buf[y*stride+offset+x];lo=Math.min(lo,v);hi=Math.max(hi,v)}
 for(let y=0,k=0;y<238;y++)for(let x=0;x<width;x++){
  const v=255*(buf[y*stride+offset+x]-lo)/(hi-lo||1);
  pixels.data[k++]=v;pixels.data[k++]=v;pixels.data[k++]=v;pixels.data[k++]=255;
 }
 brush.putImageData(pixels,0,0);
}
function savePNG(c,name){
 c.toBlob(blob=>{
  const link=el('a');link.download=name;link.href=URL.createObjectURL(blob);link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
 });
}
const reference005=["AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAgICAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQECAgMDAwICAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAQEBAQECAwcGBAQDAgIBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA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AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAQEBAQEBAQEBAQEBAQICAgICAgICAgMDAwMDAwMDAwQEBAQEBAQDAwMDBAQGBwgJHDQrEgkHBQMCAgICAgIBAQEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQECAgICAgICAgICAwMDAwMDAwMDAwMDAwMDAwMFBwkLEEl3d1YLCAUDAgICAgICAQEBAQEBAQEBAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAgICAgICAgICAgIDAwMDAwMDAwMDAwMDBgkVM1WEk5N3FQgFAwICAgICAQEBAQEBAQEBAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAQEBAQEBAQEBAQEBAQEBAQECAgICAgICAgICAgICAgICAgIDAwYNP4CQkY2ESQ8JBQMCAgICAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAQEBAQEBAQECAgICAgICAgICAgICAgMFDDhoaEwqGw8JBwQCAgICAQEBAQEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQECAgICBAUKDg0JCAgHBgUDAgICAQEBAQEBAQEBAQEBAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAQEBAQEBAQEBAQEBAQEBAQEBAQIDAwQEBAQDAwMCAgIBAQEBAQEBAQEBAQEBAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAQEBAQEBAQEBAQEBAQEBAgICAgICAgICAQEBAQEBAQEBAQEBAQEBAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAgICAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQEBAQEBAQEBAQEBAQEBAQEBAQAAAAAAAAAAAAAA", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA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AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABwgMI1hoPREKAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABwgLEj1/g1gXCwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABwgNHVCMloY6DwoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgNKG6UknZCFQsHAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAJEk1zaTYWDgsIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABwwVIRIMCgcAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"];
const mainFrame=(age,mask=63)=>draw(340,age,mask,703,false,279);
let eng,draw=(...args)=>eng(...args);
function pictures(){
 const imgs=[...document.querySelectorAll('#triptych img')];
 imgs.forEach(im=>im.dataset.lit=im.src);
 function switchPics(which){
  imgs.forEach(im=>{im.src=im.dataset[which];im.parentElement.href=im.src});
  for(const id of ['lit','dark'])$(id).setAttribute('aria-pressed',id===which);
 }
 for(const id of ['lit','dark'])$(id).onclick=()=>switchPics(id);
}
function showTrace(){
 const [raw,redraw]=reference005.map(s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)));
 const canvas=id=>{const c=$(id);c.width=1000;c.height=600;return c.getContext('2d')};
 function plot(c,d){
  c.fillStyle='#080d14';c.fillRect(0,0,1000,600);
  for(let i=0;i<d.length;i++){
   if(!d[i])continue;
   c.fillStyle='rgba(232,220,255,'+Math.min(1,d[i]/165)+')';
   c.fillRect(i%100*10,Math.floor(i/100)*10,10,10);
  }
 }
 plot(canvas('raw'),raw);plot(canvas('aligned'),redraw);
 const ctx=canvas('points');ctx.fillStyle='#080d14';ctx.fillRect(0,0,1000,600);
 ctx.strokeStyle='#182333';ctx.lineWidth=1;
 for(let i=0;i<=1000;i+=50){ctx.beginPath();ctx.moveTo(i,0);ctx.lineTo(i,600);ctx.moveTo(0,i);ctx.lineTo(1000,i);ctx.stroke()}
 const coords=(x,y)=>[(x/32-99)*10+5,(y/32-60)*10+5];
 paths005.forEach((path,n)=>{
  ctx.beginPath();ctx.lineWidth=4;ctx.strokeStyle=ctx.fillStyle=['#8acaFF','#ffc17a','#65ddc3'][n];
  for(const [x,y] of path)ctx.lineTo(...coords(x,y));
  ctx.stroke();
  for(const [x,y] of path){ctx.beginPath();ctx.arc(...coords(x,y),8,0,2*Math.PI);ctx.fill()}
 });
 const g=canvas('overlap'),modes=['both','onlyOrig','onlyDraw'];
 function overlay(which){
  for(const id of modes)$(id).setAttribute('aria-pressed',which===id);
  g.fillStyle='#080d14';g.fillRect(0,0,1000,600);
  for(let i=0;i<6000;i++){
   const a=raw[i]>90&&which!=='onlyDraw',b=redraw[i]>90&&which!=='onlyOrig';
   if(!a&&!b)continue;
   g.fillStyle=a&&b?'#f0f6fc':a?'#ffbd72':'#64bfff';
   g.fillRect(i%100*10,Math.floor(i/100)*10,9.5,9.5);
  }
 }
 modes.forEach(id=>$(id).onclick=()=>overlay(id));overlay('both');
}
const widths=[673,594,774],offs=[0,673,1267];
const strips=['Broad cloud banks','Backlit clouds','Near cloud edges'].map((n,i)=>figure('clouds',n,'← '+['15.0','17.0','13.1'][i]+' s per letter'));
let currentSeed=340,litSky=false;
function sky(seed,refresh=true){
 currentSeed=seed;
 const seconds=+$('drift').value;
 const f=draw(seed,seconds*60,39,629,true);
 if(refresh)strips.forEach((c,i)=>gray(c,f.clouds,widths[i],2048,offs[i]));
 const [start,len,profile,rise]=f.schedule;
 $('driftControls').hidden=litSky;$('firstDetail').hidden=!litSky;
 $('quietView').setAttribute('aria-pressed',!litSky);$('litView').setAttribute('aria-pressed',litSky);
 $('firstDetail').textContent=(profile>=486?'Visible bolt':'Cloud flash')+' at '+(start/60).toFixed(2)+' seconds. The flash lasts '+ms(len)+'.';
 paint(litSky?draw(seed,rise,63,profile):f,$('sky'),2560);
 $('seedLabel').textContent='Seed '+seed;
 $('driftTime').textContent=Math.floor(seconds/60)+' min '+String(seconds%60).padStart(2,'0')+' s';
}
function cloudControls(){
 $('quietView').onclick=()=>{litSky=false;sky(currentSeed,false)};
 $('litView').onclick=()=>{litSky=true;sky(currentSeed,false)};
 $('seedForm').onsubmit=e=>{e.preventDefault();sky(+$('seed').value)};
 $('random').onclick=()=>{const s=crypto.getRandomValues(new Uint32Array(1))[0];$('seed').value=s;sky(s)};
 $('reset').onclick=()=>{litSky=false;$('seed').value=340;$('drift').value=0;sky(340)};
 let scheduled;
 $('drift').oninput=()=>{cancelAnimationFrame(scheduled);scheduled=requestAnimationFrame(()=>sky(currentSeed,false))};
 $('exportFirst').onclick=()=>savePNG($('sky'),'sky-'+currentSeed+'-'+(litSky?'first':$('drift').value+'s')+'.png');
}

const trig=[0,15,18,29];
const layerSample=17;
function layers(inputs,duration){
 const bits=[],labels=['Broad clouds','Backlit clouds','Near clouds','Cloud glow','Sharp bolt','Paint all cells as ASCII'];
 const play=$('playFlash'),slider=$('flashAge');
 slider.max=duration;
 let mask=63,frame=null,started,finished=false;
 function setTime(t){
  slider.value=t;
  $('flashTime').textContent=ms(t);
  slider.setAttribute('aria-valuetext',ms(t));
 }
 function show(t){
  finished=false;
  setTime(t);
  paint(mainFrame(t,mask),$('stack'),2560);
 }
 function stop(){
  cancelAnimationFrame(frame);frame=null;
  play.textContent='Play flash';
 }
 function advance(now){
  // Follow the renderer's 60 Hz clock even when the display skips a frame.
  const t=Math.min(duration,Math.floor((now-started)*60/1000));
  if(t>+slider.value)show(t);
  if(t===duration){stop();finished=true}
  else frame=requestAnimationFrame(advance);
 }
 play.onclick=()=>{
  if(frame!==null){stop();return}
  show(0);
  started=performance.now();
  play.textContent='Stop';
  frame=requestAnimationFrame(advance);
 };
 slider.oninput=()=>{stop();show(+slider.value)};
 $('pause').addEventListener('click',stop);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
 function compose(){
  mask=bits.reduce((m,b,i)=>m+(b.checked?1<<i:0),0);
  // After the flash fades, show the lit sample so changes are visible again.
  show(finished?layerSample:+slider.value);
  $('result').textContent=mask===63?'Finished frame · 2560 × 1664':mask&32?'ASCII · '+bits.slice(0,5).filter(b=>b.checked).length+' of 5 inputs':'Cell colors · no strokes';
 }
 const thumbs=[...inputs,$('maps').children[0].firstChild,$('maps').children[1].firstChild];
 labels.forEach((name,i)=>{
  if(i===0||i===3||i===5)$('switches').append(el('div','group',i===0?'1 · Cloud layers':i===3?'2 · Add light':'3 · Final pass'));
  const label=el('label','switch'),c=el('canvas'),inp=el('input');
  if(i<5)copy(thumbs[i],c,140);
  else{c.width=95;c.height=56;c.getContext('2d').drawImage($('stack'),1020,400,95,56,0,0,95,56)}
  inp.type='checkbox';inp.checked=true;inp.onchange=compose;bits.push(inp);
  label.append(c,el('span','',name),inp);$('switches').append(label);
 });
 $('all').onclick=()=>{stop();bits.forEach(b=>b.checked=true);slider.value=layerSample;compose()};
 setTime(layerSample);
 $('result').textContent='Finished frame · 2560 × 1664';
 play.disabled=slider.disabled=false;
 $('save').onclick=()=>savePNG($('stack'),'blood-lightning-hook.png');
 $('stack').onclick=()=>$('stack').toBlob(blob=>{
  const url=URL.createObjectURL(blob);window.open(url,'_blank','noopener');setTimeout(()=>URL.revokeObjectURL(url),120000);
 });
}
function glyph(ctx,mask,n){
 ctx.fillStyle='#0a0614';ctx.fillRect(0,0,5,7);ctx.fillStyle='#d6b5f1';
 for(let i=0;i<35;i++)if(mask[n*35+i])ctx.fillRect(i%5,Math.floor(i/5),1,1);
}
function letters(f,rising,peak){
 const ids=f.letters.slice(),masks=f.masks.slice(),counts=f.counts.slice(),channel=f.bolt.slice();
 const pick=$('pick'),g=pick.getContext('2d'),views=[figure('zoom',''),figure('zoom','')];
 const hex=(src,x,y)=>'#'+[0,1,2].map(k=>src[4*(y*2560+x)+k].toString(16).padStart(2,'0')).join('').toUpperCase();
 const base=el('canvas');copy($('stack'),base,1024);
 pick.width=1024;pick.height=base.height;
 let x=405,y=81;
 function select(X,Y){
  x=clamp(X,511);y=clamp(Y,237);
  const n=ids[y*512+x],char=String.fromCharCode(n+33);
  const ox=clamp(x-10,491),oy=clamp(y-4,229),py=Math.max(0,oy*7-2);
  g.drawImage(base,0,0);g.lineWidth=5;g.strokeStyle='#050413';g.strokeRect(ox*2,py*.4,42,25.2);
  g.lineWidth=3;g.strokeStyle='#f5fffa';g.strokeRect(ox*2,py*.4,42,25.2);
  glyph($('glyph').getContext('2d'),masks,n);
  $('glyphTitle').textContent='“'+char+'” · 5 × 7';
  $('cell').textContent='21 × 9 cells · column '+(x+1)+' · row '+(y+1);
  $('pixels').textContent='“'+char+'” uses '+counts[n]+' stroke pixels and '+(35-counts[n])+' background pixels.';
  for(let i=0;i<94;i++)$('alphabet').children[i].setAttribute('aria-pressed',i===n);
  views.forEach((c,i)=>{
   const src=i?peak:rising;
   c.width=525;c.height=315;const d=c.getContext('2d');d.imageSmoothingEnabled=false;
   const small=el('canvas');small.width=105;small.height=63;
   small.getContext('2d').putImageData(new ImageData(src,2560,1664),-ox*5,-py);
   d.drawImage(small,0,0,525,315);
   const top=Math.max(0,y*7-2),h=y===0?25:35;
   d.lineWidth=2;d.strokeStyle='#51ddcf';d.strokeRect((x-ox)*25+1,(top-py)*5+1,23,h-2);
   const colors=['—','—'];
   for(let j=y===0?10:0;j<35;j++)colors[masks[n*35+j]]=hex(src,x*5+j%5,y*7-2+Math.floor(j/5));
   c.nextSibling.replaceChildren(el('strong','',i?'During · 283 ms':'Rising · 167 ms'),el('span','',colors.reverse().join(' / ')));
  });
 }
 for(let n=0;n<94;n++){
  const b=el('button'),c=el('canvas');
  c.width=5;c.height=7;glyph(c.getContext('2d'),masks,n);
  b.title=String.fromCharCode(33+n);b.setAttribute('aria-label','Find glyph '+b.title);
  b.append(c);b.onclick=()=>{
   let k=-1;for(let j=512;j<ids.length;j++)if(ids[j]===n&&(k<0||channel[j]>channel[k]))k=j;
   select(k%512,k>>9);
  };$('alphabet').append(b);
 }
 pick.onclick=e=>select(Math.floor(e.offsetX/pick.clientWidth*512),Math.floor((e.offsetY/pick.clientHeight*1664+2)/7));
 pick.onkeydown=e=>{const delta={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(delta){e.preventDefault();select(x+delta[0],y+delta[1])}};
 $('findB').onclick=()=>select(405,81);select(x,y);
}
function pulse(f){
 const trace=f.trace.slice(),svg=$('chart'),colors=['#88caff','#ffbc77','#67ddc2'],names=['Glow','Bolt','Keys'];
 const val=(i,j)=>trace[i*4+j]||0;
 const lines=colors.map((c,i)=>'<polyline fill="none" stroke="'+c+'" stroke-width="2.6" points="'+Array.from({length:54},(_,k)=>(900*k/53)+','+(147-140*val(k,i)/255)).join(' ')+'"/>');
 svg.innerHTML=[7,42,77,112,147].map(y=>'<path stroke="#283745" d="M0 '+y+'H900"/>').join('')+lines.join('')+'<path id="cursor" stroke="white" stroke-dasharray="4 4" d="M0 0V155"/>';
 for(const key of '1234567890−QWERTYUIOP[ASDFGHJKL;↵⇧ZXCVBNM,./ '){$('led').append(el('span','',key))}
 const slider=$('age');
 function update(){
  const t=+slider.value;
  $('tick').textContent='Tick '+t+' · '+ms(t);$('cursor').setAttribute('transform','translate('+(900*t/53)+',0)');
  $('levels').replaceChildren();
  names.forEach((name,i)=>{const b=el('span','',name+' '+val(t,i));b.style.color=colors[i];$('levels').append(b)});
  $('led').style.setProperty('--power',val(t,2)/255);
  $('ledValue').textContent=val(t,2)+' / 255';
  Array.from($('phases').children).forEach((btn,i)=>btn.setAttribute('aria-pressed',trig[i]===t));
  paint(mainFrame(t),$('pulse'),960);
 }
 let raf;slider.oninput=()=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(update)};
 svg.onclick=e=>{slider.value=Math.round(53*e.offsetX/svg.getBoundingClientRect().width);update()};
 trig.forEach((t,i)=>{
  const b=el('button'),cap=el('span','',['Start','Keys peak','Bolt peaks','Fading'][i]),c=el('canvas');
  cap.append(el('small','',ms(t)));paint(mainFrame(t),c,460);
  b.append(c,cap);b.onclick=()=>{slider.value=t;update()};$('phases').append(b);
 });
 update();
}
async function start(){
 pictures();showTrace();eng=makeEngine();
 sky(340);cloudControls();
 const f=mainFrame(layerSample);
 const peak=f.pixels.slice();
 const globe=figure('maps','Glow in the clouds'),bolt=figure('maps','Bright path'),composite=figure('maps','Finished sky');
 gray(globe,f.glow);gray(bolt,f.bolt);paint(f,$('stack'),2560);copy($('stack'),composite,706);
 // Show the actual cloud windows used in the example, independent of the seed controls.
 const inputs=widths.map((w,i)=>{
  const c=el('canvas'),samples=new Uint8Array(512*238);
  const start=(f.start+layerSample)*w/324000;
  const col=n=>Math.floor(n/w)*487424+offs[i]+n%w;
  for(let x=0;x<512;x++){
   const p=start+(x+.5)*1.875-.5,j=Math.floor(p),l=col(j),r=col(j+1);
   for(let y=0;y<238;y++){
    const a=f.clouds[2048*y+l],b=f.clouds[2048*y+r];
    samples[512*y+x]=Math.round(a+(b-a)*(p-j));
   }
  }
  gray(c,samples);return c;
 });
 layers(inputs,f.duration);
 const rising=mainFrame(10).pixels.slice();letters(f,rising,peak);pulse(f);
 const wait=()=>new Promise(resolve=>setTimeout(resolve,10));await wait();
 for(let j=0;j<3;j++){
  const [start,len,profile,rise]=f.schedule.slice(j*5,j*5+4);
  paint(draw(340,rise,63,profile,false,j),figure('kindsView',profile>=486?'Visible bolt':'Cloud flash','Flash 0'+(j+1)));
 }
 for(const [i,t] of [19,22,24,27,30,34].entries()){
  const start=[0,20,23,25,28,34][i];
  paint(draw(6603,t,63,779),figure('six','Stage '+(i+1),'Begins at '+ms(start)));
  await wait();
 }
 mainFrame(layerSample);$('status').hidden=true;document.documentElement.dataset.ready='yes';
}
start().catch(err=>{$('status').textContent='The interactive renderer could not start. Open README.md for the illustrated version.';throw err});
