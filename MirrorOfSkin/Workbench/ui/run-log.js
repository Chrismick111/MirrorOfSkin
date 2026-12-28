/* Only the rows around the viewport own DOM nodes. API cursors are byte offsets. */
window.createRunLog = function createRunLog(root, api, endpoints = {}) {
  const find = id => root.querySelector('#' + id);
  const box = find('eventLog'), content = find('eventRows'), empty = find('eventEmpty');
  const controls = Object.fromEntries(['Source','Level','Search','Since','Until','Limit']
    .map(key => [key, find('event' + key)]));
  const detail = find('eventDetail'), detailText = find('eventFullText');
  const inspector = find('eventInspector'), rawText = find('eventRawText');
  const copyButtons = [find('eventCopy'),find('eventDialogCopy')];
  const detailStatuses = [find('eventDetailStatus'),find('eventDialogStatus')];
  const narrow = matchMedia('(max-width: 1050px)');
  const older = find('loadOlderEvents'), range = find('eventRange'), follow = find('followEvents');
  const followStatus = find('eventFollowStatus'), historyNotice = find('eventHistoryNotice');
  const HEIGHT = 24, OVERSCAN = 12;
  const LEVEL = { error: '错误', warning: '警告', info: '运行', debug: '调试' };
  const visible = new Map(), spare = [];
  let rows = [], history = null, tail = null, active = false, epoch = 0;
  let request, detailRequest, poll, debounce, frame, selected, scrollTop = 0, searching = false, dividers = 0;
  const exports = [
    {button:find('exportEvents'), status:find('eventLogSaveStatus'), route:'run-log-save', label:'日志',
     args:()=>({source:controls.Source.value,stream:tail?.stream||''})},
  ].filter(job => job.button);

  async function saveFile(job, start, state) {
    if (job.running) return;
    job.running = true;
    if (start) {
      job.button.disabled = true;
      job.status.textContent = '正在打开另存为窗口…';
    }
    try {
      if (start) state = await api(job.route+'-start',job.args());
      job.button.disabled = true;
      while (state.busy) {
        job.status.textContent = state.stage==='choosing' ? '请在另存为窗口选择' + job.label + '保存位置…' :
          '正在保存' + job.label + (state.total>0?' · '+Math.min(99,Math.floor(state.written*100/state.total))+'%':'…');
        await new Promise(resolve=>setTimeout(resolve,300));
        state = await api(job.route+'-status');
      }
      job.status.textContent = state.stage==='done' && state.path ? job.label+'已保存至 '+state.path :
        state.stage==='error' ? job.label+'保存失败 · '+state.error : '';
    } catch (error) {
      job.status.textContent = job.label+'保存失败 · '+error.message;
    } finally {
      job.running = false;
      job.button.disabled = false;
    }
  }
  for (const job of exports) job.button.onclick=()=>saveFile(job,true);
  async function resumeSave(job) {
    try {
      const state=await api(job.route+'-status');
      if (state.busy) await saveFile(job,false,state);
    } catch (error) {
      if (!job.running) job.status.textContent=job.label+'状态读取失败 · '+error.message;
    }
  }

  function url(type, args) {
    const address = new URL(endpoints[type] || ('api/run-log' + (type ? '-' + type : '')), location.href);
    for (const [key,value] of Object.entries(args))
      if (value !== null && value !== undefined && value !== '') address.searchParams.set(key,value);
    return address;
  }
  function filters() {
    return {source:controls.Source.value, level:controls.Level.value, q:controls.Search.value.trim(),
            since:controls.Since.value, until:controls.Until.value, limit:controls.Limit.value};
  }
  function color(text, query) {
    const escape = s => s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
    const pattern = /^(\[MOS\]) (\[[^\]]+\])|([\p{L}][\p{L}\w]*=)|(\b\d+(?:\.\d+)?\b)|(不可用|失败|被占用|错误|回退)/gu;
    const emphasis = s => {
      if (!query) return escape(s);
      const i = s.toLowerCase().indexOf(query.toLowerCase());
      return i < 0 ? escape(s) : escape(s.slice(0,i)) + '<mark>' +
        escape(s.slice(i,i+query.length)) + '</mark>' + escape(s.slice(i+query.length));
    };
    let result = '', end = 0;
    for (const match of text.matchAll(pattern)) {
      result += emphasis(text.slice(end,match.index));
      result += match[1] ? '<span class="log-tag">'+escape(match[1])+'</span> <span class="log-time">'+escape(match[2])+'</span>'
        : '<span class="'+(match[3]?'log-key':match[4]?'log-num':'log-warn')+'">'+emphasis(match[0])+'</span>';
      end = match.index + match[0].length;
    }
    return result + emphasis(text.slice(end));
  }
  function render() {
    frame = 0;
    if (!active) return;
    content.style.height = (rows.length * HEIGHT) + 'px';
    empty.hidden = rows.length !== 0;
    const first = Math.max(0, Math.floor(box.scrollTop / HEIGHT) - OVERSCAN);
    const end = Math.min(rows.length, Math.ceil((box.scrollTop + box.clientHeight) / HEIGHT) + OVERSCAN);
    for (const [index,node] of visible) {
      if (index < first || index >= end || node.record !== rows[index]) {
        visible.delete(index);
        node.remove();
        spare.push(node);
      }
    }
    let anchor = content.firstChild;
    for (let index=first; index<end; index++) {
      if (visible.has(index)) {
        anchor=visible.get(index).nextSibling;
        continue;
      }
      let node = spare.pop();
      if (!node) {
        node = document.createElement('div');
        node.className = 'run-log-row';
        node.innerHTML = '<span data-log-time></span><span data-log-level></span>' +
          '<span data-log-source></span><span data-log-event></span><span data-log-text></span>';
      }
      const record = rows[index];
      node.record = record;
      node.style.top = (index * HEIGHT) + 'px';
      node.dataset.level = record.level || '';
      node.toggleAttribute('data-has-record', !!record.stream);
      node.toggleAttribute('data-alternate', index % 2 === 1);
      const text = record.text || record.summary || '';
      record.message ??= record.summary || text.replace(/^\[MOS\]\s*\[[^\]]*\]\s*/, '');
      record.markup ??= color(record.message, controls.Search.value.trim());
      const stamp = record.time || '';
      const timeCell = node.querySelector('[data-log-time]');
      timeCell.textContent = stamp.replace(/^\d{4}-\d\d-\d\d[ T]/, '');
      timeCell.title = stamp;
      const levelCell = node.querySelector('[data-log-level]');
      levelCell.textContent = LEVEL[record.level] || record.level || '';
      levelCell.className = record.level || '';
      node.querySelector('[data-log-source]').textContent = record.source || '';
      node.querySelector('[data-log-event]').textContent = record.event || '';
      const cell = node.querySelector('[data-log-text]');
      cell.innerHTML = record.markup;
      cell.title = text;
      markSelected(node);
      content.insertBefore(node,anchor);
      visible.set(index,node);
    }
  }
  function queueRender() {
    if (!frame) frame = requestAnimationFrame(render);
  }
  function note(message) {
    const count = rows.length - dividers;
    range.textContent = message || (count ? '已加载 '+count+' 条' : '没有符合条件的记录');
    empty.textContent = message || '没有符合条件的记录';
    older.classList.toggle('hidden', !history?.before);
  }
  function atBottom() {
    return box.scrollHeight - box.scrollTop - box.clientHeight < HEIGHT + 4;
  }
  function updateFollow() {
    const following = atBottom();
    followStatus.textContent = following ? '实时跟随' : '跟随已暂停';
    followStatus.toggleAttribute('data-following', following);
    historyNotice.hidden = following;
    follow.disabled = following;
  }
  function syncSourceTitle() {
    const option = controls.Source.selectedOptions && controls.Source.selectedOptions[0];
    controls.Source.title = option ? option.textContent : '';
  }
  function updateSources(items) {
    if (!items) return;
    const selected = controls.Source.value;
    controls.Source.replaceChildren(...items.map(item=>new Option(item.label,item.id)));
    if (items.some(item=>item.id===selected)) controls.Source.value = selected;
    syncSourceTitle();
  }
  const historyOf = page => ({before:page.before,before_anchor:page.before_anchor,stream:page.stream});
  const tailOf = page => ({after:page.after,anchor:page.anchor,stream:page.stream});
  async function fetchPage(args, signal) {
    const response = await fetch(url('',args),{signal,cache:'no-store'});
    if (!response.ok) throw new Error('无法读取日志（'+response.status+'）');
    return response.json();
  }
  function schedule(milliseconds=1500) {
    clearTimeout(poll);
    if (active) poll=setTimeout(()=>load(tail?'tail':'initial'),milliseconds);
  }
  async function load(kind) {
    const readingOlder = kind==='history' || kind==='fill';
    if (!active || request || (readingOlder && !history?.before)) return;
    const previousEpoch = epoch;
    const controller = new AbortController();
    request = controller;
    const args = filters(), previousTail = tail, initialLimit = Number(args.limit);
    const limit = kind==='initial' ? Math.min(initialLimit,120) :
      kind==='fill' ? Math.max(1,initialLimit-rows.length+dividers) : initialLimit;
    let again = false, continueHistory = false;
    try {
      const page = await fetchPage({...args,limit, ...(kind==='tail'?tail:readingOlder?history:{})},controller.signal);
      if (!active || epoch!==previousEpoch) return;
      const lower = atBottom(), top = box.scrollTop;
      if (kind==='initial') {
        rows = page.rows;
        dividers = 0;
        history = historyOf(page);
        tail = page.stream ? tailOf(page) : null;
      } else if (readingOlder) {
        if (page.state==='missing') {
          history=null;
          note('当前日志的旧段已不可读，可切换到归档文件');
          return;
        }
        rows = page.rows.concat(rows);
        history = historyOf(page);
      } else {
        if (page.state==='missing') {
          note('等待新的日志文件');
          return;
        }
        if (page.state==='reset') {
          // A rename can leave unread bytes in the archived file. Drain them
          // before appending the first page of the replacement.
          let archivedCursor = previousTail;
          while (archivedCursor && active && epoch===previousEpoch) {
            const archived = await fetchPage({...args,...archivedCursor,archived:'1'},controller.signal);
            if (!active || epoch!==previousEpoch || archived.state==='missing') break;
            rows.push(...archived.rows);
            archivedCursor=archived.more ? tailOf(archived) : null;
          }
          if (!active || epoch!==previousEpoch) return;
          rows.push({text:'日志已轮换或截断 · 此前的记录仍可阅读'});
          dividers++;
        }
        rows.push(...page.rows);
        tail = tailOf(page);
      }
      updateSources(page.sources);
      content.style.height = (rows.length * HEIGHT) + 'px';
      if (kind==='initial' || (kind==='tail' && lower)) box.scrollTop=box.scrollHeight;
      if (readingOlder) box.scrollTop=top+page.rows.length*HEIGHT;
      scrollTop=box.scrollTop;
      updateFollow();
      render();
      again=!!page.more;
      continueHistory=(kind==='initial'||kind==='fill') && rows.length-dividers<initialLimit && !!history?.before;
      note(continueHistory && searching ? '已找到 '+(rows.length-dividers)+' 条，继续搜索更早记录…' : '');
    } catch (error) {
      if (error.name!=='AbortError' && active && epoch===previousEpoch) note(error.message);
    } finally {
      if (request===controller) request=null;
      if (active && epoch===previousEpoch) {
        if (continueHistory) setTimeout(()=>{if (epoch===previousEpoch)load('fill');},30);
        else schedule(again?30:1500);
      }
    }
  }
  function reset() {
    epoch++;
    clearTimeout(poll);
    clearTimeout(debounce);
    request?.abort();
    request=null;
    clearDetails();
    rows=[];
    dividers=0;
    history=tail=null;
    searching=!!(controls.Search.value.trim()||controls.Level.value||controls.Since.value||controls.Until.value);
    note('正在读取日志…');
    render();
    return load('initial');
  }
  box.addEventListener('scroll',()=>{
    if (box.scrollTop<80 && box.scrollTop<scrollTop && history?.before) load('history');
    scrollTop=box.scrollTop;
    updateFollow();
    queueRender();
  },{passive:true});
  new ResizeObserver(queueRender).observe(box);
  older.onclick=()=>load('history');
  follow.onclick=()=>{ box.scrollTop=box.scrollHeight; updateFollow(); };
  controls.Search.oninput=()=>{clearTimeout(debounce);debounce=setTimeout(()=>{if(active)reset();},280);};
  for (const control of [controls.Source,controls.Level,controls.Since,controls.Until,controls.Limit])
    control.onchange=()=>{if(control===controls.Source)syncSourceTitle();if(active)reset();};
  syncSourceTitle();
  function markSelected(node) {
    node.toggleAttribute('data-selected', node.record === selected);
  }
  function detailStatus(message) {
    for (const label of detailStatuses) label.textContent = message;
  }
  function setRaw(value, ready) {
    detailText.textContent = rawText.textContent = value;
    for (const button of copyButtons) button.disabled = !ready;
  }
  function clearDetails() {
    detailRequest?.abort();
    detailRequest = selected = null;
    if (detail.open) detail.close();
    find('eventDetailEmpty').hidden = false;
    find('eventDetailContent').hidden = true;
    detailStatus('');
    setRaw('', false);
  }
  function expandDetail() {
    if (selected && !detail.open) detail.showModal();
  }
  async function inspectRecord(record) {
    detailRequest?.abort();
    const controller = new AbortController();
    detailRequest=controller;
    selected = record;
    for (const node of visible.values()) markSelected(node);
    find('eventDetailEmpty').hidden = true;
    find('eventDetailContent').hidden = false;
    const level = find('eventDetailLevel');
    level.textContent = LEVEL[record.level] || '未知级别';
    level.dataset.level = record.level || '';
    find('eventDetailName').textContent = record.event || '日志记录';
    find('eventDetailEvent').textContent = record.event || '—';
    find('eventDetailTime').textContent = record.time || '—';
    find('eventDetailSource').textContent = record.source || '—';
    find('eventDetailSummary').hidden = !record.summary;
    find('eventDetailMessage').textContent = record.summary || '';
    detailStatus(record.long ? '正在读取原始记录…' : '');
    setRaw(record.text, !record.long);
    if (narrow.matches) expandDetail();
    if (record.long) {
      try {
        const response=await fetch(url('line',{source:controls.Source.value,stream:record.stream,
                                             offset:record.offset,end:record.end,
                                             fingerprint:record.fingerprint}),{signal:controller.signal});
        if (!response.ok) throw new Error('当前日志记录已不可读');
        const value=await response.text();
        if (detailRequest===controller) {
          setRaw(value, true);
          detailStatus('');
        }
      } catch(error) {
        if (error.name!=='AbortError' && detailRequest===controller)
          detailStatus(error.message);
      }
    }
  }
  content.addEventListener('click',event=>{
    const record=event.target.closest('.run-log-row')?.record;
    if (record?.stream) inspectRecord(record);
  });
  find('eventExpand').onclick = expandDetail;
  narrow.addEventListener('change',event=>{
    if (active && !event.matches && detail.open) detail.close();
  });
  const copyRecord = async () => {
    try {
      await navigator.clipboard.writeText(detailText.textContent);
      detailStatus('已复制整条日志');
    } catch (_) {
      detailStatus('复制失败，可选中原始记录手动复制');
    }
  };
  for (const button of copyButtons) button.onclick = copyRecord;
  return {
    open(){if(active)return;active=true;for(const job of exports)resumeSave(job);return reset();},
    close(){active=false;epoch++;clearTimeout(poll);clearTimeout(debounce);request?.abort();request=null;
            clearDetails();rows=[];history=tail=null;
            visible.clear();spare.length=0;content.replaceChildren();content.style.height='0';},
  };
};
