/* One explicitly requested render belongs to one unchanged editor selection. */
window.performanceUnity = (() => {
  const el=id=>document.getElementById('pf-unity-'+id);
  let api, selection, generation=0, job='', polling, busy=false, usable=false;
  let count=0, fps=60, time=0, loading=false, displayed=-1, wanted=-1, enabled=true;
  function message(text) { el('status').textContent=text; }
  function hide() {
    el('frames').hidden=true;
    el('frames').replaceChildren();
    displayed=-1;
  }
  function controls() {
    el('start').disabled=!usable || busy;
    el('cancel').hidden=!busy;
    el('switch').hidden=!count;
    el('switch').textContent=enabled?'返回编辑预览':'显示完整渲染';
  }
  function cancel(id) {
    if (id) api('performance/unity-cancel',{job:id}).catch(()=>{});
  }
  function invalidate() {
    const hadRender=busy || count;
    generation++;clearTimeout(polling);
    cancel(job);job='';busy=false;count=0;loading=false;enabled=true;hide();controls();
    if (hadRender) message('已返回编辑预览。');
  }
  function seek(value) {
    time=value;
    if (!enabled || !count || !Number.isFinite(value)) return;
    wanted=Math.min(count-1,Math.max(0,Math.floor(value*fps+1e-7)));
    if (loading || wanted===displayed) return;
    const run=generation, index=wanted, image=new Image();
    loading=true;image.alt='技能演出渲染帧';
    image.src='api/performance/unity-frame?job='+encodeURIComponent(job)+'&index='+index;
    image.decode().then(()=>{
      if (generation!==run || !enabled) return;
      el('frames').replaceChildren(image);el('frames').hidden=false;displayed=index;
    }).catch(()=>{
      if (generation===run) {enabled=false;hide();controls();message('渲染帧读取失败，可重新渲染。');}
    }).finally(()=>{
      if (generation!==run) return;
      loading=false;
      if (enabled && wanted!==displayed) seek(time);
    });
  }
  async function check(run) {
    try {
      const row=await api('performance/unity-status?job='+encodeURIComponent(job));
      if(run!==generation)return;
      if(row.state==='ready'){
        if(!Number.isSafeInteger(row.total)||row.total<1||!(row.fps>0))throw Error('渲染结果缺少有效帧数或帧率');
        busy=false;count=row.total;fps=row.fps;controls();
        const warnings=Array.isArray(row.warnings)?row.warnings.filter(Boolean):[];
        message('渲染完成，共 '+count+' 帧。'+(warnings.length?' '+warnings.join('；'):''));seek(time);
      }else if(row.state==='running'||row.state==='queued'){
        message('正在渲染 '+(row.completed||0)+'/'+(row.total||'…')+' 帧');
        polling=setTimeout(()=>check(run),450);
      }else throw Error(row.error || (row.state==='cancelled'?'渲染已取消':'渲染失败'));
    }catch(e){if(run===generation){invalidate();message(e.message);}}
  }
  async function setup(call,getSelection) {
    api=call;selection=getSelection;
    el('start').onclick=async()=>{
      if (!usable || busy)return;
      let body;
      try{body=selection();}catch(e){message(e.message);return;}
      invalidate();const run=generation;
      el('frames').style.background=body.scene?.transparent?'transparent':'#18181c';
      busy=true;controls();message('正在启动本机渲染…');
      try{
        const result=await api('performance/unity-start',body);
        if(run!==generation){cancel(result.job);return;}
        if(typeof result.job!=='string'||!result.job)throw Error('渲染任务未创建');
        job=result.job;await check(run);
      }catch(e){if(run===generation){invalidate();message(e.message);}}
    };
    el('switch').onclick=()=>{
      enabled=!enabled;if(enabled)seek(time);else hide();controls();
    };
    el('cancel').onclick=()=>{invalidate();message('渲染已取消。');};
    controls();
    try{
      const capabilities=await api('performance/unity');
      usable=capabilities.available===true;
      message(usable?'':'本机完整渲染暂不可用。'+(capabilities.reason||''));
    }catch(e){message('无法读取本机渲染状态。');}
    controls();
  }
  return {setup,seek,invalidate};
})();
