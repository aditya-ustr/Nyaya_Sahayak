# Brag Plan: Nyay Sahayak (न्याय सहायक)

Run: full `/brag` workflow with narration (`--voice`), as in the earlier BPMN Accelerator run. The user asked for a "high quality presentation video" with "nice audio, smooth transitions and graphics", so this is a narrated product film rather than a 20 s clip: explicit duration behaviour, paced to the voice-over (target ~85 s).

## What is this app?
AI-assisted access to Indian law for citizens, advocates, judges, law students and court administrators, where every answer is grounded in the official text of the BNS, BNSS, BSA, the Constitution and 29 other Acts and links each claim to its source section.

## The angle
India rewrote its criminal law on 1 July 2024: IPC, CrPC and the Evidence Act became BNS, BNSS and BSA. Everyone, from a citizen at a police station to a judge on the bench, now has to find the right section in a new code. Nyay Sahayak is the assistant that answers in plain language and shows its working: the exact section, the old-to-new mapping, the judgment.

## Hook (first 3 seconds)
A single date fills the frame: **1 July 2024**. Three old-code cards (IPC, 1860 · CrPC, 1973 · Evidence Act, 1872) flip one by one into the new codes (BNS · BNSS · BSA). Taken verbatim from the app's Home card "New criminal laws since 1 July 2024".

## Key moments (the middle)
- The chat answering "Police refused to register my FIR. What can I do?" (a real suggested question for citizens) with `[1]` `[2]` citation chips and source cards for BNSS s.173 and s.175.
- The grounding engine: question → PII redaction → hybrid retrieval (exact citation + old/new mapping, BM25, embeddings, RRF) → cited answer; "unknown ids are dropped". Corpus counters: 5,254 sections & articles · 1,256 IPC/CrPC/IEA → new-code mappings · 71 landmark judgments · 70 how-to guides.
- The converter on a pasted FIR: "u/s 420, 406, 506 IPC" → BNS 318, 316, 351, plus the corrected row IPC 124A → BNS 152.
- For courts: Courtroom simulation (Advocate A, Advocate B, Judge, independent evaluation), Judge assistant tabs ending in "The judge decides.", Case readiness score with missing-document alert and adjournment risk.

## Outro / punchline
Logo, "Nyay Sahayak", "Indian law, explained and cited." Small line: "General legal information, not legal advice." and "Free legal aid 15100".

## User flow worth showing
Entry: pick a role (citizen) → key action: ask the FIR question → result: a cited answer with clickable sources. Second flow: paste FIR text → every old citation converted.

## Tone
- Preset: polished
- Creative direction: calm, trustworthy civic-tech film; a legal reference book that has learned to talk.
- Interpretation: few scenes with long holds, mixed-case serif headlines, one saffron accent per frame for the thing that matters, motion that lands and stays still while the narrator speaks.

## Format: landscape — 1920x1080, 30 fps
## Duration: ~85 s, set by the narration (explicit-duration behaviour)

## Visual identity (from `application-source/frontend/src/styles.css`)
- Background: `#f6f5f1` (warm paper), surfaces `#ffffff` / `#f1efe9`, borders `#e2ded3`
- Brand: `#1f3a6b` (navy), `#2b4f8f`
- Accent: `#c8781a` (saffron), soft `#fbefdf`
- Text: `#1c1b18`, secondary `#54524b`, muted `#7b786e` (darkened where contrast requires)
- Info chips (citations): `#1f5fae` on `#e5eefa`; OK `#157a3a` on `#e4f4e9`; danger `#b4302f` on `#fbe7e6`
- Display font: the app uses Georgia for headings → EB Garamond (bundled serif) in video
- Body font: Inter
- Devanagari: Noto Serif Devanagari file if it downloads, else Nirmala UI
- Strongest visual element: the hero card "Indian law, explained and cited." with its search box and stat tiles; the `[n]` citation chips.

## Share copy (draft)
Introducing Nyay Sahayak: Indian law, explained and cited. Ask in any Indian language and every answer links to the exact section of the BNS, BNSS, BSA or the Constitution.

