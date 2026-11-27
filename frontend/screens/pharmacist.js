/* Pharmacist screen (stretch): speak one medicine line -> Sarvam fills a form -> pharmacist reviews every
   field, picks colour/shape/size, previews exactly what the patient will hear -> Confirm updates the patient.
   The model never decides: unsaid fields stay empty and Confirm stays disabled until they are chosen. */
App.register('pharmacist', {
  hideDock: true,
  hideNav: true,
  async render(root, epoch) {
    const { esc } = App;
    const [opt, cur] = await Promise.all([App.api('/api/pharmacist/options'), App.api('/api/pharmacist/medicines')]);
    const patientLang = App.state.lang || 'te';
    const LABEL = { name: 'Name', strength: 'Strength', form: 'Form', times: 'When', food: 'Food', duration_days: 'How long',
      purpose_key: 'For', colour: 'Colour', shape: 'Shape', size: 'Size' };
    let draft = blank();
    let aiFilled = new Set();
    function blank() {
      return { name: '', strength: '', form: null, times: [], dose_per_time: 1, food: null, duration_days: null,
        purpose_key: null, colour: null, shape: null, size: null };
    }

    root.innerHTML = `
      <div class="fam-top">${App.btn({ label: 'Back', icon: '←', cls: 'ghost small', attrs: 'id="back"' })}</div>
      <h1>🧑‍⚕️ <span>Pharmacist</span></h1>
      <p class="sub">Say one medicine line. Check every field. Confirm. The patient hears it in her own language.</p>

      <h2>📋 Current prescription</h2>
      <div id="list"></div>

      <h2>➕ Add a medicine</h2>
      <div id="voiceBox"></div>
      <div class="ph-form" id="form"></div>
      <div id="preview"></div>
      ${App.btn({ label: 'Confirm for patient', icon: '✅', cls: 'primary', attrs: 'id="confirm" disabled' })}
      <p class="note" id="missingNote"></p>
      <p style="text-align:center"><button class="linkish" id="reset">↺ Reset to sample prescription</button></p>`;
    root.querySelector('#back').addEventListener('click', () => (history.length > 1 ? history.back() : App.go('family')));

    // ---------------------------------------------------------------- current list
    function drawList(meds) {
      root.querySelector('#list').innerHTML = meds.map(m => `
        <div class="ph-med">
          <span class="pill-box sm">${App.pill(m.pill)}</span>
          <div class="ph-med-t"><b>${esc(m.name)} ${esc(m.strength || '')}</b>
            <small>${esc(m.look.en)} · ${m.times.map(App.slotIcon).join(' ')} · ${esc(m.food)} food${m.duration_days ? ' · ' + m.duration_days + ' days' : ''}</small></div>
          <button class="ph-x" data-del="${esc(m.id)}" aria-label="Remove ${esc(m.name)}">✕</button>
        </div>`).join('') || '<p class="note">No medicines yet.</p>';
      root.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', async () => {
        await App.api(`/api/pharmacist/medicine/${encodeURIComponent(b.dataset.del)}`, { method: 'DELETE' });
        App.toast('Removed ' + b.dataset.del);
        drawList((await App.api('/api/pharmacist/medicines')).medicines);
      }));
    }
    drawList(cur.medicines);

    // ---------------------------------------------------------------- voice / typed line
    const vb = root.querySelector('#voiceBox');
    if (opt.sarvam_enabled) {
      vb.innerHTML = `
        <div class="ph-voice">
          <button class="mic-btn ph-mic" id="phMic" aria-label="Speak the medicine line">🎤</button>
          <div><b>Tap and say</b><br><span class="note">“Amlodipine 5 mg, one at night after food”</span></div>
        </div>
        <div class="ph-type"><input id="line" placeholder="…or type the line" maxlength="300">
          <button class="btn teal small" id="fill">Fill</button></div>
        <p class="note" id="heard"></p>`;
      const parse = async text => {
        if (!text) { App.toast("Didn't catch that. Try again or type it."); return; }
        root.querySelector('#heard').textContent = '🗣️ ' + text;
        root.querySelector('#fill').disabled = true;
        try {
          const r = await App.api('/api/pharmacist/parse', { method: 'POST', body: { text } });
          draft = { ...blank(), ...r.draft };
          aiFilled = new Set(Object.keys(r.draft).filter(k => {
            const v = r.draft[k]; return v !== null && v !== '' && !(Array.isArray(v) && !v.length) && k !== 'dose_per_time';
          }));
          drawForm();
          App.toast(r.missing.length ? `Filled from voice. Please choose: ${r.missing.map(k => LABEL[k]).join(', ')}` : 'Filled from voice. Please check every field.', 5000);
        } catch (e) {
          App.toast(e.data && e.data.error === 'daily_cap' ? 'Daily voice limit reached: please use the form' : 'Voice parsing unavailable: please use the form', 5000);
        } finally { root.querySelector('#fill').disabled = false; }
      };
      const mic = root.querySelector('#phMic');
      mic.addEventListener('click', async () => {
        if (mic.classList.contains('on')) { Voice.stop(); return; }
        mic.classList.add('on');
        const text = await Voice.listen('en-IN', { autoLang: true });
        mic.classList.remove('on');
        if (App.alive(epoch)) parse(text);
      });
      root.querySelector('#fill').addEventListener('click', () => parse(root.querySelector('#line').value.trim()));
    } else {
      vb.innerHTML = `<div class="banner" style="margin:0 0 10px">ℹ️ Sarvam key not set: voice entry is off. Please fill the form.</div>`;
    }

    // ---------------------------------------------------------------- review form
    function chips(field, items, multi = false) {
      return `<div class="chips">${items.map(([v, label, extra = '']) => {
        const on = multi ? draft[field].includes(v) : draft[field] === v;
        return `<button class="chip-o ${on ? 'on' : ''}" data-f="${field}" data-v="${esc(v)}" ${multi ? 'data-multi="1"' : ''}>${extra}${esc(label)}</button>`;
      }).join('')}</div>`;
    }
    function row(field, inner) {
      const miss = opt.required.includes(field) && (Array.isArray(draft[field]) ? !draft[field].length : !draft[field]);
      return `<div class="ph-row ${miss ? 'need' : ''} ${aiFilled.has(field) ? 'ai' : ''}">
        <div class="ph-l">${LABEL[field]}${aiFilled.has(field) ? ' <span class="ai-tag">from voice</span>' : ''}${miss ? ' <span class="need-tag">choose</span>' : ''}</div>${inner}</div>`;
    }
    function drawForm() {
      const capsule = draft.form === 'capsule';
      const swatch = hex => `<span class="sw" style="background:${hex.length > 1 ? `linear-gradient(90deg,${hex[0]} 50%,${hex[1]} 50%)` : hex[0]}"></span>`;
      root.querySelector('#form').innerHTML = [
        row('name', `<input data-in="name" value="${esc(draft.name || '')}" placeholder="e.g. Amlodipine">`),
        row('strength', `<input data-in="strength" value="${esc(draft.strength || '')}" placeholder="e.g. 5 mg">`),
        row('form', chips('form', [['tablet', 'Tablet'], ['capsule', 'Capsule']])),
        row('times', chips('times', opt.slots.map(s => [s, { '08:00': '8 AM', '14:00': '2 PM', '20:00': '8 PM' }[s], App.slotIcon(s) + ' ']), true)),
        row('food', chips('food', [['before', 'Before food'], ['after', 'After food'], ['any', 'Any time']])),
        row('duration_days', chips('duration_days', [['', 'Ongoing'], ['3', '3 days'], ['5', '5 days'], ['7', '7 days'], ['10', '10 days'], ['14', '14 days']])),
        row('purpose_key', chips('purpose_key', Object.entries(opt.purposes))),
        row('colour', chips('colour', Object.entries(opt.colours).map(([k, c]) => [k, c.label, swatch(c.hex)]))),
        capsule ? '' : row('shape', chips('shape', opt.shapes.map(s => [s, s[0].toUpperCase() + s.slice(1)]))),
        capsule ? '' : row('size', chips('size', opt.sizes.map(s => [s, s[0].toUpperCase() + s.slice(1)]))),
      ].join('');
      // duration chip state uses strings
      root.querySelectorAll('[data-f="duration_days"]').forEach(b =>
        b.classList.toggle('on', String(draft.duration_days || '') === b.dataset.v));
      root.querySelectorAll('[data-f]').forEach(b => b.addEventListener('click', () => {
        const f = b.dataset.f, v = b.dataset.v;
        aiFilled.delete(f);
        if (b.dataset.multi) draft[f] = draft[f].includes(v) ? draft[f].filter(x => x !== v) : [...draft[f], v].sort();
        else if (f === 'duration_days') draft[f] = v ? +v : null;
        else draft[f] = v;
        if (f === 'form' && v === 'capsule') { draft.shape = 'capsule'; draft.size = draft.size || 'large'; }
        if (f === 'form' && v === 'tablet' && draft.shape === 'capsule') draft.shape = null;
        drawForm();
      }));
      root.querySelectorAll('[data-in]').forEach(i => i.addEventListener('change', () => {
        draft[i.dataset.in] = i.value.trim(); aiFilled.delete(i.dataset.in); drawForm();
      }));
      refresh();
    }

    // ---------------------------------------------------------------- preview + confirm
    const missingNow = () => opt.required.filter(k => (Array.isArray(draft[k]) ? !draft[k].length : !draft[k]));
    let previewSeq = 0;
    async function refresh() {
      const miss = missingNow();
      const btn = root.querySelector('#confirm');
      btn.disabled = miss.length > 0;
      root.querySelector('#missingNote').textContent = miss.length ? `Still to choose: ${miss.map(k => LABEL[k]).join(', ')}` : '';
      const pv = root.querySelector('#preview');
      if (miss.length) { pv.innerHTML = ''; return; }
      const seq = ++previewSeq;
      try {
        const m = await App.api('/api/pharmacist/preview', { method: 'POST', body: { draft, lang: patientLang } });
        if (seq !== previewSeq || !App.alive(epoch)) return;
        pv.innerHTML = `
          <div class="ph-preview">
            <div class="ph-l">What the patient will hear (${esc(App.state.config.languages.find(l => l.id === patientLang).name)})</div>
            <div class="ph-prev-row"><span class="pill-box sm">${App.pill(m.pill)}</span><b>${esc(m.look)}</b></div>
            <p>${esc(m.intro)}</p>
            ${App.btn({ label: 'Hear it', icon: '🔊', cls: 'ghost small', attrs: 'id="hear"' })}
          </div>`;
        pv.querySelector('#hear').addEventListener('click', () => App.speak(m.intro, patientLang));
      } catch (e) { pv.innerHTML = ''; }
    }
    root.querySelector('#confirm').addEventListener('click', async () => {
      const r = await App.api('/api/pharmacist/confirm', { method: 'POST', body: { draft } });
      App.ting();
      App.toast(`✅ ${r.medicine.name} saved. The patient's medicines are updated.`, 4500);
      draft = blank(); aiFilled = new Set(); drawForm();
      const line = root.querySelector('#line'); if (line) line.value = '';
      drawList((await App.api('/api/pharmacist/medicines')).medicines);
    });
    root.querySelector('#reset').addEventListener('click', async () => {
      await App.api('/api/demo/reset', { method: 'POST' });
      App.toast('↺ Sample prescription restored');
      drawList((await App.api('/api/pharmacist/medicines')).medicines);
    });
    drawForm();
  },
});
