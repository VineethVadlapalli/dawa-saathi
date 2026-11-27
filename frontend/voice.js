/* Voice layer. Phase 3: browser Web Speech API (speechSynthesis + SpeechRecognition).
   Every function resolves (never throws), so screens can always fall back to tap buttons. */
const Voice = (() => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const synth = window.speechSynthesis;
  const SILENCE_MS = 6000;      // no speech within 6 s -> give up this turn
  const MAX_UTTERANCE_MS = 15000;
  let voices = [];
  let current = null;           // { cancel() } for whatever is speaking/listening now
  let onState = () => {};

  function loadVoices() { voices = synth ? synth.getVoices() : []; }
  if (synth) { loadVoices(); synth.addEventListener?.('voiceschanged', loadVoices); }

  function voiceFor(code) {
    const want = code.toLowerCase();
    const base = want.split('-')[0];
    const norm = v => v.lang.replace('_', '-').toLowerCase();
    return voices.find(v => norm(v) === want && /google|natural|online/i.test(v.name)) ||
           voices.find(v => norm(v) === want) ||
           voices.find(v => norm(v).startsWith(base + '-'));
  }

  function setState(s) { try { onState(s); } catch (e) { /* ui only */ } }

  function stop() {
    const c = current; current = null;
    if (c) c.cancel();
    if (synth) synth.cancel();
    setState('idle');
  }

  /* Unlock audio on the first tap (browsers block speech before a user gesture). */
  function unlock() {
    if (!synth) return;
    const u = new SpeechSynthesisUtterance(' ');
    u.volume = 0;
    synth.speak(u);
  }

  function speakBrowser(text, code) {
    return new Promise(resolve => {
      if (!synth) return resolve({ spoken: false, reason: 'no_tts' });
      const v = voiceFor(code);
      if (!v) return resolve({ spoken: false, reason: 'no_voice' });
      synth.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.voice = v; u.lang = v.lang; u.rate = 0.9;
      let done = false;
      const finish = r => { if (done) return; done = true; clearTimeout(guard); setState('idle'); resolve(r); };
      // Chrome sometimes never fires onend: guard with a length-based timeout.
      const guard = setTimeout(() => finish({ spoken: true }), 4000 + text.length * 110);
      u.onend = () => finish({ spoken: true });
      u.onerror = () => finish({ spoken: false, reason: 'error' });
      current = { cancel: () => { synth.cancel(); finish({ spoken: false, reason: 'cancelled' }); } };
      setState('speaking');
      synth.speak(u);
    });
  }

  /* One turn of listening. Resolves with the transcript, or null on silence/error. */
  function listenBrowser(code, { timeoutMs = SILENCE_MS } = {}) {
    return new Promise(resolve => {
      if (!SR) return resolve(null);
      const rec = new SR();
      rec.lang = code; rec.interimResults = false; rec.maxAlternatives = 1; rec.continuous = false;
      let text = null, done = false;
      const finish = () => {
        if (done) return; done = true; clearTimeout(timer);
        try { rec.abort(); } catch (e) { /* already stopped */ }
        setState('idle'); resolve(text && text.trim() ? text.trim() : null);
      };
      let timer = setTimeout(finish, timeoutMs);
      rec.onspeechstart = () => { clearTimeout(timer); timer = setTimeout(finish, MAX_UTTERANCE_MS); };
      rec.onresult = e => { text = e.results[0][0].transcript; finish(); };
      rec.onerror = finish;
      rec.onend = finish;
      current = { cancel: finish };
      setState('listening');
      try { rec.start(); } catch (e) { finish(); }
    });
  }

  /* Hold-to-talk: start now, call .stop() when the finger lifts. */
  function holdBrowser(code) {
    if (!SR) return { stop: async () => null, cancel() {} };
    const rec = new SR();
    rec.lang = code; rec.interimResults = true; rec.continuous = true;
    let finalText = '', interim = '', ended = false, endResolve;
    const endP = new Promise(r => { endResolve = r; });
    rec.onresult = e => {
      interim = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) finalText += e.results[i][0].transcript + ' ';
        else interim += e.results[i][0].transcript;
      }
    };
    rec.onend = () => { ended = true; setState('idle'); endResolve(); };
    rec.onerror = () => { ended = true; setState('idle'); endResolve(); };
    setState('listening');
    try { rec.start(); } catch (e) { ended = true; endResolve(); }
    const ctl = {
      async stop() {
        if (!ended) { try { rec.stop(); } catch (e) { /* noop */ } }
        await Promise.race([endP, new Promise(r => setTimeout(r, 2500))]);
        const t = (finalText + interim).trim();
        return t || null;
      },
      cancel() { try { rec.abort(); } catch (e) { /* noop */ } },
    };
    current = { cancel: () => ctl.cancel() };
    return ctl;
  }

  return {
    get mode() { return 'browser'; },
    canListen: () => !!SR,
    hasVoice: code => !!voiceFor(code),
    speak: speakBrowser,
    listen: listenBrowser,
    hold: holdBrowser,
    stop,
    unlock,
    onState(fn) { onState = fn; },
  };
})();
