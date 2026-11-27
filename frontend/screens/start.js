/* Start: Saathi's face and one big round button. One tap unlocks speech + microphone in every browser. */
App.register('start', {
  async render(root) {
    const avatar = document.querySelector('#dock .avatar').outerHTML;
    root.innerHTML = `
      <section class="start">
        ${avatar}
        <p class="brand">Dawa Saathi</p>
        <p class="brand-sub">దవా సాథీ · दवा साथी · ದವಾ ಸಾಥಿ</p>
        <button class="start-btn" id="startBtn" aria-label="Start">👆</button>
        <p class="start-hint">నొక్కండి · दबाइए · Tap · ಒತ್ತಿ</p>
        <p class="start-langs">🔊 Your medicines, in your language</p>
      </section>`;
    root.querySelector('#startBtn').addEventListener('click', () => {
      Voice.unlock();
      App.chime();
      App.state.started = true;
      const target = App.state.pending && App.screens[App.state.pending] && App.state.pending !== 'start'
        ? App.state.pending : 'meds';
      App.go(App.state.lang ? target : 'language');
    });
  },
});
