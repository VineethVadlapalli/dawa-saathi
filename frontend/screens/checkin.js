/* Dose check-in: pick a simulated time, hear the reminder, answer yes/no by voice (or tap),
   confirm before logging. "No" at the confirm step flips the answer (self-correction). */
App.register('checkin', {
  async render(root, epoch) {
    const { t, esc } = App;
    const S = App.state.S;
    root.innerHTML = `
      <h1>⏰ <span>${esc(t('nav_checkin'))}</span></h1>
      <p class="sub">${esc(t('pretend_time'))}</p>
      <div class="time-grid" id="times">
        ${App.state.config.slots.map(s => `
          <button class="btn time-btn" data-slot="${s}"><span class="ico">${App.slotIcon(s)}</span>
          <span>${esc(S.slot_labels[s])}</span></button>`).join('')}
      </div>
      <div id="flow"></div>
      <p style="text-align:center;margin-top:22px"><a class="linkish" href="#phone">📟 ${esc(t('basic_phone'))}</a></p>`;
    const flow = root.querySelector('#flow');
    root.querySelectorAll('[data-slot]').forEach(b => b.addEventListener('click', () => {
      root.querySelectorAll('[data-slot]').forEach(x => x.classList.toggle('selected', x === b));
      run(b.dataset.slot);
    }));

    async function run(slot) {
      const myEpoch = ++App.state.epoch;   // a new run cancels any earlier one on this screen
      Voice.stop();
      flow.innerHTML = '<div class="loading"><span class="spinner"></span></div>';
      const data = await App.api(`/api/schedule/now?time=${slot}&lang=${App.state.lang}`);
      if (!App.alive(myEpoch)) return;
      if (!data.doses.length) {
        flow.innerHTML = `<div class="result ok">🙂 ${esc(t('no_doses'))}</div>`;
        return App.speak(data.text);
      }
      const statusIcon = s => (s === 'taken' ? '✅' : s === 'missed' ? '⏳' : '');
      flow.innerHTML = `
        <div class="dose-list">${data.doses.map(d => `
          <div class="dose"><div class="pill-box sm">${App.pill(d.pill)}</div>
          <div>${esc(d.label)}</div><span class="st" data-st="${d.id}">${statusIcon(data.statuses[d.id])}</span></div>`).join('')}
        </div>
        <div id="answer"></div>
        <div id="result"></div>`;
      const el = flow.querySelector('#answer');
      const yesNo = [
        { intent: 'yes', label: t('yes'), icon: '✓', cls: 'yes' },
        { intent: 'no', label: t('no'), icon: '✕', cls: 'no' },
      ];

      // 1) ask
      let r = await App.converse({ prompt: data.text, expect: 'yes_no', choices: yesNo, el, layout: 'two' });
      while (r.intent === 'repeat') r = await App.converse({ prompt: data.text, expect: 'yes_no', choices: yesNo, el, layout: 'two' });
      if (!App.alive(myEpoch) || r.intent === 'aborted') return;
      let status = r.intent === 'yes' ? 'taken' : 'missed';

      // 2) confirm; "no" flips the answer, up to 3 rounds
      if (r.via === 'voice') {
        for (let round = 0; round < 3; round++) {
          const c = await App.converse({
            prompt: data.followups[status === 'taken' ? 'confirm_taken' : 'confirm_missed'],
            expect: 'yes_no', choices: yesNo, el, layout: 'two',
          });
          if (!App.alive(myEpoch) || c.intent === 'aborted') return;
          if (c.intent === 'yes') break;
          if (c.intent === 'no') status = status === 'taken' ? 'missed' : 'taken';
        }
      }

      // 3) log
      el.innerHTML = '';
      el.className = '';
      const log = await App.api(`/api/dose-log?lang=${App.state.lang}`, {
        method: 'POST', body: { medicine_ids: data.doses.map(d => d.id), status, time: slot },
      });
      if (!App.alive(myEpoch)) return;
      flow.querySelectorAll('[data-st]').forEach(x => { x.textContent = statusIcon(status); });
      const res = flow.querySelector('#result');
      if (status === 'taken') {
        res.innerHTML = `<div class="result ok"><span class="big">✅</span> ${esc(data.followups.logged_taken)}</div>`;
        App.ting();
        await App.speak(data.followups.logged_taken);
      } else {
        res.innerHTML = `
          <div class="result bad"><span class="big">⏳</span> ${esc(data.followups.logged_missed)}</div>
          ${log.alerts.length ? `<p class="note">👪 ${esc(t('family_notified'))}</p>` : ''}
          <div style="height:12px"></div>
          ${App.btn({ label: t('ask_again_now'), icon: '🔁', cls: 'teal', attrs: 'id="again"' })}`;
        res.querySelector('#again').addEventListener('click', () => run(slot));
        await App.speak(data.followups.logged_missed);
      }
    }
  },
});
