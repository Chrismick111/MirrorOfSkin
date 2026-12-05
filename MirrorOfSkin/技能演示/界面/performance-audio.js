/* Audio buffers are owned by one selected skill and released on every switch. */
window.performanceAudio = (() => {
  let generation = 0;
  let entries = [];
  let timeline = [];
  let muted = false;
  let volume = 0.8;
  const status = () => document.getElementById('pf-audio-status');
  function clear() {
    generation++;
    for (const entry of entries) {
      entry.audio.pause();
      entry.audio.removeAttribute('src');
      entry.audio.load();
      URL.revokeObjectURL(entry.url);
    }
    entries = [];
    timeline = [];
  }
  function pause() { for (const entry of entries) entry.audio.pause(); }
  function sync(time, playing, speed = 1) {
    for (const entry of entries) {
      const audio = entry.audio;
      const event = timeline[entry.index];
      if (!event || event.previewSkipped || event.audioGuid !== entry.guid) { audio.pause(); continue; }
      const offset = time - Number(event.time);
      const active = playing && offset >= 0 && Number.isFinite(audio.duration) && offset < audio.duration;
      audio.volume = muted ? 0 : volume;
      audio.playbackRate = Math.max(0.25, Math.min(4, speed));
      if (!active) { audio.pause(); continue; }
      if (audio.paused || Math.abs(audio.currentTime - offset) > 0.2) audio.currentTime = offset;
      if (audio.paused) audio.play().catch(() => { status().textContent = '浏览器阻止声音播放，请再次点击播放。'; });
    }
  }
  function setTimeline(events) {
    timeline = events.filter(e => e.track === 'voice' || e.track === 'sound');
  }
  async function load(events) {
    clear();
    const current = generation;
    setTimeline(events);
    const sounds = timeline;
    let failed = 0;
    status().textContent = `读取声音 0/${sounds.length}…`;
    for (let i = 0; i < sounds.length; i++) {
      const event = sounds[i];
      if (current !== generation) return;
      try {
        if (!event.audioGuid) throw Error('缺少 GUID');
        const query = new URLSearchParams({guid: event.audioGuid, track: event.track});
        const response = await fetch('api/performance/audio?' + query);
        if (!response.ok) throw Error('无法解码');
        const blob = await response.blob();
        if (current !== generation) return;
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        audio.preload = 'auto';
        entries.push({audio, url, index:i, guid:event.audioGuid});
      } catch (_) { failed++; }
      if (current !== generation) return;
      status().textContent = `读取声音 ${i + 1}/${sounds.length}；未能读取 ${failed} 项`;
    }
    if (!sounds.length) status().textContent = '此技能没有已识别的语音或音效事件。';
  }
  document.getElementById('pf-volume').oninput = event => { volume = Number(event.target.value); for (const entry of entries) entry.audio.volume = muted ? 0 : volume; };
  document.getElementById('pf-mute').onchange = event => { muted = event.target.checked; for (const entry of entries) entry.audio.volume = muted ? 0 : volume; };
  return {load, clear, pause, sync, setTimeline};
})();
