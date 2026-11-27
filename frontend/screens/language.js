/* Choose language: big buttons in their own script. Speaks the prompt in every language,
   then listens; saying "Telugu" / "తెలుగు" / "हिंदी" selects it. Tapping always works. */
App.register('language', {
  async render(root, epoch) {
    const langs = App.state.config.languages;
    root.innerHTML = `
      <h1>🌐 <span>భాష · भाषा · Language · ಭಾಷೆ</span></h1>
      <div class="lang-grid" id="langGrid"></div>
      <div id="tapHint" class="tap-only-hint" hidden>👆</div>`;
    const grid = root.querySelector('#langGrid');
    grid.innerHTML = langs.map(l => `
      <button class="btn lang-btn ${l.id === App.state.lang ? 'selected' : ''}" data-lang="${l.id}">
        <span class="native">${App.esc(l.name)}</span><span class="english">${App.esc(l.english)}</span>
      </button>`).join('');

    let chosen = null;
    const pick = async lang => {
      if (chosen) return;
      chosen = lang;
      Voice.stop();
      grid.querySelectorAll('button').forEach(b => b.classList.toggle('selected', b.dataset.lang === lang));
      await App.setLang(lang);
      await App.speak(App.phrase('welcome'));
      if (App.state.screen === 'language') App.go('meds');
    };
    grid.querySelectorAll('button').forEach(b => b.addEventListener('click', () => pick(b.dataset.lang)));

    // Speak "Say or tap your language" in each language.
    for (const l of langs) {
      if (chosen || !App.alive(epoch)) return;
      const s = App.state.all[l.id];
      if (s) await App.speak(s.phrases.say_language, l.id);
    }
    // Listen (twice at most) for a language name.
    for (let tries = 0; tries < 2 && !chosen && App.alive(epoch) && Voice.canListen(); tries++) {
      const r = await App.listenAndUnderstand('language', {}, App.state.lang || 'en');
      if (chosen || !App.alive(epoch)) return;
      if (r.intent === 'choose_language' && r.value) return pick(r.value);
      if (tries === 0) await App.speak('Sorry, please say it again, or tap. · మళ్ళీ చెప్పండి. · फिर से बोलिए.', 'en');
    }
    if (!chosen && App.alive(epoch)) root.querySelector('#tapHint').hidden = false;
  },
});
