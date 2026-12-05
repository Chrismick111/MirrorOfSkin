/* Atlas preview pixels are transient and never enter the shared project. */
window.performanceAtlas = (() => {
  let selection, pages = [], frames = new Map(), task = Promise.resolve(), generation = 0, error = '';
  const status = message => {
    const label = document.getElementById('pf-atlas-preview-status');
    if (label) label.textContent = message;
  };
  function sync(project, assets, skill, api, redraw) {
    const bySource = new Map();
    for (const edit of project?.edits || []) {
      if (edit.kind === 'atlas') bySource.set(edit.source, {source:edit.source,data:assets[edit.asset]});
    }
    const next = [...bySource.values()];
    if (selection === skill && pages.length === next.length &&
        next.every((page,i) => page.source === pages[i].source && page.data === pages[i].data)) return;
    const run = ++generation;
    selection = skill; pages = next; frames = new Map(); error = '';
    const keys = [...new Set((skill?.frames || []).map(frame => frame.key).filter(Boolean))];
    if (!pages.length || !keys.length) { task = Promise.resolve(); status(''); return; }
    task = (async () => {
      const unresolved = new Set(), changed = new Map();
      status('正在从新图集生成当前技能的预览…');
      try {
        for (const page of next) {
          for (let i=0; i<keys.length; i+=256) {
            if (run !== generation) return;
            const result = await api('performance/atlas-preview',{
              appearance:project.appearance, source:page.source, data:page.data, frames:keys.slice(i,i+256)
            });
            for (const [key,url] of Object.entries(result.frames)) changed.set(key,url);
            for (const key of result.unsupported) unresolved.add(key);
          }
        }
        if (run !== generation) return;
        frames = changed;
        for (const key of frames.keys()) unresolved.delete(key);
        status('图集预览已更新 ' + frames.size + ' 张帧' +
          (unresolved.size ? '，其中另有 ' + unresolved.size + ' 张来源无法核实，显示原始切片。' : '。'));
        redraw();
      } catch (exception) {
        if (run !== generation) return;
        error = exception.message || '图集预览生成失败';
        status(error + '。暂时显示原始切片。');
      }
    })();
  }
  async function ready() {
    const run = generation;
    await task;
    if (run !== generation) throw Error('图集预览已切换，请重新导出');
    if (error) throw Error(error);
  }
  return {sync, ready, frame:key => frames.get(key)};
})();
