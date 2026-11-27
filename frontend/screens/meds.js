/* My medicines: one card per medicine — the pill's colour and shape first, then the name.
   A "dabba" row shows morning / afternoon / night. Tap a card to hear it; "Listen" reads all with next/repeat. */
App.register('meds', {
  async render(root, epoch) {
    const { t, esc } = App;
    const data = await App.api(`/api/prescription?lang=${App.state.lang}`);
    const slots = App.state.config.slots;
    const slotLabels = App.state.S.slot_labels;
    root.innerHTML = `
      <h1>💊 <span>${esc(t('nav_meds'))}</span></h1>
      <div class="trust">✅ <span>${esc(t('pharmacist_checked'))}</span></div>
      ${App.btn({ label: t('listen_all'), icon: '🔊', cls: 'primary', attrs: 'id="listenAll"' })}
      <div id="navChoices" class="choices three"></div>
      <p class="note">👆 ${esc(t('tap_to_hear'))}</p>
      <div id="cards">${data.medicines.map((m, i) => card(m, i)).join('')}</div>`;

    function card(m, i) {
      const dabba = slots.map(s => `
        <div class="slot ${m.times.includes(s) ? 'on' : ''}">
          <span class="s-ico">${App.slotIcon(s)}</span>${esc(slotLabels[s].split(' ')[0])}
        </div>`).join('');
      const course = m.days_left != null
        ? `<span class="tag course">⏳ ${esc(t('days_left').replace('{n}', m.days_left))}</span>`
        : `<span class="tag">🔁 ${esc(t('every_day'))}</span>`;
      return `
        <button class="med-card" id="card-${i}" data-card="${i}" aria-label="${esc(m.look)}">
          <span class="speaker" aria-hidden="true">🔊</span>
          <div class="pill-box">${App.pill(m.pill)}</div>
          <div>
            <div class="look">${esc(m.look)}</div>
            <div class="name">${esc(m.name)} ${esc(m.strength)} · ${esc(m.purpose)}</div>
            <div class="dabba">${dabba}</div>
            <div class="tags">${App.foodTag(m.food)}${course}</div>
          </div>
        </button>`;
    }

    const highlight = i => root.querySelectorAll('.med-card').forEach((c, j) => {
      c.classList.toggle('active', j === i);
      if (j === i) c.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    Voice.prefetch([data.listen_intro, ...data.medicines.map(m => m.intro), data.listen_done], App.langCode());

    let reading = false;
    root.querySelectorAll('[data-card]').forEach(b => b.addEventListener('click', () => {
      if (reading) return;
      const i = +b.dataset.card;
      highlight(i);
      App.speak(data.medicines[i].intro);
    }));

    const navEl = root.querySelector('#navChoices');
    const listenBtn = root.querySelector('#listenAll');
    listenBtn.addEventListener('click', async () => {
      reading = true;
      listenBtn.disabled = true;
      await App.speak(data.listen_intro);
      let i = 0;
      while (i < data.medicines.length && App.alive(epoch)) {
        highlight(i);
        const r = await App.converse({
          prompt: data.medicines[i].intro, expect: 'navigation', el: navEl, layout: 'three',
          choices: [
            { intent: 'repeat', label: t('repeat'), icon: '🔁' },
            { intent: 'next', label: t('next'), icon: '⏭️', cls: 'primary' },
            { intent: 'stop', label: t('stop'), icon: '⏹️' },
          ],
        });
        if (r.intent === 'aborted' || r.intent === 'stop') break;
        if (r.intent === 'next') i++;
      }
      if (!App.alive(epoch)) return;
      navEl.innerHTML = '';
      highlight(-1);
      reading = false;
      listenBtn.disabled = false;
      if (i >= data.medicines.length) await App.speak(data.listen_done);
    });
  },
});
