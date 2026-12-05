(() => {
  const pf=id=>document.getElementById('pf-'+id);let scene,project,assets={
  },playing=false,last=0,requestVersion=0;
  let draftKey='', draftRevision='', dirty=false, original=null, undoStack=[], currentSkill='', readSequence=0, editVersion=0, committedForm='';
  const copy=value=>JSON.parse(JSON.stringify(value));
  function sameSource(a, b) {
    if (a === b) return true;
    if (!a || !b || typeof a !== 'object' || typeof b !== 'object') return false;
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length &&
      keys.every(key => Object.prototype.hasOwnProperty.call(b, key) && sameSource(a[key], b[key]));
  }
  function markChange(){if(!project)return;++editVersion;window.performanceUnity?.invalidate();undoStack.push({project:copy(project),assets:copy(assets)});if(undoStack.length>30)undoStack.shift();dirty=true;pf('draft-status').textContent='有未保存修改';}
  function discardOkay(){return !dirty || confirm('有未保存的修改，仍要切换吗？');}

  function timing() { return project?.edits?.findLast(x=>x.kind==='segment' && String(x.skill)===String(skill()?.id)); }
  function rehearsalClock() { return timing() ? null : skill()?.presentationClock; }
  function previewDuration() { const s=skill(), e=timing(); return (rehearsalClock()?.duration??s?.duration??0)+(e?e.hold+(e.end-e.start)/e.speed-(e.end-e.start):0); }
  function sourceTime(t) {
    const clock=rehearsalClock();
    if(clock){
      const part=clock.sections.find(p=>t<p.end);
      return part ? Math.min(part.freezeAt??part.sourceStop,part.sourceStart+t-part.start) : clock.sourceEnd;
    }
    const e=timing(); if(!e||t<e.start)return t; const end=e.start+e.hold+(e.end-e.start)/e.speed; if(t<e.start+e.hold)return e.start; if(t<end)return e.start+(t-e.start-e.hold)*e.speed; return t-(end-e.end);
  }
  function previewTime(t) {
    const clock=rehearsalClock();
    if(clock){
      const part=clock.sections.find((p,i,a)=>i===a.length-1 || t<a[i+1].sourceStart);
      return part ? Math.min(part.end,part.start+t-part.sourceStart) : t;
    }
    const e=timing(); if(!e||t<e.start)return t; if(t<e.end)return e.start+e.hold+(t-e.start)/e.speed; return t+e.hold+(e.end-e.start)/e.speed-(e.end-e.start);
  }
  let previewPending = false;
  const skill=()=>!previewPending && scene?.skills?.find(s=>String(s.id)===pf('skill').value);
  let targetFrame=null, targetGeneration=0;
  // Fixed orthographic stage. Sprite size and pivot are expressed in game units.
  const framing = {height:12, ground:.5+1/12, actor:.34, target:.685, background:'#18181c'};
  function actorAnchor(target) { return target === 'none' ? .5 : framing.actor; }
  let previewEvents = [], stageEvents = [];
  function eventEdit(s, event, index) {
    return project?.edits?.findLast(edit => edit.kind === 'event' &&
      (edit.scope === 'appearance' || String(edit.skill) === String(s.id)) &&
      (edit.source ? sameSource(edit.source, event?.source) : edit.index === index));
  }
  let compiledEvents, compiledTarget, sampleStage;
  function effectsAt(time) {
    const target = pf('target').value;
    if (compiledEvents !== stageEvents || compiledTarget !== target) {
      compiledEvents = stageEvents;
      compiledTarget = target;
      sampleStage = window.compileSkillStage(stageEvents, framing.height, actorAnchor(target), framing.target);
    }
    return sampleStage(time, pf('camera').value === 'performance');
  }
  let particleTextures = new Map(), overlay = null, activeParticles = [], cameraView;
  function textureEntry(key) {
    if (particleTextures.has(key)) return particleTextures.get(key);
    const image = new Image(), cache = particleTextures;
    image.src = 'api/performance/sprite/' + encodeURIComponent(key);
    const entry = {image, ready:image.decode().then(() => {
      if (particleTextures === cache && !playing) requestAnimationFrame(show);
      return true;
    }, () => false)};
    cache.set(key, entry);
    return entry;
  }
  function stageImages() {
    return [...pf('images').querySelectorAll('img')]
      .sort((a,b) => Number(a.style.zIndex) - Number(b.style.zIndex))
      .map(img => ({img, x:Number(img.dataset.x), y:Number(img.dataset.y),
                    w:Number(img.dataset.w), h:Number(img.dataset.h), flipX:img.dataset.flipX==='true',flipY:img.dataset.flipY==='true'}));
  }
  function drawScene(ctx, images, transparent, particles, view, imageFor) {
    const {width,height} = ctx.canvas;
    if (!transparent) { ctx.fillStyle=framing.background; ctx.fillRect(0,0,width,height); }
    const options=view && {originX:view.x*width,originY:view.y*height,pixelsPerUnit:view.units*height,facing:view.facing,imageFor};
    const behind=particles.filter(p=>p.behindActor), front=particles.filter(p=>!p.behindActor);
    if (behind.length) window.performanceParticles.draw(ctx,behind,options);
    for (const {img,x,y,w,h,flipX,flipY} of images) {
      if (!img.complete || !img.naturalWidth) continue;
      if(flipX || flipY){
        ctx.save();ctx.translate((x+(flipX?w:0))*width,(y+(flipY?h:0))*height);
        ctx.scale(flipX?-1:1,flipY?-1:1);ctx.drawImage(img,0,0,w*width,h*height);ctx.restore();
      }else ctx.drawImage(img,x*width,y*height,w*width,h*height);
    }
    if (front.length) window.performanceParticles.draw(ctx,front,options);
  }
  function updateParticles(container, s, time, transform) {
    const height=framing.height, offsets=new Map();
    function trailOffset(birth) {
      if (!offsets.has(birth)) {
        const pose=effectsAt(birth);
        offsets.set(birth,{x:(pose.x-transform.x)*height*16/9,y:(transform.y-pose.y)*height,facing:pose.facing});
      }
      return offsets.get(birth);
    }
    activeParticles = pf('particles').checked ? (window.performanceParticles?.sample(previewEvents, time, trailOffset) || []) : [];
    const actorX = actorAnchor(pf('target').value);
    cameraView = {
      x:.5 + (actorX + transform.x - .5) * transform.zoom + transform.shakeX,
      y:.5 + (framing.ground - .5 + transform.y) * transform.zoom + transform.shakeY,
      units:transform.zoom / framing.height,facing:transform.facing
    };
    // Additive lights must blend with the actual actor and background pixels.
    // Compositing their transparent canvas over a DOM sprite paints black texels over it.
    const hasAdditive = activeParticles.some(particle => particle.blend === 'add');
    const compositeScene = activeParticles.some(particle => particle.behindActor) ||
      (hasAdditive && activeParticles.some(particle => particle.blend !== 'add'));
    container.dataset.compositeScene = compositeScene ? 'true' : '';
    if (!activeParticles.length) { if (overlay?.isConnected) overlay.remove(); return; }
    if (!overlay) {
      overlay = document.createElement('canvas');
      overlay.width = 960; overlay.height = 540;
      overlay.setAttribute('aria-hidden','true');
      Object.assign(overlay.style,{position:'absolute',inset:'0',width:'100%',height:'100%',pointerEvents:'none',zIndex:'1'});
    }
    if (overlay.parentNode !== container) container.append(overlay);
    overlay.style.mixBlendMode = hasAdditive && !compositeScene ? 'plus-lighter' : 'normal';
    overlay.style.zIndex = String(container.children.length + 1);
    const ctx = overlay.getContext('2d');
    ctx.clearRect(0,0,overlay.width,overlay.height);
    drawScene(ctx, compositeScene ? stageImages() : [], !compositeScene || pf('transparent').checked,
      activeParticles, cameraView, key => {
        const image=textureEntry(key).image;
        return image.complete && image.naturalWidth ? image : null;
      });
  }
  async function captureFrame() {
    const version = requestVersion, selected = skill();
    if (!selected) throw Error('请先读取技能');
    if (window.performanceAtlas) {
      await window.performanceAtlas.ready();
      if (version !== requestVersion) throw Error('技能已切换，导出已取消');
      show();
    }
    const images = stageImages();
    const particles = activeParticles, view = cameraView, transparent = pf('transparent').checked;
    const textures = new Map(particles.map(p => [p.texture, textureEntry(p.texture)]));
    await Promise.all(images.map(item => item.img.decode()));
    if ((await Promise.all([...textures.values()].map(entry => entry.ready))).includes(false))
      throw Error('特效纹理未能读取，请重新读取技能再导出');
    if (version !== requestVersion) throw Error('技能已切换，导出已取消');
    const canvas = document.createElement('canvas'); canvas.width = 512; canvas.height = 288;
    const ctx = canvas.getContext('2d');
    drawScene(ctx,images,transparent,particles,view,key=>textures.get(key)?.image);
    return canvas;
  }
  const frameOrder = new WeakMap();
  function frameCursor(s,t) {
    if (!s) return null;
    let cursor=frameOrder.get(s);
    if(!cursor){
      const ordered=(s.frames||[]).map((frame,index)=>({frame,index,start:Number(frame.time),
        end:frame.duration==null?Infinity:Number(frame.time)+Number(frame.duration)}))
        .filter(item=>Number.isFinite(item.start)).sort((a,b)=>a.start-b.start);
      cursor={ordered,active:[],next:0,time:-Infinity};
      frameOrder.set(s,cursor);
    }
    if(t<cursor.time){cursor.active=[];cursor.next=0;}
    cursor.time=t;
    cursor.active=cursor.active.filter(item=>t<item.end);
    let added=false;
    while(cursor.next<cursor.ordered.length&&cursor.ordered[cursor.next].start<=t){
      const item=cursor.ordered[cursor.next++];
      if(t<item.end){cursor.active.push(item);added=true;}
    }
    // Preserve authored ordering when coincident tracks share a z-order.
    if(added)cursor.active.sort((a,b)=>a.index-b.index);
    return cursor;
  }
  const canDecode = typeof document.createElement('img').decode === 'function';
  let warmFrames = new Map(), upcoming = [], decoding = 0;
  let pinnedBody = new Set(), pendingBody = null;
  function finishBody() {
    if (!pendingBody) return;
    const {resolve,timer}=pendingBody;
    pendingBody=null;
    clearTimeout(timer);
    resolve([...pinnedBody].filter(key=>!warmFrames.get(key)?.ready).length);
  }
  function resetWarmFrames() {
    finishBody();
    const old=warmFrames;
    warmFrames=new Map(); pinnedBody=new Set(); upcoming=[]; decoding=0;
    for (const entry of old.values()) {
      if (!entry.ready && !entry.failed) entry.img.removeAttribute('src');
    }
  }
  function prepareBody(selected) {
    if (!canDecode) return Promise.resolve(0);
    const urls=new Map(); let bytes=0;
    for (const frame of selected.frames||[]) {
      if (!(frame.actor || frame.appearanceLayer?.role==='part')) continue;
      const src=frameUrl(frame,selected);
      if (!src) continue;
      const key=layerKey(frame)+'\n'+src;
      if (urls.has(key)) continue;
      let [w,h]=frame.size||[];
      if(src.startsWith('data:image/png;base64,')) {
        try {
          const head=Uint8Array.from(atob(src.slice(22,54)),c=>c.charCodeAt(0));
          const view=new DataView(head.buffer);w=view.getUint32(16);h=view.getUint32(20);
        } catch (_) { return Promise.resolve(0); }
      }
      if (!Number.isFinite(w*h) || w<=0 || h<=0) return Promise.resolve(0);
      bytes+=Math.ceil(w)*Math.ceil(h)*4;
      if(bytes>64*1024*1024 || urls.size>=48) return Promise.resolve(0);
      urls.set(key,src);
    }
    if (!urls.size) return Promise.resolve(0);
    pinnedBody=new Set(urls.keys()); upcoming=[...urls];
    return new Promise(resolve=>{
      pendingBody={resolve,timer:setTimeout(()=>{
        const completed=[...warmFrames].filter(([,entry])=>entry.ready);
        resetWarmFrames();
        warmFrames=new Map(completed);
      },8000)};
      pumpFrames();
    });
  }
  const layerKey=f=>String(f.event??'')+':'+String(f.layerPath??f.layer??'0');
  function frameUrl(f,s) {
    const edit=project?.edits?.findLast(x=>x.kind==='frame'&&x.source===f.key&&(x.scope==='appearance'||String(x.skill)===String(s.id)));
    return edit&&assets[edit.asset]?'data:image/png;base64,'+assets[edit.asset]:(window.performanceAtlas?.frame(f.key) || (f.thumb?'api/performance/sprite/'+encodeURIComponent(f.thumb):''));
  }
  function pumpFrames() {
    while (decoding < 4 && upcoming.length) {
      const [key,src] = upcoming.shift();
      if (warmFrames.has(key)) continue;
      const cache=warmFrames, img = document.createElement('img'), entry = {img,ready:false};
      warmFrames.set(key,entry);
      decoding++;
      img.src = src;
      img.decode().then(() => { entry.ready = true; }, () => { entry.failed = true; }).finally(() => {
        if(warmFrames!==cache)return;
        decoding--;
        pumpFrames();
      });
    }
    if (!upcoming.length && !decoding) finishBody();
  }
  function prepareFrames(s,cursor,end,visible,layers) {
    if (!canDecode || !cursor) return;
    const {ordered,next}=cursor;
    const urls=new Map();
    const add=(key,f)=>{const src=frameUrl(f,s);if(src)urls.set(key+'\n'+src,src);};
    for (const [key,f] of layers) add(key,f);
    const windowLimit=Math.min(32,64-pinnedBody.size);
    for(let i=next;i<ordered.length&&ordered[i].start<=end&&urls.size<windowLimit;i++) {
      const f=ordered[i].frame;if(visible(f))add(layerKey(f),f);
    }
    // Retain recently decoded images for scrubbing and loops, within a fixed budget.
    for(const src of warmFrames.keys()){
      if(warmFrames.size+urls.size<=64)break;
      if(!urls.has(src) && !pinnedBody.has(src))warmFrames.delete(src);
    }
    upcoming=[...urls].filter(([key])=>!warmFrames.has(key));
    pumpFrames();
  }
  function show(){ showAt(+pf('time').value); }
  function showAt(preview){
    if (previewPending) return;
    window.performanceUnity?.seek(sourceTime(preview));
    const edit=timing(), held=!!edit && preview>=edit.start && preview<edit.start+edit.hold;
    const localSpeed=edit && preview>=edit.start+edit.hold && preview<edit.start+edit.hold+(edit.end-edit.start)/edit.speed ? edit.speed : 1;
    window.performanceAudio?.sync(sourceTime(preview), playing && !held, (Number(pf('speed').value)||1)*localSpeed);
    const s=skill(), source=sourceTime(preview), layers=new Map();
    // The last displayed sample belongs inside the final half-open frame interval.
    const sourceEnd=rehearsalClock()?.sourceEnd??s?.duration;
    const t=sourceEnd>0 && source>=sourceEnd
      ? Math.max(0,sourceEnd-Number.EPSILON*Math.max(1,sourceEnd)) : source;
    window.performanceAtlas?.sync(project,assets,s,api,show);
    const visible = f => {
      const role=f.appearanceLayer?.role;
      return role==='effect' ? pf('particles').checked : role==='part' ? pf('aux').checked :
        f.actor ? pf('actor').checked : pf('aux').checked && (pf('target').value==='recorded' || pf('target').value==='practice' && !s.practiceTarget);
    };
    const cursor=frameCursor(s,t);
    for (const {frame:f} of cursor?.active||[]) {
      if (visible(f)) {
        const key=layerKey(f);
        if(!layers.has(key)||+layers.get(key).time<=+f.time) layers.set(key,f);
      }
    }
    if (pf('target').value === 'practice' && s.practiceTarget) {
      const hitPose = s.practiceReactions?.find(frame => frame.time <= t && t < frame.time + frame.duration);
      layers.set('practice-target', hitPose || s.practiceTarget);
    }
    if(targetFrame && pf('target').value!=='none' && pf('target').value!=='recorded') layers.set('static-target',{...targetFrame,actor:false,staticTarget:true});
    prepareFrames(s,cursor,sourceTime(preview+.8*(Number(pf('speed').value)||1)),visible,layers);
    const transform=effectsAt(t);
    const container=pf('images'), used=new Set();
    container.style.background=pf('transparent').checked?'transparent':framing.background;
    const layerRank=f=>f.appearanceLayer ? 2*(1+f.appearanceLayer.order) : f.actor ? 1 : 0;
    let z=0;
    for(const [key,f] of [...layers.entries()].sort((a,b)=>layerRank(a[1])-layerRank(b[1]))) {
      const src=frameUrl(f,s);
      if(!src)continue;
      used.add(key);
      let img=[...container.children].find(node=>node.dataset.layerKey===key);
      const warmed=warmFrames.get(key+'\n'+src);
      if(img && img.getAttribute('src')!==src){
        if(playing && img.complete && img.naturalWidth && warmed && !warmed.ready && !warmed.failed) continue;
        img.remove();img=null;
      }
      if(!img){
        img=warmed && !warmed.img.parentNode ? warmed.img : document.createElement('img');img.dataset.layerKey=key;img.style.position='absolute';
        img.onload=()=>{if(!playing && container.dataset.compositeScene==='true') requestAnimationFrame(show)};
        container.append(img)}
      if(img.getAttribute('src')!==src)img.src=src;
      const size=f.size||[100,100], pivot=f.pivot||[.5,.5], ppu=Number(f.pixelsPerUnit)||100;
      const stageHeight=framing.height;
      const followsActor=f.actor || !!f.appearanceLayer;
      const [scaleX,scaleY]=f.rendererScale || [1,1];
      const flipX=scaleX*(followsActor?transform.facing:1)<0, flipY=scaleY<0;
      const width=Number(size[0])*Math.abs(scaleX)/ppu/(stageHeight*16/9), height=Number(size[1])*Math.abs(scaleY)/ppu/stageHeight;
      const px=Number(pivot[0])>1?Number(pivot[0])/Number(size[0]):Number(pivot[0]);
      const py=Number(pivot[1])>1?Number(pivot[1])/Number(size[1]):Number(pivot[1]);
      const baseX=followsActor ? actorAnchor(pf('target').value) : framing.target, moveX=followsActor?transform.x:0, moveY=followsActor?transform.y:0;
      const x=.5+(baseX+moveX-width*(flipX?1-px:px)-.5)*transform.zoom+transform.shakeX, y=.5+(framing.ground+moveY-height*(flipY?py:1-py)-.5)*transform.zoom+transform.shakeY;
      const finalWidth=width*transform.zoom, finalHeight=height*transform.zoom;
      img.dataset.flipX=String(flipX);img.dataset.flipY=String(flipY);
      img.style.transform=flipX || flipY ? `scale(${flipX?-1:1},${flipY?-1:1})` : '';
      Object.assign(img.dataset,{x:String(x),y:String(y),w:String(finalWidth),h:String(finalHeight)});
      Object.assign(img.style,{left:(x*100)+'%',top:(y*100)+'%',width:(finalWidth*100)+'%',height:(finalHeight*100)+'%',zIndex:String(z++)});
    }
    for(const img of [...container.children])if(img !== overlay && !used.has(img.dataset.layerKey))img.remove();
    updateParticles(container,s,t,transform);
    pf('pos').textContent=`${Number(pf('time').value).toFixed(2)} / ${Number(previewDuration()).toFixed(2)} 秒`
  }
  const laneLabels = {action:'动作', effect:'特效', hit:'命中', voice:'语音', sound:'音效',
    camera:'镜头', movement:'位移', segment:'片段', other:'其他'};
  let appearanceLabels = new Map();
  function updateStageTitle(selected) {
    pf('stage-title').hidden = !selected;
    const appearanceName = appearanceLabels.get(draftKey) || draftKey;
    pf('stage-title').textContent = selected ? [appearanceName, selected.label].filter(Boolean).join(' · ') : '';
  }
  function render(){
    const selected = skill();
    pf('pos').title = rehearsalClock() ? '逐币播放时间，含接币定格与已确认的收尾特效。编辑时使用原始时间。' : '当前方案时间';
    pf('time').disabled = pf('play').disabled = !selected;
    updateStageTitle(selected);
    const parts = new Map((selected?.parts || []).map(part => [part.index, part]));
    previewEvents = (selected?.events || []).map((event, index) => {
      const edit = eventEdit(selected, event, index), part = parts.get(event.part);
      const section=rehearsalClock()?.sections.find(p=>p.part===event.part);
      return {...event, previewSkipped:!!section && (event.outsideSegment ||
        section.freezeAt!=null && event.time>=section.sourceStop), segmentStart:part?.time,
        segmentEnd:section?.sourceStop??(part && part.time + part.duration),
        ...(edit ? {time:edit.time ?? event.time, duration:edit.duration ?? event.duration, disabled:!!edit.disabled, color:edit.color} : {})};
    });
    stageEvents = previewEvents.filter(event => !event.previewSkipped && (event.track === 'camera' || event.track === 'movement') &&
        (event.segmentStart==null || event.time >= event.segmentStart && event.time <= event.segmentEnd))
      .sort((a,b) => a.time - b.time);
    window.performanceAudio?.setTimeline(previewEvents);
    const s = selected && {...selected, events:previewEvents};
    pf('time').max=previewDuration();pf('part').innerHTML=(s?.parts||[]).map((part,i)=>`<option value="${i}">片段 ${esc(part.index??i)} · ${esc(part.time)} 秒</option>`).join('');pf('time').value=0;pf('frame').innerHTML=(s?.frames||[]).map((f,i)=>`<option value="${i}">${esc(f.key)}</option>`).join('');pf('event').innerHTML=(s?.events||[]).map((e,i)=>`<option value="${i}">${esc(e.track)} · ${esc(e.label)} · ${esc(e.time)} 秒</option>`).join('');const groups={};
    (s?.events||[]).forEach((event,index)=>{(groups[event.track||'other']??=[]).push({event,index})});
    const duration=Math.max(previewDuration(),.001);
    const ruler=pf('ruler');
    ruler.hidden=!s?.events?.length;
    ruler.innerHTML=ruler.hidden?'':Array.from({length:5},(_,i)=>`<span>${(duration*i/4).toFixed(2)} 秒</span>`).join('');
    pf('tracks').innerHTML=Object.entries(groups).map(([name,items])=>{
      const clips=items.map(({event,index})=>{
        const start=previewTime(Number(event.time)||0),end=previewTime((Number(event.time)||0)+(Number(event.duration)||0));
        const left=Math.max(0,Math.min(100,start/duration*100));
        const width=Math.max(.5,Math.min(100-left,(end-start)/duration*100));
        const time=start.toFixed(2);
        return `<button type="button" class="pf-event" data-event="${index}" style="left:min(${left}%,calc(100% - 16px));width:${width}%" title="${esc(event.label)} · ${time} 秒">${esc(event.label)}</button>`;
      }).join('');
      return `<div class="pf-track" data-lane="${esc(name)}"><b>${esc(laneLabels[name] || name)}</b><div class="pf-lane">${clips}</div></div>`;
    }).join('');
    pf('tracks').querySelectorAll('[data-event]').forEach(button=>button.onclick=()=>{let index=Number(button.dataset.event),event=s.events[index];pf('event').value=String(index);eventSelect();pf('time').value=previewTime(Number(event.time)||0);show()});
    pf('missing').textContent='未解析：'+((s?.missing||[]).map(x=>typeof x==='string'?x:`${x.track} ${x.label||''} ${x.reason||''}`).join('；')||'未报告缺失；预览能力仍有限');show();eventSelect()
  }
  function scopeHint(event) {
    const count = event?.scopeBranchCount || 0;
    const note = pf('scope-hint');
    note.hidden = count < 2;
    note.textContent = count < 2 ? '' : pf('effect-scope').value === 'appearance'
      ? '这条轨道由 ' + count + ' 个技能或分支共用。修改会应用到这些分支。'
      : '这条轨道由 ' + count + ' 个技能或分支共用。要生成可佩戴外观，请选择「当前外观」；「当前技能」会保存为草稿。';
  }
  pf('effect-scope').onchange = () => scopeHint(skill()?.events?.[Number(pf('event').value)]);
  function eventSelect(){
    const selected = skill(), index = Number(pf('event').value), e = selected?.events?.[index];
    const edit = e && eventEdit(selected, e, index);
    pf('selection').hidden = !e;
    pf('selection-empty').hidden = !!e;
    const seconds = value => typeof value === 'number' && Number.isFinite(value) ? value.toFixed(3) + ' 秒' : '—';
    if (e) {
      pf('selection-event').textContent = e.label || '未命名';
      pf('selection-track').textContent = laneLabels[e.track] || e.track || '其他';
      pf('selection-time').textContent = seconds(edit?.time ?? e.time);
      pf('selection-duration').textContent = seconds(edit?.duration ?? e.duration);
    }
    pf('tracks').querySelectorAll('[data-event]').forEach(button =>
      button.setAttribute('aria-pressed', String(!!e && Number(button.dataset.event) === index)));
    pf('event-time').value = edit?.time ?? e?.time ?? '';
    pf('duration').value = edit?.duration ?? e?.duration ?? '';
    pf('disable-effect').checked = !!edit?.disabled;
    pf('use-color').checked = !!edit?.color;
    pf('color').value = edit?.color || '#ffffff';
    pf('effect-scope').value = edit?.scope || 'skill';
    pf('disable-effect').disabled = pf('use-color').disabled = pf('effect-scope').disabled = e?.track !== 'effect';
    scopeHint(e);
    const effect = e?.effect;
    const images = (effect?.nodes || []).flatMap(node => (node.components || []).flatMap(component => [
      component.sprite, ...(component.materialSlots || []).flatMap(material => material.textures || [])
    ]));
    const unique = [...new Map(images.filter(image => image?.thumb).map(image => [image.thumb,image])).values()];
    const notes = new Set((effect?.emitters || []).flatMap(emitter => emitter.limitations || []));
    for (const skipped of effect?.skippedEmitters || []) notes.add(skipped.name + ' · ' + skipped.reason);
    const limitations = notes.size ? '<details><summary>此特效的预览限制</summary><ul>' +
      [...notes].map(note => '<li>' + esc(note) + '</li>').join('') + '</ul></details>' : '';
    const thumbnails = unique.length ? '特效使用的纹理<div class="thumbs">' + unique.map(image =>
      '<div class="thumb"><img src="api/performance/sprite/' + encodeURIComponent(image.thumb) +
      '" alt=""><small>' + esc(image.name || '纹理') + '</small></div>').join('') + '</div>' : '';
    pf('effect-assets').innerHTML = limitations + thumbnails;
  }
  function beginPreviewRead() {
    window.performanceUnity?.invalidate();
    previewPending = true;
    ++playGeneration;
    playing = false;
    pf('time').disabled = pf('play').disabled = true;
    pf('play').textContent = '播放';
    pf('status').textContent = '正在读取技能…';
    window.performanceAudio?.clear();
    particleTextures = new Map();
    window.performanceAtlas?.sync(null,{},null,api,show);
    resetWarmFrames();
    activeParticles = []; previewEvents = []; stageEvents = [];
    pf('images').replaceChildren();
    pf('stage-empty').textContent = '正在读取技能预览…';
    return ++requestVersion;
  }
  function syncRelatedSelection() {
    pf('chapter-form').value=committedForm;
  }
  function restorePreview() {
    previewPending=false;
    pf('skill').value=currentSkill;
    syncRelatedSelection();
    syncChapterSkills();
    pf('stage-empty').textContent='当前时间点没有可显示的图层。';
    if(currentSkill) render();
  }
  function formForSkill(forms, appearance, id) {
    const same=forms.filter(form=>form.appearance===appearance);
    const linked=same.find(form=>form.skillIds?.includes(String(id)));
    return linked || (same.length===1 ? same[0] : null);
  }
  function displayLook(value,label) {
    const looks=pf('look');
    if (value && ![...looks.options].some(option=>option.value===value)) looks.add(new Option(label || value,value));
    looks.value=value;
  }
  async function readPerformance(preferredSkill, requestForm=null, shared=null) {
    const requested=shared?.project.appearance || requestForm?.appearance || pf('look').value;
    const previousLook=draftKey || pf('look').value;
    const previousLabel=appearanceLabels.get(previousLook);
    const previousSkill=scene?.skills?.find(row=>String(row.id)===currentSkill);
    if(!requested){pf('status').textContent='请选择外观';return false}
    const read=++readSequence;
    const version=++requestVersion;
    if(previewPending) restorePreview();
    if (project) displayLook(previousLook,previousLabel);
    syncRelatedSelection();
    if (project && !discardOkay()){
      pf('status').textContent='已取消切换';
      pf('read').setAttribute('aria-busy','false');
      return false;
    }
    if(requestForm?.unavailable){
      pf('read').setAttribute('aria-busy','false');
      pf('status').textContent=requestForm.unavailable;
      return false;
    }
    const edits=editVersion;
    pf('read').setAttribute('aria-busy','true');
    pf('status').textContent='正在读取技能…';
    try {
      const query='appearance='+encodeURIComponent(requested);
      const [x,base,draft]=await Promise.all([
        api('performance/scene?'+query),
        api('performance/project?'+query),
        api('performance/draft?'+query)
      ]);
      if(version!==requestVersion)return false;
      if(edits!==editVersion)throw Error('读取期间草稿已修改，请重新选择外观。');
      if(pf('look').value!==previousLook)throw Error('外观选择已更改，请读取所选外观。');
      const nextOriginal={project:base.project||{schema:1,appearance:requested,skill:'',edits:[]},assets:base.assets||{}};
      const nextProject=copy(shared?.project||draft.project||nextOriginal.project);
      const nextAssets=copy(shared?shared.assets:(draft.project?draft.assets||{}:nextOriginal.assets));
      const choices=x.skills||[];
      // A distinct stage prefab owns its complete action groups. Shared prefabs
      // require a proven phase branch; their explicit stance clips stay in use.
      let mappedKey='';
      const distinctStage=requestForm && (x.chapterForms||[]).filter(f=>f.appearance===requested).length===1;
      if(distinctStage && previousSkill && previousSkill.detail>=7) {
        const prior=(scene.chapterSkillMapping||[]).find(row=>row.skill+':'+row.target===committedChapterSkill);
        const rows=(x.chapterSkillMapping||[]).filter(row=>
          prior ? prior.skill===row.skill && prior.source===row.source :
          previousSkill.detail===row.source && previousSkill.coinSkillIds?.includes(row.skill));
        if(prior || rows.length) {
          const routed=rows.length===1 && chapterPreview(rows[0],choices);
          if(!routed)throw Error('该阶段缺少唯一可确认的攻击分支，已保留原预览。');
          preferredSkill=String(routed.id);
          mappedKey=rows[0].skill+':'+rows[0].target;
        }
      }
      let selected=preferredSkill!=null ? choices.find(s=>String(s.id)===String(preferredSkill))
        : choices.find(s=>String(s.id)===String(nextProject.skill)) || choices[0];
      if (!selected) throw Error(preferredSkill!=null?'所选阶段或技能缺少精确预览绑定。':
                                 x.missing?.[0]?.reason || '这个外观没有可读取的技能。');
      if (!['partial','unavailable'].includes(selected.framesState)) {
        const result=await api('performance/scene?'+query+'&skill='+encodeURIComponent(selected.id));
        if(version!==requestVersion)return false;
        if(edits!==editVersion || pf('look').value!==previousLook)throw Error('读取期间选择或草稿已修改，请重新读取。');
        const loaded=result.skills?.find(s=>String(s.id)===String(selected.id));
        if(!loaded)throw Error(result.missing?.[0]?.reason || '无法定位所选技能。');
        choices[choices.indexOf(selected)]=loaded;
        selected=loaded;
      }
      const commitVersion=beginPreviewRead();
      scene=x;draftKey=requested;draftRevision=draft.revision||'';committedChapterSkill=mappedKey;
      atlasList=[];pf('atlas').innerHTML='';
      displayLook(requested,requestForm?.label || appearanceLabels.get(requested));
      const related=pf('chapter-form'),forms=x.chapterForms||[];
      related.replaceChildren(new Option('选择关联外观',''));
      for(const form of forms)related.add(new Option(form.label,form.key||form.appearance));
      const selectedForm=formForSkill(forms,requested,selected.id);
      committedForm=selectedForm?(selectedForm.key||selectedForm.appearance):'';
      syncRelatedSelection();
      related.hidden=pf('chapter-form-label').hidden=!forms.length;
      original=nextOriginal;project=nextProject;assets=nextAssets;
      project.edits??=[];dirty=Boolean(shared);undoStack=[];currentSkill=project.skill=String(selected.id);
      pf('skill').replaceChildren(...choices.map(row=>new Option(row.label,String(row.id))));
      pf('skill').value=currentSkill;pf('skill').disabled=false;
      pf('draft-status').textContent=shared?'已打开分享包，尚未保存':draft.project?'已读取本地草稿':'原案';
      pf('name').value=project.name||'';pf('author').value=project.author||'';
      previewPending=false;
      pf('stage-empty').textContent='当前时间点没有可显示的图层。';
      syncChapterSkills();
      render();
      const failed=await prepareBody(selected);
      if(commitVersion===requestVersion)pf('status').textContent=failed?'已读取，'+failed+' 张主体帧尚未解码。':'已读取';
      return commitVersion===requestVersion;
    }catch(error){
      if(version===requestVersion){
        if(project)displayLook(previousLook,previousLabel);
        syncRelatedSelection();
        pf('status').textContent=error.message;
      }
      return false;
    }finally{
      if(read===readSequence)pf('read').setAttribute('aria-busy','false');
    }
  }
  pf('read').onclick=()=>readPerformance();
  let shareGeneration=0;
  pf('open-share').onchange=async event=>{
    const input=event.currentTarget, file=input.files[0], version=requestVersion, edits=editVersion;
    if(!file)return;
    const owner=++shareGeneration;
    try{
      if(file.size>34*1024*1024)throw Error('分享包超过 34 MiB');
      const response=await fetch('api/performance/open',{method:'POST',headers:{'Content-Type':'application/zip','X-Workbench':token},body:file});
      const shared=await response.json();
      if(owner!==shareGeneration)return;
      if(!response.ok)throw Error(shared.error||'读取分享包失败');
      if(version!==requestVersion || edits!==editVersion)throw Error('读取分享包期间已切换或编辑，请重新选择文件');
      await readPerformance(shared.project.skill,null,shared);
    }catch(error){if(owner===shareGeneration)pf('status').textContent=error.message;}
    finally{if(owner===shareGeneration)input.value='';}
  };
  pf('chapter-form').onchange=()=>{
    const key=pf('chapter-form').value;
    const form=(scene?.chapterForms||[]).find(row=>(row.key||row.appearance)===key);
    if(form) return readPerformance(form.previewSkill,{...form,key});
    syncRelatedSelection();
  };
  function syncChapterSkills() {
    const control=pf('chapter-skill');
    const mapping=scene?.chapterSkillMapping || [];
    const options=mapping.map(row=>({...row, preview:chapterPreview(row)}));
    control.replaceChildren(new Option('选择人格技能',''));
    for(const row of options){
      const label=String(row.skill)+(row.donorSkill?' → '+row.donorSkill:'');
      const missing=row.donorSkill?' · 未找到唯一目标技能':' · 无唯一预览';
      const option=new Option(label+' · 动作组 '+row.target+(row.preview?'':missing),
                              String(row.skill)+':'+row.target);
      option.disabled=!row.preview;
      control.add(option);
    }
    const matches=options.filter(row=>String(row.preview?.id)===currentSkill);
    control.value=matches.some(row=>String(row.skill)+':'+row.target===committedChapterSkill)
      ? committedChapterSkill : matches.length===1 ? String(matches[0].skill)+':'+matches[0].target : '';
    control.hidden=pf('chapter-skill-label').hidden=!options.length;
  }
  let committedChapterSkill='';
  function chapterPreview(row, skills=scene?.skills||[]) {
    const choices=skills.filter(s=>s.detail===row.target);
    if(row.donorSkill){
      const donor=choices.filter(s=>s.coinSkillIds?.includes(row.donorSkill));
      return donor.length===1 ? donor[0] : null;
    }
    const exact=choices.filter(s=>s.coinSkillIds?.includes(row.skill));
    if(exact.length) return exact.length===1 ? exact[0] : null;
    // A group-only mapping identifies a skill only when the group has one possible route.
    return choices.length===1 && String(choices[0].id)===String(row.target) ? choices[0] : null;
  }
  pf('chapter-skill').onchange=()=>{
    const key=pf('chapter-skill').value;
    const row=(scene?.chapterSkillMapping||[]).find(r=>r.skill+':'+r.target===key);
    const selected=row && chapterPreview(row);
    if(selected){
      pf('skill').value=String(selected.id);
      return readSkill(key);
    }
    syncChapterSkills();
    if(row) pf('status').textContent='当前外观缺少唯一的目标技能，已保留正在显示的预览。';
  };
  pf('skill').onchange=()=>readSkill('');
  async function readSkill(chapterKey){
    if (!project || !pf('skill').value) return false;
    if(currentSkill && pf('skill').value!==currentSkill && !discardOkay()){
      ++requestVersion;restorePreview();pf('status').textContent='已取消切换';return false;
    }
    const version = beginPreviewRead(), currentProject = project, owner=draftKey, edits=editVersion, requestedSkill = pf('skill').value;
    try {
      const result = await api('performance/scene?appearance=' + encodeURIComponent(owner) +
        '&skill=' + encodeURIComponent(requestedSkill));
      if (version !== requestVersion) return false;
      if (project !== currentProject || owner!==draftKey || edits!==editVersion) throw Error('草稿已更改，请重新选择技能。');
      const selected = result.skills?.find(x => String(x.id) === requestedSkill);
      if (!selected) throw Error(result.missing?.[0]?.reason || '此技能已无法在所选外观中定位。');
      const index = scene.skills.findIndex(x => String(x.id) === requestedSkill);
      if (index < 0) throw Error('当前外观中没有这项技能。');
      pf('status').textContent='正在准备技能画面…';
      const failed=await prepareBody(selected);
      if (version !== requestVersion) return false;
      if (project !== currentProject || owner!==draftKey || edits!==editVersion) throw Error('草稿已更改，请重新选择技能。');
      scene.skills[index] = selected;
      previewPending=false;
      currentSkill = project.skill = requestedSkill;
      const form=formForSkill(scene.chapterForms||[],owner,currentSkill);
      committedForm=form?.key||'';
      committedChapterSkill=chapterKey;
      syncRelatedSelection();syncChapterSkills();
      pf('stage-empty').textContent = '当前时间点没有可显示的图层。';
      pf('status').textContent = failed ? '已读取，'+failed+' 张主体帧尚未解码。' : '已读取';
      render();
      return true;
    }catch(e){
      if (version === requestVersion) {
        restorePreview();
        pf('status').textContent = e.message;
      }
      return false;
    }
  };pf('time').oninput=show;pf('event').onchange=eventSelect;
  let playGeneration = 0;
  pf('play').onclick = () => {
    if (previewPending || !skill()) return;
    const generation = ++playGeneration;
    playing = !playing;
    pf('play').textContent = playing ? '暂停' : '播放';
    if (!playing) { window.performanceAudio?.pause(); return; }
    const slider = pf('time');
    if (Number(slider.value) >= Number(slider.max)) slider.value = 0;
    let position = Number(slider.value), displayed = position;
    last = performance.now();
    requestAnimationFrame(function tick(now) {
      if (!playing || generation !== playGeneration) return;
      if (Number(slider.value) !== displayed) position = Number(slider.value);
      position += (now-last) / 1000 * Number(pf('speed').value);
      last = now;
      const duration = Number(slider.max);
      if (position >= duration) {
        if (pf('loop').checked && duration > 0) {
          position %= duration; window.performanceAudio?.pause();
        } else { position = duration; playing = false; pf('play').textContent = '播放'; }
      }
      slider.value = position;
      displayed = Number(slider.value);
      showAt(position);
      if (playing) requestAnimationFrame(tick);
    });
  };
  pf('replace').onclick=async()=>{
    let s=skill(),f=s?.frames?.[+pf('frame').value],file=pf('file').files[0];if(!f||!file){
      pf('status').textContent='请选择帧和图片';return
    }let currentProject=project,currentAssets=assets,scope=pf('scope').value;let r=new FileReader();r.onload=()=>{
      if(project!==currentProject)return;markChange();let path='assets/frame-'+Date.now()+'.png';currentAssets[path]=r.result.split(',')[1];currentProject.edits=currentProject.edits.filter(x=>!(x.kind==='frame'&&x.source===f.key&&x.scope===scope&&(scope==='appearance'||String(x.skill)===String(s.id))));currentProject.edits.push({
        kind:'frame',skill:s.id,source:f.key,scope,asset:path
      });show();pf('status').textContent='替换已记录'
    };r.readAsDataURL(file)
  };
  pf('restore').onclick=()=>{
    let s=skill(),f=s?.frames?.[+pf('frame').value];if(!f)return;project.edits=project.edits.filter(x=>!(x.kind==='frame'&&(x.scope==='appearance'||String(x.skill)===String(s.id))&&x.source===f.key));show()
  };
  pf('edit').onclick=()=>{
    let s=skill(),index=+pf('event').value,e=s?.events?.[index];if(!e)return;project.edits=project.edits.filter(x=>!(x.kind==='event'&&(x.scope==='appearance'||String(x.skill)===String(s.id))&&(x.source?sameSource(x.source,e.source):x.index===index)));project.edits.push({
      kind:'event',skill:s.id,index,source:e.source,scope:e.track==='effect'?pf('effect-scope').value:'skill',track:e.track,label:e.label,time:+pf('event-time').value,duration:+pf('duration').value,...(pf('disable-effect').checked&&e.track==='effect'?{disabled:true}:{}),...(pf('use-color').checked&&e.track==='effect'?{color:pf('color').value}:{})
    });pf('status').textContent='已记录，可在时间线上查看修改后的演出';render()
  };
  pf('export').onclick=async()=>{
    try{
      if(!project)throw Error('请先读取技能');let r=await fetch('api/performance/export',{
        method:'POST',headers:{
          'Content-Type':'application/json','X-Workbench':token
        },body:JSON.stringify({
          name:pf('name').value,author:pf('author').value,project,assets
        })
      });if(!r.ok)throw Error((await r.json()).error||'导出失败');let url=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=url;a.download=(pf('name').value||'performance')+'.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);pf('status').textContent='已导出演出外观包'
    }catch(e){
      pf('status').textContent=e.message
    }
  };
  window.createPerformanceCatalog(pf, api, esc, rows => {
    appearanceLabels = new Map(rows.map(row => [row.id,row.label]));
    updateStageTitle(skill());
  });
  for(const [id,d] of [['prev',-1],['next',1]])pf(id).onclick=()=>{
    let times=[...new Set((skill()?.frames||[]).map(f=>previewTime(Number(f.time))))].sort((a,b)=>a-b),t=+pf('time').value,next=d<0?times.filter(x=>x<t-.001).at(-1):times.find(x=>x>t+.001);if(next!=null){
      pf('time').value=next;show()
    }
  };
  pf('png').onclick = async () => {
    try {
      if (playing) pf('play').click();
      const canvas = await captureFrame(), link = document.createElement('a');
      link.download = 'performance-frame.png'; link.href = canvas.toDataURL('image/png'); link.click();
    } catch (error) { pf('status').textContent = error.message; }
  };

  for(const id of ['actor','aux','particles','transparent','camera'])pf(id).onchange=show;
  pf('audio-load').onclick = () => window.performanceAudio.load(previewEvents);
  let renderCancelled = false, exporting = false;
  pf('cancel-render').onclick = () => { renderCancelled = true; };
  async function exportPreview(format) {
    if (exporting) return;
    exporting = true;
    const controls = [...document.querySelectorAll('#performance button:enabled, #performance select:enabled, #performance input:enabled')]
      .filter(control => control !== pf('cancel-render'));
    for (const control of controls) control.disabled = true;
    try {
      const selected = skill(), originalTime = pf('time').value, version = requestVersion;
      if (!selected || !(selected.duration > 0)) throw Error('请先读取有效技能');
      const fps = 10, count = Math.ceil(previewDuration() * fps);
      if (count > 300) throw Error('技能超过 30 秒，请缩短后导出');
      renderCancelled = false;
      playing = false;
      window.performanceAudio?.pause();
      pf('play').textContent = '播放';
      const frames = [];
      try {
        for (let index = 0; index < count; index++) {
          if (renderCancelled || version !== requestVersion) throw Error('导出已取消');
          pf('time').value = index / fps;
          show();
          const canvas = await captureFrame();
          if (renderCancelled || version !== requestVersion) throw Error('导出已取消');
          frames.push(canvas.toDataURL('image/png').split(',')[1]);
          pf('status').textContent = '正在导出已预览内容：' + (index + 1) + '/' + count;
          await new Promise(resolve => setTimeout(resolve, 0));
        }
      } finally {
        if (version === requestVersion) { pf('time').value = originalTime; show(); }
      }
      if (renderCancelled) throw Error('导出已取消');
      const response = await fetch('api/performance/render', {
        method: 'POST', headers: {'Content-Type':'application/json', 'X-Workbench':token},
        body: JSON.stringify({format, fps, frames})
      });
      if (!response.ok) throw Error((await response.json()).error || '导出失败');
      if (renderCancelled || version !== requestVersion) throw Error('导出已取消');
      const url = URL.createObjectURL(await response.blob());
      const a = document.createElement('a');
      a.href = url; a.download = format === 'gif' ? 'preview.gif' : 'preview-frames.zip'; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      pf('status').textContent = '已导出当前预览内容；未解析的画面和声音不包含在内。';
    } catch (error) { pf('status').textContent = error.message; }
    finally {
      exporting = false;
      for (const control of controls) control.disabled = false;
    }
  }
  pf('sequence').onclick = () => exportPreview('png');
  pf('gif').onclick = () => exportPreview('gif');
  pf('apply-part').onclick = () => {
    const s=skill(), part=s?.parts?.[Number(pf('part').value)], speed=Number(pf('part-speed').value), hold=Number(pf('hold').value);
    if(!part || !(part.duration>0) || !(speed>=0.1 && speed<=4) || !(hold>=0 && hold<=10)) { pf('status').textContent='请选择有效片段，速度须为 0.1 至 4，定格为 0 至 10 秒'; return; }
    if(!part.source?.cab || !part.source?.path_id){pf('status').textContent='此片段缺少可保存的来源定位';return;} project.edits=project.edits.filter(x=>!(x.kind==='segment'&&String(x.skill)===String(s.id)));project.edits.push({kind:'segment',skill:s.id,source:part.source,part:part.index,start:Number(part.time),end:Number(part.time)+Number(part.duration),speed,hold}); render();
  };
  pf('reset-part').onclick = () => { if(skill())project.edits=project.edits.filter(x=>!(x.kind==='segment'&&String(x.skill)===String(skill().id))); render(); };

  let atlasList=[];
  pf('atlas-list').onclick=async()=>{try {
    if(!project)throw Error('请先读取外观');
    const current=project, result=await api('performance/atlases?appearance='+encodeURIComponent(project.appearance));
    if(project!==current)return;
    atlasList=result.atlases||[];
    pf('atlas').innerHTML=atlasList.map((a,i)=>`<option value="${i}">${esc(a.name)} · ${a.width}×${a.height}</option>`).join('');
    pf('status').textContent=`已读取 ${atlasList.length} 张图集`;
  }catch(error){pf('status').textContent=error.message}};
  pf('atlas-download').onclick=()=>{const item=atlasList[Number(pf('atlas').value)];if(!project||!item)return;const a=document.createElement('a');a.href='api/performance/atlas?appearance='+encodeURIComponent(project.appearance)+'&source='+encodeURIComponent(item.key);a.download=(item.name||'atlas')+'.png';a.click()};
  pf('atlas-replace').onclick=()=>{const item=atlasList[Number(pf('atlas').value)],file=pf('atlas-file').files[0],current=project;if(!item||!file||!current){pf('status').textContent='请选择图集和 PNG';return}const reader=new FileReader();reader.onload=()=>{if(project!==current)return;const image=new Image();image.onload=()=>{if(project!==current)return;if(image.naturalWidth!==item.width||image.naturalHeight!==item.height){pf('status').textContent='替换图集尺寸必须与原图一致';return}markChange();const path='assets/atlas-'+Date.now()+'.png';assets[path]=reader.result.split(',')[1];current.edits=current.edits.filter(x=>!(x.kind==='atlas'&&x.source===item.key));current.edits.push({kind:'atlas',skill:current.skill,source:item.key,scope:'appearance',asset:path});pf('status').textContent='图集替换已记录';show()};image.onerror=()=>pf('status').textContent='图片无法读取';image.src=reader.result};reader.readAsDataURL(file)};
  pf('atlas-restore').onclick=()=>{const item=atlasList[Number(pf('atlas').value)];if(!item||!project)return;project.edits=project.edits.filter(x=>!(x.kind==='atlas'&&x.source===item.key));pf('status').textContent='图集已恢复';show()};
  pf('target').onchange=async()=>{const selected=pf('target').value, generation=++targetGeneration;targetFrame=null;if(['none','recorded','practice'].includes(selected)){show();return}try{pf('status').textContent='正在读取目标素材…';const result=await api('performance/scene?appearance='+encodeURIComponent(selected));if(generation!==targetGeneration)return;targetFrame=(result.skills||[]).flatMap(x=>x.frames||[]).find(x=>x.actor&&x.thumb)||null;pf('status').textContent=targetFrame?'目标使用本机静态帧；不模拟其他角色动作':'目标没有可用主体帧';show()}catch(error){if(generation===targetGeneration)pf('status').textContent=error.message}};
  document.addEventListener('mos-performance-frames-query', event=>{event.detail.state={skill:skill(),project,assets,appearance:project?.appearance,frame:skill()?.frames?.[Number(pf('frame').value)],lookOptions:[...pf('look').options].map(x=>({value:x.value,label:x.textContent}))}});
  document.addEventListener('mos-performance-frames-apply', event=>{if(!project||!Array.isArray(event.detail.items))return;markChange();for(const item of event.detail.items){project.edits=project.edits.filter(x=>!(x.kind==='frame'&&x.source===item.source&&x.scope===item.scope&&(item.scope==='appearance'||String(x.skill)===String(item.skill))));assets[item.asset]=item.content;project.edits.push({kind:'frame',skill:item.skill,source:item.source,scope:item.scope,asset:item.asset})}show();event.detail.applied=true});
  for(const id of ['restore','edit','apply-part','reset-part','atlas-restore']){
    const action=pf(id).onclick;
    pf(id).onclick=function(event){markChange();return action.call(this,event)};
  }
  pf('save-draft').onclick=async()=>{try{if(!project)throw Error('请先读取方案');const savedKey=draftKey, snapshot=copy(project), snapshotAssets=copy(assets);const result=await api('performance/draft',{key:savedKey,project:snapshot,assets:snapshotAssets,revision:draftRevision});if(draftKey!==savedKey)return;draftRevision=result.revision;if(JSON.stringify(project)===JSON.stringify(snapshot)&&JSON.stringify(assets)===JSON.stringify(snapshotAssets)){dirty=false;pf('draft-status').textContent='草稿已保存'}else pf('draft-status').textContent='已保存，之后仍有未保存修改'}catch(error){pf('status').textContent=error.message}};
  pf('undo').onclick=()=>{const previous=undoStack.pop();if(!previous)return;++editVersion;window.performanceUnity?.invalidate();project=previous.project;assets=previous.assets;dirty=true;pf('draft-status').textContent='有未保存修改';render()};
  pf('original').onclick=()=>{if(!original)return;markChange();project=copy(original.project);assets=copy(original.assets);project.skill=pf('skill').value;render();pf('status').textContent='已恢复原案，保存草稿后生效'};
  if (window.performanceUnity) {
    for (const name of ['look','camera','target','actor','aux','particles','transparent']) {
      pf(name).addEventListener('change',window.performanceUnity.invalidate);
    }
    window.addEventListener('pagehide',window.performanceUnity.invalidate);
    window.performanceUnity.setup(api, () => {
      const selected=skill();
      if (!selected || !project || !currentSkill || pf('look').value !== draftKey) throw Error('请先读取当前外观与技能。');
      if (project.edits?.length) throw Error('此方案含演出修改，请使用编辑预览查看修改后的画面。');
      const sceneOptions={camera:pf('camera').value,target:pf('target').value};
      for(const name of ['actor','aux','particles','transparent']) sceneOptions[name]=pf(name).checked;
      if (!['none','recorded','practice'].includes(sceneOptions.target)) throw Error('自选静态目标请使用编辑预览。');
      if (!sceneOptions.actor || !sceneOptions.aux || !sceneOptions.particles) throw Error('完整渲染需要启用主体、辅助层与特效。');
      const fps=60, duration=selected.presentationClock?.sourceEnd??selected.duration, count=Math.ceil(duration*fps);
      if (!Number.isFinite(duration) || count<1 || count>10800) throw Error('完整渲染支持时长不超过 180 秒的技能。');
      const h=framing.height, w=h*16/9, baseX=actorAnchor(sceneOptions.target);
      const samples=Array.from({length:count},(_,i)=>{
        const time=i/fps, pose=effectsAt(time), zoom=pose.zoom;
        return {time,camera:{x:(.5-baseX)*w-pose.shakeX*w/zoom,y:(framing.ground-.5)*h+pose.shakeY*h/zoom,size:h/(2*zoom)},
          actor:{x:pose.x*w,y:-pose.y*h,z:0,scaleX:pose.facing,scaleY:1},
          target:{x:(framing.target-baseX)*w,y:0,z:0,scaleX:1,scaleY:1}};
      });
      return {appearance:draftKey,skill:selected.id,project,assets:{},scene:sceneOptions,fps,samples};
    });
  }
  window.addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue=''}});
})();

