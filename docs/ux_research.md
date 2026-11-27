# Dawa Saathi: UX research and design recommendations

Desk research and a review of the current UI (frontend code plus the `te-*.png` screenshots), done 2026-11-27 for the hackathon build.
Primary user: "Lakshmamma", 68, Tirupati, speaks Telugu, reads very little, has never typed on a phone. Usually a family member hands her the phone the first time.

---

## 1. What the evidence says (short version)

| Theme | Finding | Source |
|---|---|---|
| Text-free UI | Low-literate users in Bangalore strongly preferred text-free designs (semi-abstract graphics plus voice feedback) to text UIs. Numbers are fine and help. Make help **consistent and always available**. | Medhi, Sagar & Toyama, *Text-Free UIs for Illiterate and Semiliterate Users*, ITID 2007 ([PDF](https://courses.cs.washington.edu/courses/cse490c/18au/readings/medhi-2007.pdf)) |
| Voice vs. text vs. menus | Text UIs were unusable for first-time low-literacy users. Spoken dialogue did better, and a live human did best. Deep menu hierarchies and scrolling caused failures. **Flat, one-thing-per-screen** works. | Medhi et al., *Designing Mobile Interfaces for Novice and Low-Literacy Users*, ACM TOCHI 2011 ([MSR](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/ToCHI2711_Medhi.pdf)) |
| Graphics style | Photorealistic or semi-abstract drawings beat abstract icons. Hand-drawn cartoons were understood better than stylised icons. | Medhi 2007; Medhi et al. CHI 2009 low-literacy study ([PDF](https://www.dgp.toronto.edu/public_user/ravin/papers/chi2009_literacy.pdf)) |
| Pictograms for medicine | Pictograms alone are often misread by low-literacy patients. **Pictogram + spoken instruction** gave the best comprehension. Culturally local pictograms beat generic USP ones. | Dowse & Ehlers (USP vs. local pictograms, South Africa); Kheir et al., cited in Wolpin et al. ([PMC4930855](https://pmc.ncbi.nlm.nih.gov/articles/PMC4930855)); Dehradun pictogram pilot ([PMC3122047](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3122047/)) |
| Voice-first for new internet users | Split long speech into short sentences. Allow pauses and language-mixing. Make voice entry a **big, one-tap** target. New users **blame themselves** after misrecognition and give up, so fail gracefully. Some feel embarrassed speaking to a phone. | Google Next Billion Users, *Voice Playbook* (2021) ([blog.google](https://blog.google/technology/next-billion-users/voice-users-playbook/)) |
| Voice forums in rural India | Avaaj Otalo (Gujarat farmers) and CGNet Swara / Gram Vaani show that people with low literacy adopt voice systems readily when the content is local and in their own dialect. In the CHI 2009 comparison, **touch-tone/button input was more accurate than speech** for novices, though users liked speech. **Always keep a button fallback.** | Patel et al. CHI 2009 ([PDF](https://hci.stanford.edu/publications/2009/chi2009_patel.pdf)); Patel et al. CHI 2010 ([PDF](https://collablab.northwestern.edu/CollabolabDistro/nucmc/PatelEtAl-AvaajOtalo-VoiceForumForSmallFarmers-2010.pdf)) |
| Adherence by "one simple action" | 99DOTS (TB, India) logs a dose with a single free call. Where it failed, the cause was **engagement**, not technology. Caregivers and health workers calling patients is a core part of the system. | Thomas et al., 99DOTS accuracy study ([PMC7713673](https://pmc.ncbi.nlm.nih.gov/articles/PMC7713673)); MSR 99DOTS ICTD paper ([PDF](https://microsoft.com/en-us/research/uploads/prod/2019/02/99DOTS-ICTD.pdf)) |
| Older adults | Seniors are ~43% slower and fail more tasks. They need large targets, clear visited/current state, no time pressure, forgiving errors, and **one primary action per screen**. | NN/g, *UX Design for Seniors* report and articles ([nngroup](https://www.nngroup.com/articles/usability-seniors-improvements/)) |
| Speech rate | For illiterate and semi-literate users, slower synthetic speech improved comprehension. | CityU thesis, *Designing a VUI for Illiterate and Semiliterate Users* ([link](https://scholars.cityu.edu.hk/en/studentTheses/designing-a-voice-user-interface-for-illiterate-and-semiliterate-/)) |
| Turn-taking cues | Short feedback tones marking turn boundaries made users fall into the system's rhythm, with fewer errors and faster tasks. Earcons must suit the culture, since harsh beeps can alarm. | IIT Guwahati thesis on VUI turn-taking ([PDF](https://gyan.iitg.ac.in/bitstreams/f6a2c678-a1f2-4c25-bd91-e94218664034/download)); NWU IVR earcon study ([PDF](https://repository.nwu.ac.za/bitstreams/3d807027-6a87-4a03-a5b7-9d2fb9ae638a/download)) |
| WCAG for older adults | 1.4.3 contrast 4.5:1 (we target 7:1 AAA for body). 2.5.8 target size min 24px (we use 64px+). 1.4.1: never use colour alone. 2.2.1: no hard timeouts. 2.3.3 / `prefers-reduced-motion`. | W3C WCAG 2.2; W3C WAI *Older Users and Web Accessibility* |

Expert synthesis (not single-study claims):
- **Respectful address matters.** Telugu elders expect *"Ammagaru"* or *"Amma"*; Hindi *"Amma ji / Mataji"*; Kannada *"Amma(avare)"*. Using the respectful plural verb form (వేసుకోండి, not వేసుకో) signals that the app respects her rather than commands her.
- **Family is part of the system.** In Indian elder care the son, daughter-in-law or grandchild sets up the phone, and the pharmacist is a trusted authority. Showing *who* stands behind the information ("Pharmacist Ravi checked this, 12 Nov") is the strongest trust cue available.
- **The physical strip is the ground truth.** Elders identify pills by colour, shape, size and strip/box colour, not by name. Our drawn pills are the right instinct. Make them bigger and add the strip colour.

---

## 2. What I saw in the current UI (issues ranked by severity)

1. **The speech caption covers the answer buttons.** In `te-4-checkin-ask.png` the dark `.caption` (sticky at `bottom: 76px`) sits on top of the ✓/✗ buttons right when she has to answer. This is the most important moment in the app.
2. **"Is it listening or speaking?" is unclear.** Listening is shown only as a small pink `#micState` strip inside the talk bar, which is also partly hidden behind content. There is no sound cue and no change to the whole screen. A first-time user cannot tell when to talk.
3. **Developer chrome is shown to the patient.** "🔈 Browser voice" chip and the "⚠️ Sarvam key not set…" banner take the top 20% of every screen, in English, with a warning icon. A warning triangle reads as "something is wrong with my medicine".
4. **The Start button label is 4 scripts joined with dots** (`నొక్కండి · दबाइए · Tap · ಒತ್ತಿ`). It wraps awkwardly and is text-heavy for someone who cannot read. ▶️ is a media icon, not a "begin" cue.
5. **Red ✗ "No" button.** Red means danger or wrong. Saying "No, I didn't take it" should feel safe, not like a failure, or people will tap ✓ to avoid the red.
6. **Medicine card density.** Each card has a muted Latin drug name, 3–5 pill-shaped tags in a column, and a full-width "Replay" button. There are 3 "Replay" buttons plus a top "Listen" button. The pill drawing (34–68px) is small next to the text.
7. **Hold-to-talk on Ask.** Holding is hard to discover and hard with tremor. A tap toggle exists, but the label still says "hold".
8. **Bottom tab labels at 14px** in Telugu are hard to read at 68. Four tabs is fine.
9. **Week screen:** the "!" for missed days is good (not colour alone). The 25/30 number is meaningless to her without a picture. Nothing is spoken when the screen opens.
10. **No visible "Saathi" character.** The voice has no face, so the app feels like a form, not a companion. This is also the biggest missed "wow" for judges.

---

## 3. Prioritised changes

### MUST DO in 1 day (highest impact per hour)

**M1. Make the turn-taking state unmistakable (all screens with voice)**
- *What:* Add one shared state on `<body data-voice="idle|speaking|listening|thinking">`, set from `Voice.setState` and `App.speak`. Drive everything from CSS:
  - **speaking:** a Saathi avatar (see M2) with animated sound bars in saffron. Caption shows. Answer buttons are visible but dimmed to 60% (still tappable, which acts as barge-in).
  - **listening:** a full-width teal bar at the bottom, 96px tall, with a pulsing ear/mic icon and a big localised word ("వింటున్నాను… చెప్పండి" / "I'm listening… speak now"), plus a soft rising two-note chime (Web Audio, about 150 ms, 660→880 Hz sine, no file needed) at the start. A falling chime plays at the end. Add `navigator.vibrate(60)` where supported.
  - **thinking:** three dots in the avatar, no sound.
- *Why:* Today the only cue is a small pink strip. Tone-marked turn boundaries cut errors and set the user's rhythm (IITG thesis). The NBU playbook says voice state must be obvious, and new users blame themselves when they speak at the wrong moment.
- *Source:* IITG VUI turn-taking thesis; Google NBU Voice Playbook; Medhi 2011 (consistent feedback).

**M2. Add a "Saathi" face: one inline-SVG companion avatar**
- *What:* A 72px (in-flow) / 120px (Start screen) round avatar in the talk bar: a warm, simple woman's face in the style of a young nurse or granddaughter, with a bindi dot and a saffron dupatta arc. About 25 lines of SVG. The mouth is 3 rounded bars that scale with CSS `@keyframes` while `data-voice=speaking`, and the eyes blink every 4s. Name it in the UI: "Saathi".
- *Why:* It gives the voice a source and makes turn-taking visible (mouth moving = she talks, ear glowing = you talk). Cartoon-style human figures outperform abstract icons for low-literacy users. It is also the single strongest first-impression element for judges.
- *Source:* Medhi 2007/2009 (semi-abstract/cartoon graphics preferred); conversational-agent persona practice.

**M3. Fix the caption/button collision (Dose check-in, Ask, Meds)**
- *What:* Move the caption *out* of the sticky overlay. Render it as a "speech bubble" coming from the avatar, placed in flow **above** the question's answer buttons. Answer buttons (`.choices`) become a sticky footer zone above the tabs, so they are never covered. Limit the caption to the *current sentence* (karaoke-style highlight) instead of a scrolling 7-line paragraph.
- *Why:* The buttons are hidden exactly when she must answer, which breaks the main task. Short chunks are easier to follow (NBU).
- *Source:* Screenshot `te-4`; NBU Voice Playbook ("make responses easier to digest").

**M4. Hide developer chrome from the patient**
- *What:* Remove the "Browser voice" chip and the Sarvam banner from the patient view. Move them to `?debug=1` or the Family panel. Keep the 🌐 language chip, but show it as a flag-free script sample ("తె") and put it on the right. Replace the ⚠️ with nothing. The fallback voice is not something she can act on.
- *Why:* Saves 20% of the screen. Removes an English warning that reads as alarm. Seniors are distracted by irrelevant UI (NN/g).
- *Source:* NN/g seniors; WCAG 3.3 (understandable).

**M5. Respectful, slower, chunked voice script**
- *What:*
  - Address her: "**Lakshmamma gaaru**, namaskaram…" (Telugu), "Amma ji" (Hindi), "Amma" (Kannada) — name stored in the prescription data. Use respectful verb forms throughout (వేసుకోండి, చెప్పండి).
  - Set rate to **0.85** (browser) / Sarvam pace about 0.9, and insert a **600–800 ms pause** between medicines and before every question (split by sentence and queue utterances).
  - Each reminder follows one pattern: *identify → instruct → ask*. Example: "తెల్లటి గుండ్రని చిన్న మాత్ర. బీపీ మాత్ర. ఒకటి వేసుకోండి, భోజనం తర్వాత. … వేసుకున్నారా? అవును లేదా లేదు అని చెప్పండి."
  - At the end of every question, tell her **how** to answer ("say Yes or No, or tap the green button"). That is the conversational turn signal in words.
- *Why:* Slower speech helps comprehension for semi-literate users. Explicit answer framing reduces out-of-grammar replies. Respectful address builds trust and is culturally expected.
- *Source:* CityU VUI thesis (slower rate); NBU playbook (short sentences, natural pauses); Patel 2009 (prompt design for novices).

**M6. Re-colour Yes/No and make them pictorial (Dose check-in)**
- *What:* Yes = leaf green `#2F7D4F` with a large ✓ **and the drawn pill going into a hand/mouth** (or simply ✓ + 💊). No = neutral warm grey-brown `#6B5A4A` outline button with ✗ (not red). Keep the label text, but the icon must carry the meaning alone. Make the buttons ≥ 96px tall and split 50/50. After an answer, play a gentle chime and show a big ✓ in the dose row with a 300 ms scale-in.
- *Why:* Red punishes honest "No" answers and biases self-report, which is the same engagement problem 99DOTS saw. Colour must not be the only signal (WCAG 1.4.1).
- *Source:* 99DOTS accuracy study (engagement/self-report bias); WCAG 1.4.1; NN/g seniors (forgiving, non-punitive errors).

**M7. Start screen: one picture, one tap, instant voice**
- *What:* Replace `💊🤝` plus the 4-script label with the Saathi avatar (M2) inside a soft kolam-ring (M-visual) and a single **round 160px saffron button with a big hand-tap / ▶ "namaste" icon**. Keep the four-script word small *under* it. The moment it is tapped, Saathi speaks in all 4 languages in turn: "నమస్కారం, నేను మీ దవా సాథీ…". The language screen then highlights each tile as its language is spoken, and she can just tap the one she heard in her language.
- *Why:* Text-free entry (Medhi 2007). Browser audio needs the gesture anyway, so make the tap reward her immediately with a voice.
- *Source:* Medhi 2007; NBU playbook (voice entry as a big single tap).

**M8. Medicine card: lead with the pill, one tap to hear (My medicines)**
- *What:*
  - Make the pill drawing the hero: a 120px box with the pill at about 2× its current size, **plus a coloured strip/box swatch** behind it (e.g. "silver strip, blue print"), since she recognises the strip.
  - Make the **whole card tappable to hear it** (`role="button"`) and delete the 3 per-card "Replay" buttons. Keep the one big "Listen to all" at the top.
  - Replace the tag column with a **dabba timeline**: three fixed slots ☀️ / 🌤️ / 🌙 in one row, with the active slots filled (pill drawing in them) and inactive slots faint. Add a food icon (🍚 before/after shown as plate→pill or pill→plate).
  - Show the generic name (Amlodipine 5 mg) small, at the bottom, for the family and pharmacist.
- *Why:* A fixed-position morning/afternoon/night grid is how Indian pharmacists and families already mark strips (and pillboxes). Position carries meaning without reading. Fewer buttons means less clutter (NN/g one-primary-action). Pictogram + voice is the best combination for comprehension.
- *Source:* Kheir et al. / Wolpin (pictogram + verbal); Dowse & Ehlers (local pictograms); NN/g seniors.

**M9. Tap-to-talk, not hold-to-talk (Ask)**
- *What:* Make the mic a **tap toggle** with automatic end-of-speech (silence timeout about 1.5s, which `webkitSpeechRecognition` already does). Label: "నొక్కి మాట్లాడండి" (tap and speak). The ring animates while listening (M1). Keep the chips, but turn them into **big picture cards** that also *speak the question when tapped* ("Which tablet for BP?" with a pill + ❓), not just send it.
- *Why:* Holding is hard to discover and hard with tremor. The NBU playbook says one tap.
- *Source:* NBU Voice Playbook; NN/g seniors (motor control).

**M10. Graceful misrecognition: never blame, always offer buttons**
- *What:* After 1 failure, say "క్షమించండి, నాకు సరిగ్గా వినిపించలేదు" ("Sorry, *I* didn't hear clearly"), which takes the blame on Saathi. After 2 failures, **stop the mic** and say "Please tap the green or grey button." Glow the buttons (the `tap_only` path exists; add the visual glow and stop re-listening). Never time out a dose question. It waits until answered.
- *Why:* New users blame themselves and give up after repeated failures. Button input was more accurate for novices in rural India. No time limits (WCAG 2.2.1).
- *Source:* NBU Voice Playbook; Patel et al. CHI 2009; WCAG 2.2.1.

### NICE TO HAVE (day 2–3, if M1–M10 are done)

**N1. Trust strip (My medicines header).** "✅ Checked by pharmacist **Ravi, Sri Venkateswara Medicals**, 12 Nov" with a small round initials avatar, plus "👪 Shared with **Suresh (son)**." Speak this on the first visit. *Why:* trust comes from known people, not the app. *Source:* expert synthesis; 99DOTS (health-worker role).

**N2. Week screen as a picture, spoken on open.** Each day becomes a mini 3-slot dabba (☀️🌤️🌙 dots, filled green ✓ or empty ring for missed) instead of one dot. Replace "25 / 30" with "this week: 25 of 30" spoken, and show a simple **filled-pot / growing tulsi plant** that grows with adherence. On open, auto-speak a *positive-first* summary ("Very good, Amma. You missed only the night tablet on Tuesday."). *Source:* NN/g (no colour-only status); behaviour-change practice (praise before correction).

**N3. Family/caregiver panel.** A WhatsApp-style card: "Amma took 2 of 3 today. Missed: night BP tablet." Include a big "📞 Call Amma" button and a toggle "Alert me if a dose is missed for 1 hour." Show it as a phone mock beside the patient view in the demo. *Source:* 99DOTS (follow-up calls drive adherence).

**N4. Basic-phone call simulation.** A full-screen incoming-call UI (green/red circles, ringtone via Web Audio, "Dawa Saathi calling") where she answers by keypad "1 = taken, 2 = not yet" as well as by voice. This shows judges it works without a smartphone. *Source:* Avaaj Otalo / 99DOTS / CGNet Swara (IVR reach on feature phones; touch-tone reliability).

**N5. Bigger tab bar labels.** Raise `.tabs a` to 16px (18px for Latin) and icons to 30px. Highlight the active tab with a 4px saffron top bar as well as the fill. Consider dropping to 3 tabs (Medicines, Dose, Ask) and putting Week inside Dose. *Source:* NN/g seniors; Medhi 2011 (flat navigation).

**N6. Pharmacist-style "how to take" pictograms** in the confirm step and card: plate→pill (after food), pill→plate (before food), glass of water, "1" tablet count drawn as dots. Use culturally local drawings (steel plate with rice, steel tumbler), not Western ones. *Source:* Dowse & Ehlers (local > USP pictograms); Dehradun pictogram pilot.

**N7. Large-text and high-contrast toggle in the Family panel** (A / A+ / A++ scales `--fs-base` from 20 → 24 → 28px). *Source:* WCAG 1.4.4; NN/g seniors.

---

## 4. Visual direction: "Warm kitchen, not clinic"

Concept: **turmeric, terracotta, steel and cotton**. It should feel like a South Indian kitchen shelf and a pharmacist's handwritten strip, not a hospital. It stays calm, warm and handmade, with one hero element (the Saathi face) and a subtle kolam motif.

### Palette

| Token | Hex | Use | Contrast note |
|---|---|---|---|
| `--bg` | `#FFF8EE` | page (warm cotton) | — |
| `--surface` | `#FFFFFF` | cards | — |
| `--surface-2` | `#F6EBDD` | pill box, inactive slots | — |
| `--ink` | `#2B1D12` | body text | 15.5:1 on bg (AAA) |
| `--muted` | `#6B5A4A` | secondary text | 6.2:1 on bg (AA) |
| `--terracotta` | `#B4451F` | primary action, brand | white text 5.5:1 |
| `--terracotta-deep` | `#8E3415` | pressed / headings accent | white 7.9:1 |
| `--turmeric` | `#E8A317` | Saathi speaking, highlights, kolam | **use with ink text only** (ink on turmeric 7.5:1; white fails) |
| `--turmeric-soft` | `#FCEFD2` | speech bubble background | — |
| `--peacock` | `#0F6E6A` | **listening state** (only used for "your turn") | white 6.1:1 |
| `--peacock-soft` | `#DDF0EE` | listening bar bg / answer card | — |
| `--leaf` | `#2F7D4F` | taken / Yes | white 5.0:1 |
| `--leaf-soft` | `#E1F2E7` | taken row bg | — |
| `--clay` | `#6B5A4A` | No / not yet (neutral, not red) | white 6.6:1 |
| `--marigold` | `#A8540A` | missed (with "!" glyph) | white 5.3:1 (current `--warn` #C2620A is only 4.2:1, so darken it) |
| `--line` | `#EADBC8` | borders | — |

Rule: **saffron/turmeric = Saathi is talking, peacock teal = your turn to talk.** Never swap them. This colour pair is the turn-taking language, always paired with the avatar and chime (not colour alone).

### Typography
- Google Fonts, rounded and friendly, in matching families across scripts: **Baloo Tammudu 2** (Telugu), **Baloo 2** (Devanagari + Latin), **Baloo Tamma 2** (Kannada) for headings, buttons and medicine "look" names (600–800 weight). Keep **Noto Sans Telugu / Devanagari / Kannada** for body text and captions (400–600), since it is more legible at length.
- Sizes: base 20px; card titles 24px; buttons 24–28px; captions 20px; nothing below 16px (Telugu below 16px loses its maatras). Line-height **1.6 for Indic scripts** (stacked vowel signs and conjuncts need room; current 1.45 clips ొ/ు in places).
- Set `lang` on elements per language (`lang="te"`) so the right font and TTS voice apply. Avoid ALL-CAPS Latin.

### Components
- **Saathi avatar** (inline SVG): circle `#FCEFD2`, face `#C68B59`, hair `#2B1D12`, bindi `#B4451F`, dupatta arc `#E8A317`. Mouth bars animate while speaking. A teal ring `#0F6E6A` pulses while listening.
- **Speech bubble**: `--turmeric-soft` bg, 3px `--turmeric` left border, 20px radius, tail pointing to the avatar, current sentence in bold ink.
- **Listening bar**: 96px, `--peacock` bg, white ear icon + "చెప్పండి…" in 26px, pulsing ring.
- **Medicine card**: 20px radius, white, 120px pill stage on `--surface-2` with the strip colour swatch, the look-name in Baloo 24px, and a dabba row of 3 slots (56px each, filled = pill drawing on `--leaf-soft`, empty = dashed `--line`).
- **Big buttons**: min 72px (answer buttons 96px), 20px radius, 2px bottom "press" shadow (`0 4px 0 #8E3415` for primary) so they look pressable, like physical buttons.
- **Kolam motif**: a 1-line inline SVG dot-and-loop border (`--turmeric` at 35% opacity) under the Start avatar and as a thin divider under the screen title. It is decorative, so mark it `aria-hidden`.

### Motion (all under `@media (prefers-reduced-motion: no-preference)`)
- **Speaking**: mouth bars scale 0.4→1, 3 bars staggered 120 ms, loop while speaking.
- **Listening**: teal ring `box-shadow` pulse 1.4s ease-out, plus a chime at the start.
- **Thinking**: 3 turmeric dots bounce 900 ms.
- **Current medicine**: when Saathi reads card *n*, the card scrolls into view (`scrollIntoView({block:'center', behavior:'smooth'})`) and its border goes turmeric with a 250 ms fade. The eye follows the voice.
- **Dose confirmed**: ✓ scales 0.6→1.1→1 (300 ms) in leaf green, with a soft two-note "ting" (like a temple bell, high sine with fast decay).
- Nothing flashes faster than 3 times per second (WCAG 2.3.1). Transitions are 200–300 ms, never longer, because seniors read motion as "loading".

---

## 5. Suggested build order (fits 1 day)
1. M4 (15 min) → M3 (1 h) → M1 + M2 together (3 h, shared `data-voice` state) → M6 (30 min) → M5 (1 h, script + rate + pauses) → M10 (45 min) → M7 (45 min) → M8 (1.5 h) → M9 (30 min).
2. Then N1, N2, N3/N4 for the demo story.

## 6. Quick validation before judging (guerrilla test, 30 min)
- Test with 2–3 people aged 60+ (relatives, the building watchman, a neighbour), in Telugu if possible. Hand them the phone with no explanation.
- Tasks: (1) "Find which tablet is for BP." (2) "It's 8 PM. Answer Saathi." (3) "Ask when to take the sugar tablet."
- Note: did they speak at the right moment (M1 works?), did they hesitate on Yes/No, and did they try to tap the card?
- Put one quote and one before/after clip in the pitch. Judges reward evidence of real users even at n=3.
_Contrast ratios computed with the WCAG relative-luminance formula._
