/* Ask a question: hold-to-talk mic (a quick tap also works: tap to start, tap to stop).
   Shows "You said", then speaks an answer built only from the prescription.
   If two medicines could match, it asks which one instead of guessing. */
App.register('ask', {
  async render(root, epoch) {
    const { t, esc } = App;
    root.innerHTML = `
      <h1>🎤 <span>${esc(t('nav_ask'))}</span></h1>
      <div class="mic-wrap">
        <button class="mic-btn" id="mic" aria-label="${esc(t('hold_to_talk'))}">🎤</button>
        <div class="mic-label" id="micLabel">${esc(t('hold_to_talk'))}</div>
      </div>
      <div id="answer"></div>
      <div id="clarify"></div>
      <h2>💡 ${esc(t('try_saying'))}</h2>
      <div class="examples">${App.state.S.examples.map(x =>
        App.btn({ label: x, icon: '💬', cls: 'example', attrs: `data-ex="${esc(x)}"` })).join('')}</div>`;

    const mic = root.querySelector('#mic');
    const answerEl = root.querySelector('#answer');
    const clarifyEl = root.querySelector('#clarify');
    let last = '';
    let busy = false;

    async function handle(text) {
      if (busy) return;
      busy = true;
      clarifyEl.innerHTML = '';
      try {
        if (!text) { await App.speak(App.phrase('not_caught')); return; }
        App.setHeard(text);
        answerEl.innerHTML = `<div class="loading"><span class="spinner"></span> ${esc(t('thinking'))}</div>`;
        const u = await App.understand(text, 'question');
        if (!App.alive(epoch)) return;
        if (u.intent === 'repeat' && last) { show(last); return App.speak(last); }
        if (u.intent === 'unclear' || u.intent === 'empty') {
          answerEl.innerHTML = '';
          return App.speak(App.phrase(u.intent === 'empty' ? 'not_caught' : 'unclear'));
        }
        let a = await App.api('/api/answer', { method: 'POST', body: {
          intent: u.intent, lang: App.state.lang, medicine_id: u.medicine_id, candidates: u.candidates, slot: u.slot } });
        if (a.clarify) {
          show(a.text);
          const choices = a.options.map(m => ({ intent: 'med:' + m.id, label: m.look, icon: App.pill(m.pill) }));
          const c = await App.converse({
            prompt: a.text, expect: 'choose_medicine', context: { candidates: a.clarify }, el: clarifyEl, choices,
            map: r => (r.medicine_id ? 'med:' + r.medicine_id : r.intent),
          });
          if (!App.alive(epoch) || c.intent === 'aborted') return;
          clarifyEl.innerHTML = '';
          a = await App.api('/api/answer', { method: 'POST', body: {
            intent: u.intent, lang: App.state.lang, medicine_id: c.intent.slice(4) } });
        }
        last = a.text;
        show(a.text);
        await App.speak(a.text);
      } finally {
        busy = false;
      }
    }
    function show(text) { answerEl.innerHTML = `<div class="answer-card">💬 ${esc(text)}</div>`; }

    // hold-to-talk, with tap-to-toggle for shaky hands
    let ctl = null, downAt = 0, toggled = false, autoStop;
    const startRec = () => {
      Voice.stop();
      ctl = Voice.hold(App.langCode());
      mic.classList.add('on');
      root.querySelector('#micLabel').textContent = t('listening');
    };
    const stopRec = async () => {
      if (!ctl) return;
      clearTimeout(autoStop);
      const c = ctl; ctl = null; toggled = false;
      mic.classList.remove('on');
      root.querySelector('#micLabel').textContent = t('hold_to_talk');
      const text = await c.stop();
      if (App.alive(epoch)) handle(text);
    };
    mic.addEventListener('pointerdown', e => {
      e.preventDefault();
      if (!Voice.canListen()) { App.toast(t('no_mic')); return; }
      if (toggled) { stopRec(); return; }
      downAt = Date.now();
      startRec();
    });
    mic.addEventListener('pointerup', () => {
      if (!ctl) return;
      if (Date.now() - downAt < 350) {          // quick tap -> toggle mode
        toggled = true;
        autoStop = setTimeout(stopRec, 10000);
        return;
      }
      stopRec();
    });
    mic.addEventListener('pointerleave', () => { if (ctl && !toggled) stopRec(); });
    mic.addEventListener('contextmenu', e => e.preventDefault());

    root.querySelectorAll('[data-ex]').forEach(b => b.addEventListener('click', () => handle(b.dataset.ex)));
  },
});
