/* My medicines: one card per medicine, colour/shape first. "Listen" reads them one by one;
   say "next" / "repeat" / "stop" (or tap). Each card has its own replay button. */
App.register('meds', {
  async render(root, epoch) {
    const { t, esc } = App;
    const data = await App.api(`/api/prescription?lang=${App.state.lang}`);
    root.innerHTML = `
      <h1>💊 <span>${esc(t('nav_meds'))}</span></h1>
      ${App.btn({ label: t('listen_all'), icon: '🔊', cls: 'primary', attrs: 'id="listenAll"' })}
      <div id="navChoices" class="choices three" hidden></div>
      <div style="height:14px"></div>
      <div id="cards">${data.medicines.map((m, i) => card(m, i)).join('')}</div>
      <p class="note">✅ ${esc(data.confirmed_by)}</p>`;

    function card(m, i) {
      const times = m.times.map((s, j) => `<span class="tag">${App.slotIcon(s)} ${esc(m.time_labels[j])}</span>`).join('');
      const course = m.days_left != null
        ? `<span class="tag course">⏳ ${esc(t('days_left').replace('{n}', m.days_left))}</span>`
        : `<span class="tag">🔁 ${esc(t('every_day'))}</span>`;
      return `
        <article class="med-card" id="card-${i}">
          <div class="pill-box">${App.pill(m.pill)}</div>
          <div>
            <div class="look">${esc(m.look)}</div>
            <div class="name">${esc(m.name)} ${esc(m.strength)} · ${esc(m.purpose)}</div>
            <div class="tags">${times}${App.foodTag(m.food)}${course}</div>
          </div>
          ${App.btn({ label: t('repeat'), icon: '🔊', cls: 'ghost small replay', attrs: `data-replay="${i}"` })}
        </article>`;
    }

    const highlight = i => root.querySelectorAll('.med-card').forEach((c, j) => {
      c.classList.toggle('active', j === i);
      if (j === i) c.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });

    root.querySelectorAll('[data-replay]').forEach(b => b.addEventListener('click', () => {
      const i = +b.dataset.replay;
      highlight(i);
      App.speak(data.medicines[i].intro);
    }));

    const navEl = root.querySelector('#navChoices');
    const listenBtn = root.querySelector('#listenAll');
    listenBtn.addEventListener('click', async () => {
      listenBtn.disabled = true;
      navEl.hidden = false;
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
      navEl.hidden = true;
      highlight(-1);
      listenBtn.disabled = false;
      if (i >= data.medicines.length) await App.speak(data.listen_done);
    });
  },
});
