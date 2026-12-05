/* Author sprite sheets in a ZIP, or borrow a specific frame from another appearance. */
(() => {
  function pivot(frame) {
    const coordinates = frame.pivot || [0.5, 0.5];
    function limit(value) {
      return Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : 0.5;
    }
    return [limit(coordinates[0]), 1 - limit(coordinates[1])];
  }

  function placement(source, target, sourceSize, targetSize) {
    const from = pivot(source).map((ratio, axis) => ratio * sourceSize[axis]);
    const to = pivot(target).map((ratio, axis) => ratio * targetSize[axis]);
    const limits = [];
    for (let i = 0; i < 2; i++) {
      if (from[i] > 0) limits.push(to[i] / from[i]);
      const tail = sourceSize[i] - from[i];
      if (tail > 0) limits.push((targetSize[i] - to[i]) / tail);
    }
    const contain = Math.min(targetSize[0] / sourceSize[0], targetSize[1] / sourceSize[1]);
    // An edge pivot can make fitting impossible. Keep the alignment and let
    // the target canvas clip the borrowed artwork in that case.
    const scale = Math.min(...limits) || contain;
    return [to[0] - from[0] * scale, to[1] - from[1] * scale,
      sourceSize[0] * scale, sourceSize[1] * scale];
  }

  const mount = document.getElementById('pf-frame-tools');
  if (!mount) return;
  mount.innerHTML = `
    <div class="row">
      <button type="button" id="pf-frame-export">下载当前技能的原帧 ZIP</button>
      <label>修改后的 ZIP 或 PNG<input id="pf-frame-batch" type="file" multiple accept=".zip,image/png"></label>
      <button type="button" id="pf-frame-import">批量载入修改帧</button>
    </div>
    <p><small>编辑 PNG 时保留文件名和尺寸。像素未改动的帧会跳过。</small></p>
    <div class="row">
      <button type="button" id="pf-frame-donor-list">选择其他外观的帧</button>
      <label>来源外观<select id="pf-frame-donor"></select></label>
      <label>来源技能<select id="pf-frame-donor-skill"></select></label>
      <label>来源帧<select id="pf-frame-donor-frame"></select></label>
      <button type="button" id="pf-frame-borrow">借到所选目标帧</button>
    </div>
    <img id="pf-frame-donor-view" hidden alt="所选来源帧" style="max-width:160px;max-height:140px">
    <p id="pf-frame-message" role="status"></p>
  `;
  const field = name => mount.querySelector('#pf-frame-' + name);
  const maxBytes = 32 * 1024 * 1024;
  let donorRequest = 0;
  let donorFrames = [];
  let donorProject = null;
  let donorAssets = {};

  function query() {
    const detail = {};
    document.dispatchEvent(new CustomEvent('mos-performance-frames-query', {detail}));
    return detail.state || {};
  }

  function current() {
    const state = query();
    if (!state.project || !state.skill) throw Error('请先读取目标外观和技能');
    return state;
  }

  function stillCurrent(state, frame = null) {
    const active = query();
    if (state.project !== active.project || state.skill.id !== active.skill?.id
        || (frame && frame.key !== active.frame?.key)) throw Error('目标选择已变化，请重新操作');
  }

  function report(message) {
    field('message').textContent = message;
  }

  function selection(appearance, skill) {
    const params = new URLSearchParams({appearance});
    if (skill != null) params.set('skill', skill);
    return params.toString();
  }

  function apply(state, scope, items) {
    const detail = {items: items.map(item => ({...item, scope, skill: state.skill.id}))};
    document.dispatchEvent(new CustomEvent('mos-performance-frames-apply', {detail}));
    if (!detail.applied) throw Error('编辑器没有收到修改，请重新读取目标技能');
  }

  function fileBase64(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(',')[1]);
      reader.onerror = () => reject(Error('无法读取 ' + file.name));
      reader.readAsDataURL(file);
    });
  }

  field('export').onclick = async () => {
    try {
      const state = current();
      const response = await fetch('api/performance/frames?' + selection(state.appearance, state.skill.id));
      if (!response.ok) throw Error((await response.json()).error || '无法导出原帧');
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = 'skill-frames.zip';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      report('已导出当前技能的原帧');
    } catch (error) {
      report(error.message);
    }
  };

  field('import').onclick = async () => {
    try {
      const state = current();
      const scope = document.getElementById('pf-scope').value;
      const files = [...field('batch').files];
      if (!files.length) throw Error('请选择修改后的 ZIP 或 PNG');
      if (files.reduce((total, file) => total + file.size, 0) > maxBytes) throw Error('载入素材超过 32 MiB');
      const body = {appearance: state.appearance, skill: state.skill.id};
      if (files.length === 1 && /\.zip$/i.test(files[0].name)) {
        body.data = await fileBase64(files[0]);
      } else {
        if (files.some(file => !/\.png$/i.test(file.name))
            || new Set(files.map(file => file.name)).size !== files.length) {
          throw Error('请选择一个 ZIP，或选择文件名互不重复的 PNG');
        }
        body.files = Object.fromEntries(await Promise.all(files.map(async file => [file.name, await fileBase64(file)])));
      }
      const {items} = await api('performance/frames-import', body);
      stillCurrent(state);
      if (items.length) apply(state, scope, items);
      report(items.length ? `已载入 ${items.length} 张有像素改动的帧` : '没有检测到像素改动');
    } catch (error) {
      report(error.message);
    }
  };

  function options(select, rows, placeholder) {
    select.replaceChildren(new Option(placeholder, ''), ...rows.map(row => new Option(row.label, row.value)));
  }

  function sourceImage(frame) {
    const skillId = field('donor-skill').value;
    const selected = donorProject?.edits?.findLast(edit =>
      edit.kind === 'frame' && edit.source === frame.key
      && (edit.scope === 'appearance' || String(edit.skill) === skillId));
    if (selected && donorAssets[selected.asset]) return 'data:image/png;base64,' + donorAssets[selected.asset];
    return 'api/performance/sprite/' + encodeURIComponent(frame.thumb);
  }

  function resetDonorFrames() {
    donorFrames = [];
    field('donor-view').hidden = true;
    field('donor-view').removeAttribute('src');
    options(field('donor-frame'), [], '选择来源帧');
  }

  field('donor-list').onclick = () => {
    try {
      const state = current();
      donorRequest++;
      options(field('donor'), (state.lookOptions || []).filter(row => row.value && row.value !== state.appearance),
        '选择来源外观');
      options(field('donor-skill'), [], '选择来源技能');
      resetDonorFrames();
      field('donor').focus();
    } catch (error) {
      report(error.message);
    }
  };

  field('donor').onchange = async () => {
    const request = ++donorRequest;
    const appearance = field('donor').value;
    donorProject = null;
    donorAssets = {};
    options(field('donor-skill'), [], '选择来源技能');
    resetDonorFrames();
    if (!appearance) return;
    try {
      const [scene, saved] = await Promise.all([api('performance/scene?' + selection(appearance)),
        api('performance/project?' + selection(appearance))]);
      if (request !== donorRequest) return;
      donorProject = saved.project;
      donorAssets = saved.assets || {};
      options(field('donor-skill'), scene.skills.map(item => ({value: item.id, label: item.label})), '选择来源技能');
      report(scene.skills.length ? '请选择来源技能和具体帧' : '此外观没有已读取的技能帧');
    } catch (error) {
      if (request === donorRequest) report(error.message);
    }
  };

  field('donor-skill').onchange = async () => {
    const request = ++donorRequest;
    const appearance = field('donor').value;
    const skill = field('donor-skill').value;
    resetDonorFrames();
    if (!skill) return;
    try {
      const scene = await api('performance/scene?' + selection(appearance, skill));
      if (request !== donorRequest) return;
      const frames = scene.skills.find(item => String(item.id) === skill)?.frames || [];
      donorFrames = [...new Map(frames.filter(frame => frame.key && frame.thumb)
        .map(frame => [frame.key, frame])).values()];
      options(field('donor-frame'), donorFrames.map((frame, index) => ({value: String(index),
        label: `${frame.name || '帧'} · ${frame.key}`})), '选择来源帧');
      report(donorFrames.length ? '请选择来源帧' : '此技能没有可用的来源帧');
    } catch (error) {
      if (request === donorRequest) report(error.message);
    }
  };

  function chosenDonor() {
    return field('donor-frame').value === '' ? null : donorFrames[Number(field('donor-frame').value)];
  }

  field('donor-frame').onchange = () => {
    const frame = chosenDonor();
    field('donor-view').hidden = !frame;
    if (frame) field('donor-view').src = sourceImage(frame);
  };

  async function decoded(url) {
    const image = new Image();
    image.src = url;
    await image.decode();
    return image;
  }

  field('borrow').onclick = async () => {
    try {
      const state = current();
      const donor = chosenDonor();
      const target = state.frame;
      if (!donor || !target?.key || !target.thumb) throw Error('请选择来源帧和可编辑的目标帧');
      const scope = document.getElementById('pf-scope').value;
      const [original, copied] = await Promise.all([decoded('api/performance/sprite/' + encodeURIComponent(target.thumb)),
        decoded(sourceImage(donor))]);
      stillCurrent(state, target);
      if (chosenDonor() !== donor) throw Error('来源选择已变化，请重新借帧');
      const canvas = document.createElement('canvas');
      canvas.width = original.naturalWidth;
      canvas.height = original.naturalHeight;
      const position = placement(donor, target, [copied.naturalWidth, copied.naturalHeight], [canvas.width, canvas.height]);
      canvas.getContext('2d').drawImage(copied, ...position);
      const uuid = crypto.randomUUID();
      const content = canvas.toDataURL('image/png').split(',')[1];
      apply(state, scope, [{source: target.key, asset: 'assets/borrowed-' + uuid + '.png', content}]);
      report('已借用所选帧，沿用目标帧的尺寸和轴心');
    } catch (error) {
      report(error.message);
    }
  };
})();
