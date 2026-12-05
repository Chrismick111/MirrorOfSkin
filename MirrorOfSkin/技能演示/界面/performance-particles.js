(() => {
  'use strict';
  const maxDrawn = 512;
  const maxCandidates = 4096;
  const seedCache = new WeakMap();

  function canonical(value) {
    if (value === null || typeof value !== 'object') return JSON.stringify(value);
    return Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonical(value[key])).join('|');
  }
  function seed(owner, identity) {
    if (seedCache.has(owner)) return seedCache.get(owner);
    let hash = 2166136261;
    for (const character of canonical(identity)) {
      hash = Math.imul(hash ^ character.charCodeAt(0), 16777619);
    }
    seedCache.set(owner, hash);
    return hash;
  }
  function mix(value) {
    value = Math.imul(value ^ (value >>> 16), 0x21f0aaad);
    value = Math.imul(value ^ (value >>> 15), 0x735a2d97);
    return (value ^ (value >>> 15)) >>> 0;
  }
  const inRange = (range, key) => range[0] + (range[1] - range[0]) * (mix(key) / 4294967296);
  const byte = value => Math.round(Math.max(0, Math.min(1, value)) * 255);
  function hermite(keys,t) {
    if(t<=keys[0][0]) return keys[0][1];
    const index=keys.findIndex(k=>k[0]>t);
    if(index<0) return keys[keys.length-1][1];
    const left=keys[index-1], right=keys[index], dt=right[0]-left[0];
    const u=(t-left[0])/dt, v=1-u;
    return (1+2*u)*v*v*left[1]+(3-2*u)*u*u*right[1]+
      u*v*v*dt*left[3]-u*u*v*dt*right[2];
  }
  function stretchQuad(e, key, age, vx, vy, sizeX, sizeY) {
    const speed=Math.hypot(vx,vy), stretch=e.stretch;
    if(speed<1e-7 || !(stretch.lengthScale>0)) return null;
    const curves=stretch.sizeOverLife;
    const length=sizeY*(curves?hermite(curves.y,age):1)*stretch.lengthScale+speed*stretch.velocityScale;
    const thickness=sizeX*(curves?hermite(curves.x,age):1);
    if(!(length>0 && thickness>0)) return null;
    let dx=0, dy=0;
    if(stretch.disc) {
      const {x,y,inner}=stretch.disc;
      const radius=Math.sqrt(inRange([inner*inner,1],key+7));
      const theta=inRange([0,2*Math.PI],key+8);
      const u=radius*Math.cos(theta), v=radius*Math.sin(theta);
      dx=u*x[0]+v*y[0]; dy=u*x[1]+v*y[1];
    }
    // Shuriken uses the Y size for length; the image's -U edge faces forward.
    return {width:length,height:thickness,rotation:Math.atan2(-vy,-vx),dx,dy};
  }
  const white = [1,1,1,1];
  const multiply = (a,b) => a.map((v,i)=>v*b[i]);
  const lerp = (a,b,f) => a.map((v,i)=>v+(b[i]-v)*f);
  function keysAt(keys,t,mode) {
    if (t<=keys[0][0]) return keys[0].slice(1);
    const index=keys.findIndex(key=>key[0]>t);
    if (index<0) return keys[keys.length-1].slice(1);
    const right=keys[index], left=keys[index-1];
    if (mode==='fixed') return right.slice(1);
    return lerp(left.slice(1),right.slice(1),(t-left[0])/(right[0]-left[0]));
  }
  const gradientColor=(ramp,t)=>keysAt(ramp.rgb,t,ramp.mode).concat(keysAt(ramp.alpha,t,ramp.mode));
  const colorCache=new WeakMap();
  function particleColors(emitter, edit) {
    const cached=colorCache.get(emitter);
    if(cached && cached.edit===edit) return cached.sample;
    const tint=/^#[0-9a-f]{6}$/i.test(edit) && [1,3,5].map(i=>parseInt(edit.slice(i,i+2),16)/255);
    const tintKey=channels=>tint?
      tint.map(n=>n*Math.max(...channels.slice(0,3))).concat(channels.slice(3)):channels;
    const tintRamp=ramp=>ramp && {...ramp,rgb:ramp.rgb.map(([t,...rgb])=>[t,...tintKey(rgb)])};
    const initial=tintKey(emitter.color), minimum=emitter.colorMin && tintKey(emitter.colorMin);
    const start=tintRamp(emitter.startColorRamp), life=tintRamp(emitter.lifeColorRamp);
    function sampleColor(birthPhase,age,random) {
      let color=start?gradientColor(start,birthPhase):minimum?lerp(minimum,initial,random):initial;
      if(life) color=multiply(color,gradientColor(life,age));
      color=multiply(color,emitter.materialColor || white);
      return {color:'#'+color.slice(0,3).map(v=>byte(v).toString(16).padStart(2,'0')).join(''),
        alpha:Math.max(0,Math.min(1,color[3]))};
    }
    colorCache.set(emitter,{edit,sample:sampleColor});
    return sampleColor;
  }
  function meshProjection(emitter, z, key) {
    const basis=emitter.meshBasis || [[1,0,0],[0,1,0]];
    const [sx,sy]=emitter.meshScale || [1,1];
    if (!(sx>0 && sy>0)) return null;
    const [x,y]=emitter.rotationXY?.map((range,i)=>inRange(range,key+9+i)) || [0,0];
    const cx=Math.cos(x), syRot=Math.sin(y), sxRot=Math.sin(x), cy=Math.cos(y);
    const cz=Math.cos(z), sz=Math.sin(z);
    // Unity applies the serialized particle angles in Z, X, Y order.
    const project=(u,v)=>basis.map(([bx,by,bz])=>
      bx*(cy*u+syRot*sxRot*v)+by*cx*v+bz*(-syRot*u+cy*sxRot*v));
    const [ax,ay]=project(cz/sx,sz/sx);
    const [bx,by]=project(-sz/sy,cz/sy);
    if (Math.abs(ax*by-ay*bx)<1e-6) return null;
    return [ax,-ay,-bx,by];
  }

  function sample(events, time, trailOffset) {
    const result = [];
    let budget = maxCandidates;
    for (const event of events || []) {
      const elapsed = time - event.time;
      if (event.track !== 'effect' || event.disabled || !(elapsed >= 0) ||
          (event.segmentStart == null && event.outsideSegment) ||
          (event.segmentStart != null && event.time < event.segmentStart)) continue;
      const stop = Math.min(event.time + (event.duration ?? Infinity), event.segmentEnd ?? Infinity);
      if (time >= stop && !event.effect?.emitters?.[0]?.trail) continue;
      const clipTime = (event.clip_in ?? 0) + elapsed * (event.time_scale ?? 1);
      const emitters = event.effect?.emitters || [];
      for (let ei = 0; ei < emitters.length; ei++) {
        const e = emitters[ei], t = clipTime - e.delay;
        const trigger = e.trail && event.time + e.trail.birth;
        if (e.trail ? trigger >= stop : time >= stop) continue;
        if (!e.texture || !(t >= 0 && e.duration > 0 && e.lifetime?.[1] > 0) ||
            !e.direction || !e.size || !e.speed || !e.rotation || !e.color ||
            !e.scale || !e.position) continue;
        const emitterId = e.path_id == null ? mix(ei) : seed(e,e.path_id);
        const emitterSeed = mix(seed(event,event.source ?? event.label ?? '') ^ emitterId);
        const start = Math.max(0,t - e.lifetime[1]);
        const first = Math.floor(start / e.duration), last = e.looping ? Math.floor(t / e.duration) : 0;
        const colors = particleColors(e,event.color), limit = Math.min(maxDrawn-result.length, e.maxParticles ?? maxDrawn);
        let drawn = 0;
        function spawn(birth, key, birthPhase) {
          const age = t - birth, lifetime = inRange(e.lifetime,key + 1);
          if (age < 0 || age >= lifetime) return;
          const size = inRange(e.size,key + 2);
          const height = e.sizeY ? inRange(e.sizeY,key+6) : size;
          const speed = inRange(e.speed,key + 3);
          const vx = speed*e.direction[0], vy = speed*e.direction[1];
          let width=size*Math.abs(e.scale[0]), h=height*Math.abs(e.scale[1]);
          const spin=inRange(e.rotation,key+4);
          let rotation=e.angle+spin;
          let x=e.position[0]+age*vx, y=e.position[1]+age*vy;
          let trailFacing;
          if (e.trail && trailOffset) {
            const offset=trailOffset(trigger);
            trailFacing=(offset.facing || 1)*Math.sign(e.trail.rendererScale?.[0] || 1);
            x=x*trailFacing+offset.x; y+=offset.y;
          }
          const projection=e.mesh && (e.meshBasis || e.rotationXY) ? meshProjection(e,spin,key) : undefined;
          if (projection === null) return;
          if (projection) rotation=0;
          if (e.stretch) {
            const quad=stretchQuad(e,key,age/lifetime,vx,vy,width,h);
            if(!quad) return;
            width=quad.width; h=quad.height; rotation=quad.rotation;
            x+=quad.dx; y+=quad.dy;
          }
          result.push({texture:e.texture, x,y,width,height:h,rotation,
            mesh:e.mesh,
            projection,
            ...(e.behindActor === true ? {behindActor:true} : {}),
            ...(e.trail ? {trailFacing:trailFacing || 1,flipY:e.trail.rendererScale?.[1]<0} : {}),
            ...colors(birthPhase,age/lifetime,mix(key+5)/4294967296),
            blend:e.blend, order:e.sortingOrder || 0});
          drawn++;
        }
        for (let cycle = first; cycle <= last && drawn < limit && budget > 0; cycle++) {
          budget--;
          const base = cycle * e.duration, cycleSeed = mix(emitterSeed ^ mix(cycle));
          if (e.rate > 0) {
            const from = Math.max(1,Math.ceil((start - base) * e.rate));
            const end = Math.min(Math.floor((t-base)*e.rate),Math.floor(e.duration*e.rate));
            for (let n=from; n<=end && drawn<limit && budget>0; n++,budget--) {
              spawn(base+n/e.rate,mix(cycleSeed ^ mix(n)),n/e.rate/e.duration);
            }
          }
          for (let bi=0; bi<(e.bursts || []).length && drawn<limit && budget>0; bi++) {
            budget--;
            const burst=e.bursts[bi], birth=base+burst.time;
            if (birth<start || birth>t || burst.time>=e.duration) continue;
            const key=mix(cycleSeed ^ mix(~bi));
            const count=Math.floor(inRange([burst.count[0],burst.count[1]+1],key));
            for (let n=0; n<count && drawn<limit && budget>0; n++,budget--) spawn(birth,mix(key ^ mix(n)),burst.time/e.duration);
          }
          if (result.length >= maxDrawn) break;
        }
        if (result.length >= maxDrawn || budget <= 0) break;
      }
      if (result.length >= maxDrawn || budget <= 0) break;
    }
    return result.slice(0,maxDrawn).sort((a,b)=>a.order-b.order);
  }

  // Cache by decoded image identity; two packages may use the same filename.
  const tinted = new Map();
  let cachedPixels = 0;
  function textureFor(image, color) {
    if (color === '#ffffff') return image;
    let cache = tinted.get(image);
    if (cache?.has(color)) return cache.get(color);
    const w = image.naturalWidth ?? image.width, h = image.naturalHeight ?? image.height;
    if (!w || !h) return null;
    const canvas = document.createElement('canvas');
    const scale = Math.min(1,512/Math.max(w,h));
    canvas.width = Math.max(1,Math.round(w*scale));
    canvas.height = Math.max(1,Math.round(h*scale));
    const ctx = canvas.getContext('2d',{willReadFrequently:true});
    ctx.drawImage(image,0,0,canvas.width,canvas.height);
    const pixels=ctx.getImageData(0,0,canvas.width,canvas.height);
    const channels=[1,3,5].map(start=>parseInt(color.slice(start,start+2),16)/255);
    for (let i=0; i<pixels.data.length; i+=4) {
      for (let c=0;c<3;c++) pixels.data[i+c]*=channels[c];
    }
    ctx.putImageData(pixels,0,0);
    if (cachedPixels+canvas.width*canvas.height>2*1024*1024 || tinted.size>=64 || cache?.size>=32) {
      tinted.clear(); cachedPixels=0; cache=null;
    }
    if (!cache) tinted.set(image,cache=new Map());
    cache.set(color,canvas); cachedPixels+=canvas.width*canvas.height;
    return canvas;
  }
  function drawMesh(context, texture, mesh, width, height, budget) {
    const imageWidth = texture.naturalWidth ?? texture.width;
    const imageHeight = texture.naturalHeight ?? texture.height;
    for (const triangle of mesh.triangles) {
      if (budget-- <= 0) return 0;
      const [p,q,r] = triangle.map(index => mesh.points[index]);
      const [a,b,c] = triangle.map(index => mesh.uv[index]);
      const x1=(b[0]-a[0])*imageWidth, y1=(a[1]-b[1])*imageHeight;
      const x2=(c[0]-a[0])*imageWidth, y2=(a[1]-c[1])*imageHeight;
      const determinant=x1*y2-y1*x2;
      if (Math.abs(determinant)<1e-8) continue;
      const px=p[0]*width, py=-p[1]*height;
      const qx=q[0]*width, qy=-q[1]*height;
      const rx=r[0]*width, ry=-r[1]*height;
      const uX=((qx-px)*y2-(rx-px)*y1)/determinant;
      const vX=((rx-px)*x1-(qx-px)*x2)/determinant;
      const uY=((qy-py)*y2-(ry-py)*y1)/determinant;
      const vY=((ry-py)*x1-(qy-py)*x2)/determinant;
      const u=a[0]*imageWidth, v=(1-a[1])*imageHeight;
      context.save();
      context.beginPath();
      context.moveTo(px,py);
      context.lineTo(qx,qy);
      context.lineTo(rx,ry);
      context.closePath();
      context.clip();
      context.transform(uX,uY,vX,vY,px-uX*u-vX*v,py-uY*u-vY*v);
      context.drawImage(texture,0,0);
      context.restore();
    }
    return budget;
  }

  function draw(context, particles, {originX,originY,pixelsPerUnit,imageFor,facing=1}) {
    let meshBudget=8192;
    for (const particle of particles) {
      const source=imageFor(particle.texture);
      if (!source || !particle.alpha || source.complete===false) continue;
      const texture=textureFor(source,particle.color);
      if (!texture) continue;
      const w=particle.width*pixelsPerUnit, h=particle.height*pixelsPerUnit;
      context.save();
      const sign=particle.trailFacing ?? facing;
      context.translate(originX+particle.x*(particle.trailFacing?1:facing)*pixelsPerUnit,originY-particle.y*pixelsPerUnit);
      if(sign<0 || particle.flipY)context.scale(sign,particle.flipY?-1:1);
      context.rotate(-particle.rotation);
      context.globalAlpha=particle.alpha;
      context.globalCompositeOperation=particle.blend==='add'?'lighter':'source-over';
      if (particle.mesh) {
        if (particle.projection) context.transform(...particle.projection,0,0);
        meshBudget=drawMesh(context,texture,particle.mesh,w,h,meshBudget);
      } else {
        context.drawImage(texture,-w/2,-h/2,w,h);
      }
      context.restore();
    }
  }
  const api = {sample,draw};
  if (typeof window !== 'undefined') window.performanceParticles = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
