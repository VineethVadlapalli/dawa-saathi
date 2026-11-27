/* Start: one big tap. Browsers only allow speech + microphone after a user gesture. */
App.register('start', {
  async render(root) {
    root.innerHTML = `
      <section class="start">
        <div class="logo" aria-hidden="true">💊🤝</div>
        <p class="brand">Dawa Saathi</p>
        <p class="brand-sub">దవా సాథీ · दवा साथी · ದವಾ ಸಾಥಿ</p>
        ${App.btn({ label: 'నొక్కండి · दबाइए · Tap · ಒತ್ತಿ', icon: '▶️', cls: 'primary', attrs: 'id="startBtn"' })}
        <p class="langs-hint">🔊 Your medicines, in your language</p>
      </section>`;
    root.querySelector('#startBtn').addEventListener('click', () => {
      Voice.unlock();
      App.state.started = true;
      const target = App.state.pending && App.screens[App.state.pending] && App.state.pending !== 'start'
        ? App.state.pending : 'meds';
      App.go(App.state.lang ? target : 'language');
    });
  },
});