## Audio direction
- Role: narration-led, warm bed underneath
- Voice: Kokoro `af_heart`, one WAV per scene, normalised ~-16 LUFS
- Music: `happy-beats-business-moves-vol-12-by-ende-dot-app.mp3` (steady and clean), ~0.14 under voice, fade in 1.5 s, swell slightly over the end card, fade out 4 s
- Music cue guidance: bundled vol-12 preset; narration is the clock, so cue locks only for the logo reveal and end card if one lands within ±0.15 s
- Audio-reactive treatment: subtle; music RMS breathes the saffron glow behind the logo on the reveal and end card. No waveform visuals.
- SFX posture: sparse, motion-matched (card flips, soft drops for cards, keypress ticks on the typed question, one click on Send/Convert, one bell when the readiness verdict lands, one soft accent on the end title)
- Restraint rule: no SFX over a narrator's stressed word; nothing louder than the voice

## Storyboard

### Scene 1 — 1 July 2024 — ~10 s
"1 July 2024" in large serif; kicker "NEW CRIMINAL LAWS". Three cards flip old → new: IPC, 1860 → Bharatiya Nyaya Sanhita, 2023; CrPC, 1973 → Bharatiya Nagarik Suraksha Sanhita, 2023; Evidence Act, 1872 → Bharatiya Sakshya Adhiniyam, 2023.
Sequential/interaction: yes — three flips, each on the narrator's word.
Audio: card sounds on flips. Transition: cut-the-curve LEFT.

### Scene 2 — Meet Nyay Sahayak — ~9 s
Logo with saffron glow, name + न्याय सहायक, tagline "Indian law, explained and cited.", then five role chips (Citizen, Advocate, Judge, Law student, Court admin) arrive one by one.
Audio: soft drop on logo, light ticks on chips. Transition: cut-the-curve LEFT.

### Scene 3 — Ask, get a cited answer — ~17 s
App window: sidebar (brand, nav items, "Free legal aid 15100"), top bar Language "Auto (match my question)". The question types into the composer, sends, answer streams with `[1]` `[2]` chips, Sources row with BNSS s.173 "Information in cognizable cases" and BNSS s.175. A cursor clicks `[1]` and the source card highlights.
Placeholder data only; no personal data.
Audio: keypress ticks, click on send, soft drops for sources.

### Scene 4 — Grounded by design — ~14 s
Pipeline diagram drawn left to right: Question → PII redaction → Hybrid retrieval (exact citation + old/new mapping · BM25 · embeddings · RRF) → Cited answer. A red pill "unknown source id → dropped". Four stat tiles count up: 5,254 / 1,256 / 71 / 70.
Audio: drops on tiles.

### Scene 5 — IPC → BNS converter — ~10 s
"Convert a document" tab: fictional FIR excerpt with "u/s 420, 406, 506 IPC" highlighted; each citation converts into BNS 318 Cheating, BNS 316 Criminal breach of trust, BNS 351 Criminal intimidation; a corrected row IPC 124A → BNS 152.
Audio: click on Convert, light ticks per conversion.

### Scene 6 — For the courtroom — ~17 s
Three panels arrive in turn: Courtroom simulation (Advocate A · Advocate B · Judge, "Independent evaluation"), Judge assistant (tabs Summary & issues … Recommendation, "The judge decides."), Case readiness (score ring, "Missing critical documents", adjournment risk).
Audio: card slides on panels, a bell on the readiness verdict.

### Scene 7 — End card — ~8 s
Logo, "Nyay Sahayak", "Indian law, explained and cited.", "General legal information, not legal advice.", "Free legal aid 15100", music credit.
Audio: one soft accent on the title, music fades.

## Voiceover script
1. On the first of July, 2024, India rewrote its criminal law. The IPC became the BNS. The CrPC, the BNSS. And the Evidence Act, the BSA.
2. Meet Nyay Sahayak: AI-assisted access to Indian law, for citizens, advocates, judges, law students and court administrators.
3. Ask in plain words, in English, Hindi or any Indian language. Police refused to register your FIR? The answer cites the exact section of the BNSS, and every claim links back to the official text.
4. Under the hood, retrieval comes first: more than five thousand sections and articles, twelve hundred old-to-new mappings, and seventy-one landmark judgments. If the model cites a source it was never given, that citation is dropped.
5. Still working from the old codes? Paste an FIR, and every IPC citation is converted to its new BNS section.
6. In court, advocates rehearse a hearing with AI advocates and an AI judge. Judges get a neutral bench brief. And the readiness check flags missing documents before they turn into an adjournment.
7. Nyay Sahayak. Indian law, explained and cited.

**Music mood:** steady, warm, clean.
**Audio summary:** a calm voice leads over a soft clean bed, small tactile sounds confirm each UI action, and the music lifts slightly under the final title.
