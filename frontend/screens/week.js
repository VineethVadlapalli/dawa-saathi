/* My week: 7 dots (green = all taken, orange = some missed, grey = no record yet). */
App.register('week', {
  async render(root) {
    const { t, esc } = App;
    const w = await App.api(`/api/week?lang=${App.state.lang}`);
    let fmt;
    try { fmt = new Intl.DateTimeFormat(App.langCode(), { weekday: 'short' }); } catch (e) { fmt = null; }
    const dayName = d => (fmt ? fmt.format(new Date(d.day + 'T12:00:00')) : d.day.slice(5));
    const sym = { all: '✓', missed: '!', none: '', today: '' };
    root.innerHTML = `
      <h1>📅 <span>${esc(t('nav_week'))}</span></h1>
      <div class="week-dots">${w.days.map(d => `
        <div title="${d.taken}/${d.expected}">
          <div class="dot ${d.status}">${sym[d.status]}</div>
          <div class="dot-label">${esc(d.is_today ? t('today') : dayName(d))}</div>
        </div>`).join('')}</div>
      <div class="legend">
        <span style="--c:var(--ok)">✓ ${esc(t('taken'))}</span>
        <span style="--c:var(--warn)">! ${esc(t('missed'))}</span>
        <span style="--c:var(--grey)">${esc(t('pending'))}</span>
      </div>
      <p class="week-count">${w.taken} / ${w.total}<small>💊 ${esc(t('taken'))}</small></p>
      <div style="height:16px"></div>
      ${App.btn({ label: t('hear_summary'), icon: '🔊', cls: 'primary', attrs: 'id="hear"' })}`;
    root.querySelector('#hear').addEventListener('click', () => App.speak(w.text));
    App.speak(w.text);   // say it on open: she doesn't have to find the button
  },
});
