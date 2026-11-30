"""Generate the Nyay Sahayak brag composition (index.html + compositions/s1..s7.html).

Times inside a scene are scene-local seconds. Narration phrase anchors come from
silence detection on the Kokoro WAVs (see brag-plan.md); comments name the phrase.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.join(HERE, "..", "composition")
RMS = json.load(open(os.path.join(HERE, "rms.json")))

# ---------------------------------------------------------------- timeline
# (id, start, duration, voice offset in scene, voice duration)
SCENES = [
    ("s1", 0.00, 13.64, 0.60, 12.480),
    ("s2", 13.64, 10.20, 0.50, 8.768),   # beat-locked: strong cue 13.64s (logo lands on the cut)
    ("s3", 23.84, 17.20, 0.60, 13.909),
    ("s4", 41.04, 15.80, 0.50, 14.336),
    ("s5", 56.84, 9.80, 0.50, 8.000),
    ("s6", 66.64, 14.11, 0.50, 12.544),
    ("s7", 80.75, 8.50, 0.70, 3.392),    # beat-locked: strong cue 80.75s (end card)
]
TOTAL = round(SCENES[-1][1] + SCENES[-1][2], 2)
START = {s[0]: s[1] for s in SCENES}

# ---------------------------------------------------------------- palette (styles.css)
BG, SURF, SURF2, BORDER, BORDER2 = "#f6f5f1", "#ffffff", "#f1efe9", "#e2ded3", "#cfc9ba"
INK, INK2, MUTED = "#1c1b18", "#54524b", "#6b685f"
NAVY, NAVY2 = "#1f3a6b", "#2b4f8f"
SAFF, SAFF_D, SAFF_SOFT = "#c8781a", "#9a5b00", "#fbefdf"
INFO, INFO_SOFT = "#1f5fae", "#e5eefa"
OK, OK_SOFT = "#157a3a", "#e4f4e9"
DANGER, DANGER_SOFT = "#b4302f", "#fbe7e6"

# ---------------------------------------------------------------- lucide icons
ICONS = {
    "home": '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    "msg": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "steth": '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6a6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/><path d="M8 15v1a6 6 0 0 0 6 6a6 6 0 0 0 6-6v-4"/><circle cx="20" cy="10" r="2"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "lr": '<path d="M8 3 4 7l4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "filesig": '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5z"/><path d="M14 2v6h6"/><path d="M8 18h1.5l2-3 1.5 2H16"/>',
    "clip": '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "gavel": '<path d="m14.5 12.5-8 8a2.12 2.12 0 1 1-3-3l8-8"/><path d="m16 16 6-6"/><path d="m8 8 6-6"/><path d="m9 7 8 8"/><path d="m21 11-8-8"/>',
    "swords": '<path d="M14.5 17.5 3 6V3h3l11.5 11.5"/><path d="m13 19 6-6"/><path d="m16 16 4 4"/><path d="m19 21 2-2"/><path d="M14.5 6.5 18 3h3v3l-3.5 3.5"/><path d="m5 14 4 4"/><path d="m7 17-3 3"/><path d="m3 19 2 2"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "landmark": '<path d="M3 22h18"/><path d="M6 18v-7"/><path d="M10 18v-7"/><path d="M14 18v-7"/><path d="M18 18v-7"/><path d="M12 2 20 7H4z"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
    "mic": '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
    "arrow": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/><path d="m9 12 2 2 4-4"/>',
    "file": '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5z"/><path d="M14 2v6h6"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "chev": '<path d="m6 9 6 6 6-6"/>',
    "scale": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "sparkle": '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
}


def ic(name, size=24, sw=2, color="currentColor", extra=""):
    return (f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" {extra}>{ICONS[name]}</svg>')


CURSOR = ('<path d="M5 3l12.5 7-5.4 1.7 3.3 6.2-2.7 1.5-3.3-6.2L5 17.5z" fill="#1c1b18" stroke="#ffffff" '
          'stroke-width="1.6" stroke-linejoin="round"/>')


def words(text, cls="w"):
    return " ".join(f'<span class="{cls}">{w}</span>' for w in text.split(" "))


def letters(text, cls="l"):
    return "".join(f'<span class="{cls}">{c if c != " " else "&nbsp;"}</span>' for c in text)


DEVA_FACE = ("@font-face{font-family:'Noto Serif Devanagari';font-weight:600;font-style:normal;"
             "src:url('assets/fonts/noto-serif-devanagari-600.woff2') format('woff2');}")

BASE_CSS = f"""
#root{{position:absolute;inset:0;font-family:'Inter',sans-serif;color:{INK};}}
#root *{{box-sizing:border-box;}}
.ic{{display:block;flex:none}}
.kick{{position:absolute;left:144px;top:86px;font-weight:700;font-size:19px;letter-spacing:.16em;color:{SAFF_D};white-space:nowrap}}
.h1{{position:absolute;left:144px;top:116px;font-family:'EB Garamond',serif;font-weight:600;font-size:62px;line-height:1.1;letter-spacing:-.01em;color:{INK};white-space:nowrap}}
.w,.l{{display:inline-block}}
.card{{position:absolute;background:{SURF};border:2px solid {BORDER};border-radius:20px;box-shadow:0 14px 40px rgba(28,27,24,.08)}}
.cursor{{position:absolute;left:0;top:0;width:38px;height:38px;z-index:50}}
.pill{{display:inline-flex;align-items:center;gap:8px;height:40px;padding:0 16px;border-radius:999px;font-weight:700;font-size:18px;white-space:nowrap}}
.tag{{position:absolute;display:flex;align-items:center;height:36px;padding:0 16px;border-radius:999px;background:{SAFF_SOFT};border:2px solid {SAFF};color:{SAFF_D};font-weight:700;font-size:15px;letter-spacing:.1em;white-space:nowrap}}
"""


def scene_file(sid, css, body, script, extra_head=""):
    return f"""<template>
  <style>
{extra_head}
{BASE_CSS}
{css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{script}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def header_js(sid, t=0.25):
    return f"""    tl.fromTo("#{sid}-kick", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "power3.out" }}, {t});
    tl.fromTo("#{sid}-h1 .w", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, stagger: 0.07, ease: "power2.out" }}, {t + 0.12});
"""


def glow_js(sid, key, sel):
    """Audio-reactive glow: music RMS sampled every 0.1s drives opacity/scale (seek-safe tweens)."""
    vals = RMS[key]
    lines = []
    for i, v in enumerate(vals):
        lines.append(f'tl.to("{sel}", {{ opacity: {0.45 + 0.55 * v:.3f}, scale: {0.94 + 0.12 * v:.3f}, duration: 0.1, ease: "none" }}, {i * 0.1:.2f});')
    return "    // audio-reactive: music RMS (0.1s steps) -> glow presence\n    " + "\n    ".join(lines) + "\n"


# ================================================================ S1 — 1 July 2024
def s1():
    cards = [
        ("IPC, 1860", "Indian Penal Code", "BNS", "Bharatiya Nyaya Sanhita, 2023"),
        ("CrPC, 1973", "Code of Criminal Procedure", "BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023"),
        ("Evidence Act, 1872", "Indian Evidence Act", "BSA", "Bharatiya Sakshya Adhiniyam, 2023"),
    ]
    css = f"""
#s1-top{{position:absolute;left:0;top:118px;width:1920px;height:330px}}
#s1-kick{{position:absolute;left:0;top:0;width:1920px;text-align:center;font-weight:700;font-size:20px;letter-spacing:.2em;color:{SAFF_D}}}
#s1-date{{position:absolute;left:0;top:34px;width:1920px;text-align:center;font-family:'EB Garamond',serif;font-weight:600;font-size:164px;line-height:1.05;letter-spacing:-.02em;color:{INK};white-space:nowrap}}
#s1-date .acc{{color:{NAVY}}}
#s1-sub{{position:absolute;left:0;top:240px;width:1920px;text-align:center;font-size:34px;color:{INK2};white-space:nowrap}}
#s1-cards{{position:absolute;left:0;top:520px;width:1920px;height:340px;perspective:1600px}}
.s1-flip{{position:absolute;top:0;width:480px;height:320px;transform-style:preserve-3d}}
.s1-face{{position:absolute;inset:0;border-radius:22px;display:flex;flex-direction:column;justify-content:center;padding:0 34px;gap:10px}}
.s1-old{{background:{SURF};border:2px solid {BORDER};box-shadow:0 14px 40px rgba(28,27,24,.08)}}
.s1-new{{background:{NAVY};border:2px solid {NAVY};box-shadow:0 22px 50px rgba(31,58,107,.28);opacity:0}}
.s1-lab{{font-weight:700;font-size:16px;letter-spacing:.16em;white-space:nowrap}}
.s1-old .s1-lab{{color:{MUTED}}}
.s1-new .s1-lab{{color:#f4d9b0}}
.s1-t{{font-family:'EB Garamond',serif;font-weight:600;line-height:1;white-space:nowrap}}
.s1-old .s1-t{{font-size:50px;color:{INK2}}}
.s1-new .s1-t{{font-size:96px;color:#ffffff}}
.s1-s{{font-size:21px;white-space:nowrap}}
.s1-old .s1-s{{color:{INK2}}}
.s1-new .s1-s{{color:#dfe6f2;font-size:19px}}
"""
    body = f"""    <div id="s1-top">
      <div id="s1-kick">NEW CRIMINAL LAWS</div>
      <div id="s1-date"><span class="w">1</span> <span class="w">July</span> <span class="w acc">2024</span></div>
      <div id="s1-sub">{words("India's criminal law, rewritten.")}</div>
    </div>
    <div id="s1-cards">
"""
    for i, (o, os_, n, ns) in enumerate(cards):
        left = 184 + i * 536
        body += f"""      <div id="s1-c{i}" class="s1-flip" style="left:{left}px">
        <div id="s1-o{i}" class="s1-face s1-old"><div class="s1-lab">OLD CODE</div><div class="s1-t">{o}</div><div class="s1-s">{os_}</div></div>
        <div id="s1-n{i}" class="s1-face s1-new"><div class="s1-lab">IN FORCE · 1 JULY 2024</div><div class="s1-t">{n}</div><div class="s1-s">{ns}</div></div>
      </div>
"""
    body += "    </div>"
    js = """    // hook: date fills the frame, centred, then settles up to make room for the codes
    tl.fromTo("#s1-top", { y: 170, scale: 1.14 }, { y: 170, scale: 1.14, duration: 0.01 }, 0);
    tl.fromTo("#s1-kick", { opacity: 0, y: -10 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }, 0.1);
    tl.fromTo("#s1-date .w", { opacity: 0, filter: "blur(10px)", y: 18 }, { opacity: 1, filter: "blur(0px)", y: 0, duration: 0.5, stagger: 0.16, ease: "expo.out" }, 0.55);
    tl.fromTo("#s1-sub .w", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.16, stagger: 0.07, ease: "power2.out" }, 3.4);  // "India rewrote its criminal law"
    tl.to("#s1-top", { y: 0, scale: 1, duration: 0.95, ease: "power3.inOut" }, 4.25);
    tl.fromTo(["#s1-c0", "#s1-c1", "#s1-c2"], { opacity: 0, y: 70 }, { opacity: 1, y: 0, duration: 0.8, stagger: 0.12, ease: "expo.out" }, 4.55);
"""
    for i, t in enumerate([6.85, 9.55, 11.65]):  # "...became the BNS" / "the BNSS" / "the BSA"
        js += f"""    tl.to("#s1-c{i}", {{ rotationY: 90, duration: 0.22, ease: "power2.in" }}, {t});
    tl.set("#s1-o{i}", {{ opacity: 0 }}, {t + 0.22});
    tl.set("#s1-n{i}", {{ opacity: 1 }}, {t + 0.22});
    tl.fromTo("#s1-c{i}", {{ rotationY: -90 }}, {{ rotationY: 0, duration: 0.55, ease: "back.out(1.3)", immediateRender: false }}, {t + 0.22});
"""
    return scene_file("s1", css, body, js)


# ================================================================ S2 — Meet Nyay Sahayak
def logo_block(sid, cy):
    return f"""    <div id="{sid}-glow" class="glow" style="left:{960 - 380}px;top:{cy - 380}px"></div>
    <div id="{sid}-disc" class="disc" style="left:{960 - 92}px;top:{cy - 92}px"><img src="assets/img/logo.png" alt="" /></div>
"""


LOGO_CSS = f"""
.glow{{position:absolute;width:760px;height:760px;border-radius:50%;background:radial-gradient(circle, rgba(200,120,26,.30) 0%, rgba(200,120,26,.12) 35%, rgba(200,120,26,0) 68%)}}
.disc{{position:absolute;width:184px;height:184px;border-radius:50%;background:#fff;border:2px solid {BORDER};box-shadow:0 18px 44px rgba(31,58,107,.16);display:flex;align-items:center;justify-content:center;overflow:hidden}}
.disc img{{width:150px;height:150px;display:block}}
.name{{position:absolute;left:0;width:1920px;text-align:center;font-family:'EB Garamond',serif;font-weight:600;letter-spacing:-.01em;color:{NAVY};white-space:nowrap;line-height:1.05}}
.deva{{position:absolute;left:0;width:1920px;text-align:center;font-family:'Noto Serif Devanagari',serif;font-weight:600;color:{SAFF_D};white-space:nowrap}}
"""


def s2():
    css = LOGO_CSS + f"""
#s2-name{{top:404px;font-size:116px}}
#s2-deva{{top:544px;font-size:42px}}
#s2-line{{position:absolute;left:0;top:640px;width:1920px;text-align:center;font-size:36px;color:{INK2};white-space:nowrap}}
#s2-roles{{position:absolute;left:0;top:772px;width:1920px;display:flex;justify-content:center;gap:20px}}
.role{{display:flex;align-items:center;gap:12px;height:68px;padding:0 30px;border-radius:999px;background:#fff;border:2px solid {BORDER2};font-weight:700;font-size:26px;color:{INK};white-space:nowrap;box-shadow:0 8px 22px rgba(28,27,24,.06)}}
.role .ic{{color:{NAVY}}}
#s2-for{{position:absolute;left:0;top:730px;width:1920px;text-align:center;font-weight:700;font-size:17px;letter-spacing:.2em;color:{MUTED}}}
"""
    roles = [("Citizen", "scale"), ("Advocate", "landmark"), ("Judge", "gavel"), ("Law student", "book"), ("Court admin", "chart")]
    body = logo_block("s2", 300) + f"""    <div id="s2-name" class="name">{letters("Nyay Sahayak")}</div>
    <div id="s2-deva" class="deva">न्याय सहायक</div>
    <div id="s2-line">{words("AI-assisted access to Indian law")}</div>
    <div id="s2-for">BUILT FOR</div>
    <div id="s2-roles">
""" + "".join(f'      <div id="s2-r{i}" class="role">{ic(icn, 26, 2)}{lab}</div>\n' for i, (lab, icn) in enumerate(roles)) + "    </div>"
    js = """    // beat-locked: 13.64s (strong cue) - logo lands on the cut
    tl.fromTo("#s2-glow", { opacity: 0, scale: 0.6 }, { opacity: 0.8, scale: 1, duration: 0.9, ease: "expo.out" }, 0);
    tl.fromTo("#s2-disc", { opacity: 0, scale: 0.72 }, { opacity: 1, scale: 1, duration: 0.8, ease: "back.out(1.25)" }, 0.02);
    tl.fromTo("#s2-name .l", { opacity: 0.0, filter: "blur(6px)", y: 10 }, { opacity: 1, filter: "blur(0px)", y: 0, duration: 0.3, stagger: 0.04, ease: "power3.out" }, 0.45);  // "Meet Nyay Sahayak"
    tl.fromTo("#s2-deva", { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 1.25);
    tl.fromTo("#s2-line .w", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.16, stagger: 0.08, ease: "power2.out" }, 2.2);  // "AI-assisted access to Indian law"
    tl.fromTo("#s2-for", { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, 4.5);
"""
    for i, t in enumerate([4.8, 5.85, 6.62, 7.2, 7.9]):  # citizens / advocates / judges / law students / court administrators
        js += f'    tl.fromTo("#s2-r{i}", {{ opacity: 0, y: 26, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.55, ease: "expo.out" }}, {t});\n'
    js += glow_js("s2", "s2", "#s2-glow").replace('tl.to("#s2-glow"', 'tl.to("#s2-glow"')
    # glow tweens start after the entrance finishes
    js = js.replace("// audio-reactive", "// audio-reactive (starts after the 0.9s entrance)")
    return scene_file("s2", css, body, _shift_glow(js, 1.0), DEVA_FACE)


def _shift_glow(js, offset):
    """Offset glow tweens so they start after the entrance."""
    out = []
    for line in js.split("\n"):
        if line.strip().startswith(('tl.to("#s2-glow"', 'tl.to("#s7-glow"')):
            head, t = line.rsplit(", ", 1)
            t = float(t.rstrip(");"))
            if t < offset:
                continue
            line = f"{head}, {t:.2f});"
        out.append(line)
    return "\n".join(out)


# ================================================================ S3 — Ask, cited answer
QUESTION = "Police refused to register my FIR. What can I do?"


def s3():
    nav = [("home", "Home", False), ("msg", "Ask Nyay Sahayak", True), ("steth", "Analyse my issue", False),
           ("book", "Law library", False), ("lr", "IPC → BNS converter", False), ("filesig", "Drafting", False),
           ("clip", "Case readiness", False)]
    more = [("search", "Research engine"), ("landmark", "Hearing prep"), ("gavel", "Judge assistant")]
    langs = ["Auto (match my question)", "English", "Hindi", "Marathi", "Bengali", "Tamil", "Telugu", "Kannada"]
    css = f"""
#s3-app{{position:absolute;left:144px;top:214px;width:1632px;height:806px;background:{SURF};border:2px solid {BORDER};border-radius:22px;box-shadow:0 26px 70px rgba(28,27,24,.13);overflow:hidden}}
#s3-side{{position:absolute;left:0;top:0;width:300px;height:806px;border-right:2px solid {BORDER};padding:22px 16px}}
.s3-brand{{display:flex;align-items:center;gap:12px;padding:0 6px 20px}}
.s3-brand img{{width:46px;height:46px;border-radius:10px}}
.s3-brand b{{display:block;font-size:21px}}
.s3-brand small{{display:block;font-family:'Noto Serif Devanagari',serif;font-weight:600;font-size:15px;color:{MUTED}}}
.s3-nav{{display:flex;align-items:center;gap:12px;height:46px;padding:0 12px;border-radius:10px;font-size:18px;color:{INK2};white-space:nowrap;margin-bottom:3px}}
.s3-nav.on{{background:{INFO_SOFT};color:{NAVY};font-weight:700}}
.s3-head{{font-size:13px;font-weight:700;letter-spacing:.08em;color:{MUTED};padding:14px 12px 6px}}
.s3-help{{display:flex;justify-content:space-between;align-items:center;height:42px;padding:0 14px;border-radius:10px;background:{SURF2};font-size:16px;color:{INK2};margin-top:8px;white-space:nowrap}}
.s3-help b{{color:{NAVY}}}
#s3-top{{position:absolute;left:300px;top:0;width:1332px;height:72px;border-bottom:2px solid {BORDER};display:flex;align-items:center;justify-content:flex-end;gap:22px;padding:0 28px}}
.s3-sel{{display:flex;align-items:center;gap:10px;font-size:16px;color:{MUTED};white-space:nowrap}}
.s3-box{{display:flex;align-items:center;gap:8px;height:42px;padding:0 14px;border-radius:10px;border:2px solid {BORDER2};color:{INK};font-size:17px;background:#fff}}
#s3-lang .s3-box{{min-width:300px;justify-content:space-between}}
#s3-dd{{position:absolute;left:1086px;top:66px;width:300px;background:#fff;border:2px solid {BORDER2};border-radius:12px;box-shadow:0 18px 40px rgba(28,27,24,.14);padding:6px;transform-origin:50% 0}}
.s3-opt{{height:40px;display:flex;align-items:center;padding:0 12px;border-radius:8px;font-size:17px;color:{INK};white-space:nowrap}}
#s3-hl{{position:absolute;left:6px;top:6px;width:284px;height:40px;border-radius:8px;background:{INFO_SOFT}}}
#s3-user{{position:absolute;right:48px;top:110px;background:{NAVY};color:#fff;font-size:22px;padding:14px 22px;border-radius:18px 18px 6px 18px;white-space:nowrap}}
#s3-av{{position:absolute;left:348px;top:192px;width:44px;height:44px;border-radius:10px;border:2px solid {BORDER};overflow:hidden;background:#fff}}
#s3-av{{background:#fff url('assets/img/logo.png') center/100% no-repeat}}
#s3-ans{{position:absolute;left:412px;top:190px;width:1172px;font-size:22px;line-height:1.55;color:{INK}}}
#s3-ans p{{margin:0 0 12px}}
#s3-ans b{{font-weight:700}}
.cite{{display:inline-flex;align-items:center;justify-content:center;min-width:28px;height:27px;padding:0 6px;margin:0 2px;border-radius:7px;background:{INFO_SOFT};color:{INFO};font-size:16px;font-weight:700;vertical-align:2px;line-height:1}}
#s3-dots{{position:absolute;left:412px;top:200px;display:flex;gap:8px}}
#s3-dots i{{width:11px;height:11px;border-radius:50%;background:{MUTED};display:block}}
#s3-srct{{position:absolute;left:412px;top:458px;font-size:15px;font-weight:700;letter-spacing:.08em;color:{MUTED};display:flex;gap:8px;align-items:center}}
.s3-src{{position:absolute;top:490px;width:560px;height:96px;border:2px solid {BORDER};border-radius:14px;background:#fff;display:flex;gap:14px;align-items:flex-start;padding:14px 16px}}
.s3-src .n{{flex:none;display:flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:8px;background:{INFO_SOFT};color:{INFO};font-weight:700;font-size:16px}}
.s3-src b{{display:block;font-size:19px;color:{INK};white-space:nowrap}}
.s3-src span{{display:block;font-size:16px;color:{INK2};white-space:nowrap}}
#s3-comp{{position:absolute;left:348px;top:700px;width:1236px;height:74px;border:2px solid {BORDER2};border-radius:14px;background:#fff;box-shadow:0 6px 18px rgba(28,27,24,.06)}}
#s3-ph{{position:absolute;left:22px;top:22px;font-size:19px;color:{MUTED};white-space:nowrap}}
#s3-typed{{position:absolute;left:22px;top:21px;font-size:21px;color:{INK};white-space:pre}}
#s3-typed .c{{opacity:0}}
#s3-mic{{position:absolute;right:86px;top:21px;color:{MUTED}}}
#s3-send{{position:absolute;right:12px;top:10px;width:52px;height:50px;border-radius:12px;background:{NAVY};color:#fff;display:flex;align-items:center;justify-content:center}}
#s3-doc{{position:absolute;left:1000px;top:72px;width:632px;height:734px;background:#fff;border-left:2px solid {BORDER};box-shadow:-24px 0 50px rgba(28,27,24,.12);padding:30px 34px}}
#s3-doc .k{{font-size:15px;font-weight:700;letter-spacing:.1em;color:{SAFF_D}}}
#s3-doc h3{{margin:8px 0 2px;font-family:'EB Garamond',serif;font-weight:600;font-size:36px;color:{INK};white-space:nowrap}}
#s3-doc .a{{font-size:16px;color:{MUTED}}}
#s3-doc .tx{{margin-top:22px;font-family:'EB Garamond',serif;font-size:23px;line-height:1.5;color:{INK2}}}
#s3-doc .tx p{{margin:0 0 14px}}
#s3-mark{{background-image:linear-gradient({SAFF_SOFT},{SAFF_SOFT});background-repeat:no-repeat;background-size:0% 100%;color:{INK};box-shadow:inset 0 -3px 0 rgba(200,120,26,0)}}
#s3-doc .src{{position:absolute;left:34px;bottom:26px;display:flex;align-items:center;gap:8px;font-size:15px;font-weight:700;color:{OK};background:{OK_SOFT};height:36px;padding:0 14px;border-radius:999px}}
"""
    navh = "".join(f'<div class="s3-nav{" on" if on else ""}">{ic(i, 22, 2)}{l}</div>' for i, l, on in nav)
    moreh = "".join(f'<div class="s3-nav">{ic(i, 22, 2)}{l}</div>' for i, l in more)
    typed = "".join(f'<span class="c">{c}</span>' for c in QUESTION)
    body = f"""    <div id="s3-kick" class="kick">02 · ASK NYAY SAHAYAK</div>
    <div id="s3-h1" class="h1">{words("Plain questions. Cited answers.")}</div>
    <div id="s3-app" data-layout-allow-overflow>
      <div id="s3-side">
        <div class="s3-brand"><img src="assets/img/logo.png" alt="" /><span><b>Nyay Sahayak</b><small>न्याय सहायक</small></span></div>
        {navh}
        <div class="s3-head">MORE TOOLS</div>
        {moreh}
        <div class="s3-help" style="margin-top:22px">Free legal aid <b>15100</b></div>
        <div class="s3-help">Emergency <b>112</b></div>
      </div>
      <div id="s3-top">
        <div class="s3-sel">Role <div class="s3-box">Citizen {ic("chev", 18, 2)}</div></div>
        <div id="s3-lang" class="s3-sel">Language <div class="s3-box">Auto (match my question) {ic("chev", 18, 2)}</div></div>
        <div style="color:{INK2}">{ic("moon", 22, 2)}</div>
      </div>
      <div id="s3-user" data-layout-allow-overlap>{QUESTION}</div>
      <div id="s3-av"></div>
      <div id="s3-dots"><i></i><i></i><i></i></div>
      <div id="s3-ans">
        <p id="s3-p1" data-layout-allow-overlap>Under <b>BNSS s.173</b>, information about a cognizable offence can be given to the officer in charge of a police station, irrespective of the area where the offence was committed <span class="cite c1">1</span>.</p>
        <p id="s3-p2" data-layout-allow-overlap>If the officer refuses to record it, you can send the substance of the information, in writing and by post, to the <b>Superintendent of Police</b> concerned <span class="cite c1">1</span>.</p>
        <p id="s3-p3" data-layout-allow-overlap>You can also apply to a Magistrate, supported by an affidavit <span class="cite c2">2</span>.</p>
      </div>
      <div id="s3-srct">{ic("book", 18, 2)}SOURCES</div>
      <div id="s3-src1" class="s3-src" style="left:412px"><div class="n">1</div><div><b>BNSS s.173 · Information in cognizable cases</b><span>Bharatiya Nagarik Suraksha Sanhita, 2023</span></div></div>
      <div id="s3-src2" class="s3-src" style="left:990px"><div class="n">2</div><div><b>BNSS s.175 · Power to investigate</b><span>Bharatiya Nagarik Suraksha Sanhita, 2023</span></div></div>
      <div id="s3-comp">
        <div id="s3-ph">Type your legal question… (Enter to send, Shift+Enter for a new line)</div>
        <div id="s3-typed">{typed}</div>
        <div id="s3-mic">{ic("mic", 26, 2)}</div>
        <div id="s3-send">{ic("send", 24, 2)}</div>
      </div>
      <div id="s3-doc" data-layout-allow-overflow data-layout-allow-occlusion>
        <div class="k">OFFICIAL TEXT · BNSS · SECTION 173</div>
        <h3>Information in cognizable cases</h3>
        <div class="a">Bharatiya Nagarik Suraksha Sanhita, 2023</div>
        <div class="tx">
          <p>(1) Every information relating to the commission of a cognizable offence, irrespective of the area where the offence is committed, may be given … to an officer in charge of a police station…</p>
          <p><span id="s3-mark">(4) Any person aggrieved by a refusal … to record the information … may send the substance of such information, in writing and by post, to the Superintendent of Police concerned…</span></p>
        </div>
        <div class="src">{ic("check", 18, 2.4)}Official text · India Code</div>
      </div>
      <div id="s3-dd">
        <div id="s3-hl"></div>
        {"".join(f'<div class="s3-opt" style="position:relative">{l}</div>' for l in langs)}
      </div>
    </div>
    <svg id="s3-cur" class="cursor" viewBox="0 0 24 24">{CURSOR}</svg>"""
    # typing: 5.35 -> 7.35 ("Police refused to register your FIR?")
    t0, t1 = 5.35, 7.25
    step = (t1 - t0) / len(QUESTION)
    typing = "\n".join(f'    tl.set("#s3-typed .c:nth-child({i + 1})", {{ opacity: 1 }}, {t0 + i * step:.3f});' for i in range(len(QUESTION)))
    # app coords: window at (144,214); send button centre ~ (144+348+1236-38, 214+700+35)
    js = header_js("s3") + f"""    tl.fromTo("#s3-app", {{ opacity: 0, y: 40, scale: 0.98 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.9, ease: "expo.out" }}, 0.3);
    tl.set(["#s3-user", "#s3-av", "#s3-dots", "#s3-ans p", "#s3-srct", "#s3-src1", "#s3-src2", "#s3-doc", "#s3-dd"], {{ opacity: 0 }}, 0);
    // "in English, Hindi or any Indian language": the language menu opens and walks the options
    tl.fromTo("#s3-dd", {{ opacity: 0, scaleY: 0.92 }}, {{ opacity: 1, scaleY: 1, duration: 0.3, ease: "power3.out", immediateRender: false }}, 2.15);
    tl.fromTo("#s3-hl", {{ y: 0 }}, {{ y: 40, duration: 0.3, ease: "power3.inOut" }}, 2.25);
    tl.to("#s3-hl", {{ y: 80, duration: 0.3, ease: "power3.inOut" }}, 3.05);
    tl.to("#s3-hl", {{ y: 0, duration: 0.45, ease: "power3.inOut" }}, 4.1);
    tl.to("#s3-dd", {{ opacity: 0, scaleY: 0.95, duration: 0.22, ease: "power2.in" }}, 4.85);
    // the question types into the composer
    tl.to("#s3-ph", {{ opacity: 0, duration: 0.12 }}, 5.25);
{typing}
    tl.fromTo("#s3-cur", {{ x: 1300, y: 640, opacity: 0 }}, {{ x: 1300, y: 640, opacity: 1, duration: 0.1 }}, 6.88);
    tl.to("#s3-cur", {{ x: {144 + 348 + 1236 - 46}, y: {214 + 700 + 30}, duration: 0.55, ease: "power2.inOut" }}, 7.0);
    tl.to("#s3-send", {{ scale: 0.9, duration: 0.08, ease: "power2.in" }}, 7.6);
    tl.to("#s3-send", {{ scale: 1, duration: 0.3, ease: "power3.out" }}, 7.68);
    tl.to("#s3-typed", {{ opacity: 0, duration: 0.15 }}, 7.75);
    tl.fromTo("#s3-user", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out", immediateRender: false }}, 7.8);
    tl.to("#s3-cur", {{ opacity: 0, duration: 0.25 }}, 7.9);
    tl.fromTo("#s3-av", {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.4)", immediateRender: false }}, 8.15);
    tl.fromTo("#s3-dots", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.15, immediateRender: false }}, 8.2);
    tl.fromTo("#s3-dots i", {{ y: 0 }}, {{ y: -6, duration: 0.18, stagger: 0.09, ease: "power1.inOut", yoyo: true, repeat: 1 }}, 8.2);
    tl.to("#s3-dots", {{ opacity: 0, duration: 0.1 }}, 8.62);
    // "The answer cites the exact section": the answer streams in line by line
    tl.fromTo("#s3-p1", {{ opacity: 1, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 1.0, ease: "steps(4)", immediateRender: false }}, 8.65);
    tl.fromTo("#s3-p2", {{ opacity: 1, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 0.9, ease: "steps(4)", immediateRender: false }}, 9.65);
    tl.fromTo("#s3-p3", {{ opacity: 1, clipPath: "inset(0 0 100% 0)" }}, {{ opacity: 1, clipPath: "inset(0 0 0% 0)", duration: 0.45, ease: "steps(2)", immediateRender: false }}, 10.55);
    tl.fromTo("#s3-srct", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, immediateRender: false }}, 10.95);
    tl.fromTo("#s3-src1", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out", immediateRender: false }}, 11.05);
    tl.fromTo("#s3-src2", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out", immediateRender: false }}, 11.2);
    // "every claim links back to the official text": click source 1 -> its citations light up -> the section opens
    tl.fromTo("#s3-cur", {{ x: 1100, y: 920 }}, {{ x: {144 + 412 + 330}, y: {214 + 490 + 46}, opacity: 1, duration: 0.6, ease: "power2.inOut", immediateRender: false }}, 11.75);
    tl.to("#s3-src1", {{ scale: 0.97, duration: 0.08, ease: "power2.in" }}, 12.4);
    tl.to("#s3-src1", {{ scale: 1, borderColor: "{NAVY}", backgroundColor: "{INFO_SOFT}", duration: 0.3, ease: "power3.out" }}, 12.48);
    tl.to("#s3-ans .c1", {{ backgroundColor: "{NAVY}", color: "#ffffff", duration: 0.25, stagger: 0.08, ease: "power2.out" }}, 12.5);
    tl.to("#s3-cur", {{ opacity: 0, duration: 0.25 }}, 12.75);
    tl.fromTo("#s3-doc", {{ opacity: 1, x: 660 }}, {{ opacity: 1, x: 0, duration: 0.75, ease: "expo.out", immediateRender: false }}, 12.7);
    tl.to("#s3-mark", {{ backgroundSize: "100% 100%", boxShadow: "inset 0 -3px 0 rgba(200,120,26,1)", duration: 0.9, ease: "power2.inOut" }}, 13.45);
"""
    return scene_file("s3", css, body, js, DEVA_FACE)


# ================================================================ S4 — Grounded by design
def s4():
    css = f"""
.s4-node{{top:262px;height:206px;padding:24px 26px;display:flex;flex-direction:column;gap:10px}}
.s4-ib{{width:52px;height:52px;border-radius:14px;background:{INFO_SOFT};color:{NAVY};display:flex;align-items:center;justify-content:center}}
.s4-node b{{font-size:27px;letter-spacing:-.01em;white-space:nowrap}}
.s4-node span{{font-size:19px;color:{INK2};line-height:1.35}}
.s4-chips{{display:flex;flex-wrap:wrap;gap:8px}}
.s4-chip{{height:36px;padding:0 14px;border-radius:999px;background:{SURF2};border:2px solid {BORDER};font-size:17px;font-weight:700;color:{INK};display:flex;align-items:center;white-space:nowrap}}
.s4-wire{{position:absolute;left:0;top:0;width:1920px;height:1080px;overflow:visible}}
.s4-wire path{{fill:none;stroke:{NAVY2};stroke-width:3;stroke-linecap:round;stroke-dasharray:1}}
.s4-tile{{top:512px;width:384px;height:196px;padding:26px 30px;display:flex;flex-direction:column;justify-content:center;gap:6px}}
.s4-num{{font-family:'EB Garamond',serif;font-weight:600;font-size:86px;line-height:1;color:{NAVY};letter-spacing:-.01em}}
.s4-lab{{font-size:21px;color:{INK2};white-space:nowrap}}
#s4-chk{{left:144px;top:748px;width:1632px;height:206px;padding:30px 40px}}
#s4-chk .t{{position:absolute;left:40px;top:34px;font-size:27px;font-weight:700;white-space:nowrap}}
#s4-chk .d{{position:absolute;left:40px;top:76px;width:540px;font-size:20px;line-height:1.4;color:{INK2}}}
.s4-cit{{position:absolute;top:58px;height:60px;display:flex;align-items:center;gap:10px;padding:0 20px;border-radius:14px;font-size:21px;font-weight:700;white-space:nowrap;border:2px solid}}
.s4-ok{{background:{OK_SOFT};border-color:#a8d5b6;color:{OK}}}
.s4-q{{background:#fdf1dc;border-color:#e9c27f;color:{SAFF_D}}}
#s4-strike{{position:absolute;left:14px;right:14px;top:28px;height:3px;background:{DANGER};transform-origin:0 50%}}
#s4-drop{{position:absolute;top:136px;height:38px;display:flex;align-items:center;gap:8px;padding:0 16px;border-radius:999px;background:{DANGER};color:#fff;font-weight:700;font-size:17px;letter-spacing:.06em;white-space:nowrap}}
#s4-ret{{position:absolute;left:640px;top:138px;font-size:17px;color:{MUTED};white-space:nowrap}}
"""
    stats = [("5,254", 5254, "sections & articles"), ("1,256", 1256, "old → new code mappings"),
             ("71", 71, "landmark judgments"), ("70", 70, "how-to guides")]
    body = f"""    <div id="s4-kick" class="kick">03 · GROUNDED IN THE OFFICIAL TEXT</div>
    <div id="s4-h1" class="h1">{words("Retrieval first. Then the answer.")}</div>
    <svg class="s4-wire" viewBox="0 0 1920 1080">
      <path id="s4-w0" pathLength="1" d="M426 365 H494"/><path id="s4-w1" pathLength="1" d="M780 365 H848"/><path id="s4-w2" pathLength="1" d="M1374 365 H1442"/>
    </svg>
    <div id="s4-n0" class="card s4-node" style="left:144px;width:280px"><div class="s4-ib">{ic("msg", 28)}</div><b>Your question</b><span>In any Indian language</span></div>
    <div id="s4-n1" class="card s4-node" style="left:498px;width:280px"><div class="s4-ib">{ic("shield", 28)}</div><b>PII redaction</b><span>Personal identifiers removed first</span></div>
    <div id="s4-n2" class="card s4-node" style="left:852px;width:520px"><div class="s4-ib">{ic("search", 28)}</div><b>Hybrid retrieval</b>
      <div class="s4-chips"><div class="s4-chip">Exact citation + old/new mapping</div><div class="s4-chip">BM25</div><div class="s4-chip">Embeddings</div><div class="s4-chip">RRF</div></div></div>
    <div id="s4-n3" class="card s4-node" style="left:1446px;width:330px"><div class="s4-ib" style="background:{OK_SOFT};color:{OK}">{ic("check", 28, 2.4)}</div><b>Cited answer</b><span>Each claim cites its source</span></div>
""" + "".join(
        f'    <div id="s4-t{i}" class="card s4-tile" style="left:{144 + i * 416}px"><div id="s4-v{i}" class="s4-num">0</div><div class="s4-lab">{lab}</div></div>\n'
        for i, (_, _, lab) in enumerate(stats)) + f"""    <div id="s4-chk" class="card">
      <div class="t">Citation check</div>
      <div class="d">The model may only cite sources it was given. Anything else is removed.</div>
      <div id="s4-c0" class="s4-cit s4-ok" style="left:640px">{ic("check", 22, 2.6)}[1] BNSS s.173</div>
      <div id="s4-c1" class="s4-cit s4-ok" style="left:905px">{ic("check", 22, 2.6)}[2] BNSS s.175</div>
      <div id="s4-c2" class="s4-cit s4-q" style="left:1170px"><span id="s4-qi">{ic("alert", 22, 2.2)}</span>[7] not in sources<div id="s4-strike"></div></div>
      <div id="s4-ret">Retrieved for this question: sources [1]–[5]</div>
      <div id="s4-drop" style="left:1170px">{ic("x", 18, 3)}DROPPED</div>
    </div>"""
    js = header_js("s4") + """    // "Under the hood, retrieval comes first": the pipeline draws left to right
    tl.fromTo("#s4-n0", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 0.55);
    tl.fromTo("#s4-w0", { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.3, ease: "power2.inOut" }, 0.85);
    tl.fromTo("#s4-n1", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 1.0);
    tl.fromTo("#s4-w1", { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.3, ease: "power2.inOut" }, 1.3);
    tl.fromTo("#s4-n2", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 1.42);
    tl.fromTo("#s4-n2 .s4-chip", { opacity: 0, scale: 0.9 }, { opacity: 1, scale: 1, duration: 0.35, stagger: 0.1, ease: "back.out(1.6)" }, 1.75);
    tl.fromTo("#s4-w2", { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.3, ease: "power2.inOut" }, 2.15);
    tl.fromTo("#s4-n3", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 2.3);
"""
    # stat tiles on: "five thousand" 3.25 / "twelve hundred" 6.13 / "seventy-one" 8.13 / guides 9.0
    for i, (t, (_, val, _)) in enumerate(zip([3.25, 6.13, 8.13, 9.0], stats)):
        js += f"""    tl.fromTo("#s4-t{i}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, {t});
    (function () {{ const o = {{ v: 0 }}; const el = document.querySelector("#s4-v{i}");
      tl.to(o, {{ v: {val}, duration: {1.3 if val > 100 else 0.9}, ease: "power2.out", onUpdate: () => {{ el.textContent = Math.round(o.v).toLocaleString("en-IN"); }} }}, {t + 0.1}); }})();
"""
    js += """    // "If the model cites a source it was never given, that citation is dropped."
    tl.fromTo("#s4-chk", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 10.55);
    tl.fromTo("#s4-c0", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }, 10.95);
    tl.fromTo("#s4-c1", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }, 11.25);
    tl.fromTo("#s4-ret", { opacity: 0 }, { opacity: 1, duration: 0.4 }, 11.4);
    tl.fromTo("#s4-c2", { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }, 11.75);
    tl.fromTo("#s4-strike", { scaleX: 0 }, { scaleX: 1, duration: 0.3, ease: "power3.inOut" }, 13.2);
    tl.to("#s4-c2", { backgroundColor: "#fbe7e6", borderColor: "#e8a9a8", color: "#b4302f", duration: 0.25, ease: "power2.out" }, 13.2);
    tl.to("#s4-c2", { opacity: 0.55, y: 6, duration: 0.5, ease: "power2.out" }, 13.55);
    tl.fromTo("#s4-drop", { opacity: 0, y: -8, scale: 0.9 }, { opacity: 1, y: 0, scale: 1, duration: 0.45, ease: "back.out(1.6)" }, 13.4);
"""
    return scene_file("s4", css, body, js)


# ================================================================ S5 — converter
def s5():
    css = f"""
#s5-win{{left:144px;top:214px;width:1632px;height:800px}}
.s5-tab{{position:absolute;top:28px;height:46px;padding:0 20px;border-radius:12px;display:flex;align-items:center;font-size:19px;font-weight:700;color:{INK2};background:{SURF2};border:2px solid {BORDER};white-space:nowrap}}
.s5-tab.on{{background:{NAVY};border-color:{NAVY};color:#fff}}
.s5-lab{{position:absolute;font-size:15px;font-weight:700;letter-spacing:.1em;color:{MUTED};white-space:nowrap}}
#s5-ta{{position:absolute;left:40px;top:138px;width:760px;height:452px;border:2px solid {BORDER2};border-radius:14px;background:#fff;padding:26px 28px}}
#s5-ph{{font-size:20px;color:{MUTED}}}
#s5-txt{{position:absolute;left:28px;top:24px;width:700px;font-size:23px;line-height:1.62;color:{INK}}}
#s5-fir{{display:inline-flex;align-items:center;height:32px;padding:0 12px;border-radius:999px;background:{SAFF_SOFT};color:{SAFF_D};font-size:14px;font-weight:700;letter-spacing:.08em;margin-bottom:12px}}
.s5-c{{padding:1px 4px;border-radius:6px;background-image:linear-gradient(#f9dfb8,#f9dfb8);background-repeat:no-repeat;background-size:0% 100%;font-weight:700}}
#s5-btn{{position:absolute;left:40px;top:616px;height:64px;padding:0 26px;border-radius:14px;background:{NAVY};color:#fff;font-size:22px;font-weight:700;display:flex;align-items:center;gap:12px;box-shadow:0 10px 24px rgba(31,58,107,.28)}}
#s5-found{{position:absolute;left:840px;top:104px;display:flex;align-items:center;gap:10px;font-size:15px;font-weight:700;letter-spacing:.1em;color:{MUTED}}}
#s5-cnt{{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:8px;background:{INFO_SOFT};color:{INFO};font-size:16px}}
.s5-row{{position:absolute;left:840px;width:752px;height:96px;border:2px solid {BORDER};border-radius:16px;background:#fff;display:flex;align-items:center;gap:18px;padding:0 24px}}
.s5-old{{position:relative;height:46px;padding:0 16px;border-radius:10px;background:{SURF2};color:{INK2};font-size:21px;font-weight:700;display:flex;align-items:center;white-space:nowrap}}
.s5-old i{{position:absolute;left:10px;right:10px;top:22px;height:2px;background:{INK2};transform-origin:0 50%;display:block}}
.s5-new{{height:46px;padding:0 16px;border-radius:10px;background:{NAVY};color:#fff;font-size:21px;font-weight:700;display:flex;align-items:center;white-space:nowrap}}
.s5-ttl{{font-size:22px;font-weight:700;color:{INK};white-space:nowrap}}
.s5-ar{{color:{SAFF}}}
#s5-cor{{position:absolute;left:840px;top:480px;width:752px;height:200px;border:2px dashed #e9c27f;border-radius:16px;background:#fffaf2;padding:22px 24px}}
#s5-cor .b{{display:inline-flex;align-items:center;gap:8px;height:34px;padding:0 14px;border-radius:999px;background:{SAFF_SOFT};color:{SAFF_D};font-size:15px;font-weight:700;letter-spacing:.08em}}
#s5-cor .m{{display:flex;align-items:center;gap:14px;margin-top:16px}}
#s5-cor .n{{margin-top:12px;font-size:20px;color:{INK2};white-space:nowrap}}
"""
    rows = [("IPC 420", "BNS 318", "Cheating"), ("IPC 406", "BNS 316", "Criminal breach of trust"),
            ("IPC 506", "BNS 351", "Criminal intimidation")]
    body = f"""    <div id="s5-kick" class="kick">04 · IPC → BNS CONVERTER</div>
    <div id="s5-h1" class="h1">{words("Old citations. New sections.")}</div>
    <div id="s5-win" class="card">
      <div class="s5-tab" style="left:40px">Convert a section</div>
      <div class="s5-tab on" style="left:258px">Convert a document</div>
      <div class="s5-tab" style="left:500px">Full table</div>
      <div class="s5-lab" style="left:40px;top:108px">DOCUMENT TEXT</div>
      <div id="s5-ta">
        <div id="s5-ph">Paste an FIR, charge sheet or order…</div>
        <div id="s5-txt"><div id="s5-fir">FIR · ILLUSTRATIVE EXAMPLE</div><br/>The complainant states that the accused took an advance of ₹2,40,000 for a flat that was never delivered, kept the money, and threatened the complainant when asked to return it. Case registered u/s <span id="s5-c0" class="s5-c">420</span>, <span id="s5-c1" class="s5-c">406</span>, <span id="s5-c2" class="s5-c">506</span> IPC.</div>
      </div>
      <div id="s5-btn">{ic("lr", 24)}Convert citations</div>
      <div id="s5-found">CITATIONS FOUND <span id="s5-cnt">3</span></div>
""" + "".join(
        f'      <div id="s5-r{i}" class="s5-row" style="top:{146 + i * 108}px"><div class="s5-old">{o}<i id="s5-s{i}"></i></div><span class="s5-ar">{ic("arrow", 26, 2.4)}</span><div class="s5-new">{n}</div><div class="s5-ttl">{t}</div></div>\n'
        for i, (o, n, t) in enumerate(rows)) + f"""      <div id="s5-cor"><div class="b">{ic("check", 16, 3)}CORRECTED MAPPING</div>
        <div class="m"><div class="s5-old">IPC 124A</div><span class="s5-ar">{ic("arrow", 26, 2.4)}</span><div class="s5-new">BNS 152</div></div>
        <div class="n">Sedition is not retained as such.</div></div>
    </div>
    <svg id="s5-cur" class="cursor" viewBox="0 0 24 24">{CURSOR}</svg>"""
    js = header_js("s5") + f"""    tl.fromTo("#s5-win", {{ opacity: 0, y: 40, scale: 0.98 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.9, ease: "expo.out" }}, 0.3);
    tl.set(["#s5-txt", "#s5-found", "#s5-r0", "#s5-r1", "#s5-r2", "#s5-cor"], {{ opacity: 0 }}, 0);
    // "Paste an FIR"
    tl.to("#s5-ph", {{ opacity: 0, duration: 0.1 }}, 2.75);
    tl.fromTo("#s5-txt", {{ opacity: 0, y: 8 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power3.out", immediateRender: false }}, 2.8);
    tl.fromTo("#s5-ta", {{ borderColor: "{BORDER2}" }}, {{ borderColor: "{NAVY2}", duration: 0.2, yoyo: true, repeat: 1 }}, 2.8);
    tl.fromTo("#s5-cur", {{ x: 900, y: 760, opacity: 0 }}, {{ x: 900, y: 760, opacity: 1, duration: 0.15, immediateRender: false }}, 3.08);
    tl.to("#s5-cur", {{ x: {144 + 40 + 150}, y: {214 + 616 + 34}, duration: 0.6, ease: "power2.inOut" }}, 3.25);
    tl.to("#s5-btn", {{ scale: 0.94, duration: 0.08, ease: "power2.in" }}, 3.9);
    tl.to("#s5-btn", {{ scale: 1, duration: 0.3, ease: "power3.out" }}, 3.98);
    tl.to("#s5-cur", {{ opacity: 0, duration: 0.25 }}, 4.3);
    // "every IPC citation is converted to its new BNS section"
    tl.to(["#s5-c0", "#s5-c1", "#s5-c2"], {{ backgroundSize: "100% 100%", duration: 0.25, stagger: 0.15, ease: "power2.out" }}, 4.1);
    tl.fromTo("#s5-found", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, immediateRender: false }}, 4.3);
"""
    for i, t in enumerate([4.45, 5.15, 5.85]):
        js += f"""    tl.fromTo("#s5-r{i}", {{ opacity: 0, x: 40 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out", immediateRender: false }}, {t});
    tl.fromTo("#s5-s{i}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.3, ease: "power2.inOut" }}, {t + 0.35});
"""
    js += """    tl.fromTo("#s5-cor", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out", immediateRender: false }, 7.1);
"""
    return scene_file("s5", css, body, js)


# ================================================================ S6 — for the courtroom
def s6():
    css = f"""
.s6-p{{top:244px;width:512px;height:752px;padding:28px 30px}}
.s6-hd{{display:flex;align-items:center;gap:14px}}
.s6-ib{{width:54px;height:54px;border-radius:14px;display:flex;align-items:center;justify-content:center;flex:none}}
.s6-hd b{{display:block;font-size:26px;white-space:nowrap}}
.s6-hd span{{display:block;font-size:17px;color:{INK2};white-space:nowrap}}
.s6-say{{position:absolute;left:30px;width:452px}}
.s6-who{{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:700;letter-spacing:.08em;white-space:nowrap}}
.s6-who i{{width:12px;height:12px;border-radius:50%;display:block}}
.s6-bub{{margin-top:8px;padding:14px 18px;border-radius:14px;font-size:19px;line-height:1.42;color:{INK}}}
.s6-foot{{position:absolute;left:30px;bottom:28px;display:flex;flex-direction:column;gap:10px}}
.s6-tabs{{position:absolute;left:30px;top:124px;width:452px}}
.s6-tab{{display:flex;align-items:center;gap:12px;height:46px;padding:0 16px;border-radius:10px;font-size:19px;color:{INK2};margin-bottom:4px;white-space:nowrap;border:2px solid transparent}}
.s6-tab.on{{background:{INFO_SOFT};color:{NAVY};font-weight:700;border-color:#c9d9f1}}
.s6-tab em{{font-style:normal;margin-left:auto;font-size:14px;font-weight:700;color:{MUTED}}}
#s6-adv{{position:absolute;left:30px;top:452px;width:452px;border-radius:14px;background:#fffaf2;border:2px dashed #e9c27f;padding:16px 18px}}
#s6-adv .k{{font-size:14px;font-weight:700;letter-spacing:.1em;color:{SAFF_D}}}
#s6-adv .x{{margin-top:6px;font-size:18px;color:{INK2};line-height:1.4}}
#s6-dec{{position:absolute;left:30px;top:616px;font-family:'EB Garamond',serif;font-weight:600;font-size:40px;color:{NAVY};white-space:nowrap}}
#s6-ring{{position:absolute;left:30px;top:126px;width:200px;height:200px}}
#s6-ring circle{{fill:none;stroke-width:16}}
#s6-score{{position:absolute;left:30px;top:170px;width:200px;text-align:center;font-family:'EB Garamond',serif;font-weight:600;font-size:66px;line-height:1;color:{INK}}}
#s6-sl{{position:absolute;left:30px;top:244px;width:200px;text-align:center;font-size:15px;font-weight:700;letter-spacing:.08em;color:{MUTED}}}
#s6-ct{{position:absolute;left:254px;top:150px;width:228px;font-size:18px;color:{INK2};line-height:1.4}}
#s6-ct b{{display:block;font-size:15px;letter-spacing:.08em;color:{MUTED};margin-bottom:4px}}
#s6-miss{{position:absolute;left:30px;top:356px;width:452px;border-radius:14px;background:{DANGER_SOFT};border:2px solid #efc0bf;padding:18px 20px}}
#s6-miss .k{{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:700;color:{DANGER};white-space:nowrap}}
.s6-mi{{display:flex;align-items:center;gap:10px;margin-top:10px;font-size:19px;color:{INK};white-space:nowrap}}
.s6-mi .ic{{color:{DANGER}}}
#s6-risk{{position:absolute;left:30px;top:586px;width:452px;height:84px;border-radius:14px;border:2px solid {BORDER};display:flex;align-items:center;justify-content:space-between;padding:0 20px;font-size:21px;font-weight:700;white-space:nowrap}}
#s6-high{{height:42px;padding:0 18px;border-radius:999px;background:{DANGER};color:#fff;display:flex;align-items:center;font-size:19px;letter-spacing:.04em}}
"""
    says = [("ADVOCATE A", NAVY, INFO_SOFT, "Under NI Act s.139, the cheque is presumed to be for a debt or liability."),
            ("ADVOCATE B", SAFF_D, SAFF_SOFT, "That presumption is rebuttable. The loan itself is disputed."),
            ("JUDGE", INK, SURF2, "Counsel, what shows the loan was actually advanced?")]
    tabs = ["Summary & issues", "Timeline", "Evidence map", "Contradictions", "Law & precedents", "Recommendation"]
    circ = 2 * 3.14159265 * 84
    body = f"""    <div id="s6-kick" class="kick">05 · FOR ADVOCATES, JUDGES AND COURTS</div>
    <div id="s6-h1" class="h1">{words("From rehearsal to the bench.")}</div>
    <div id="s6-tag" class="tag" style="right:144px;top:140px">ILLUSTRATIVE CASE</div>
    <div id="s6-pa" class="card s6-p" style="left:144px">
      <div class="s6-hd"><div class="s6-ib" style="background:{INFO_SOFT};color:{NAVY}">{ic("swords", 28)}</div><div><b>Courtroom simulation</b><span>Rehearse a hearing before it happens</span></div></div>
""" + "".join(
        f'      <div id="s6-a{i}" class="s6-say" style="top:{124 + i * 150}px"><div class="s6-who" style="color:{c}"><i style="background:{c}"></i>{w}</div><div class="s6-bub" style="background:{bg}">{t}</div></div>\n'
        for i, (w, c, bg, t) in enumerate(says)) + f"""      <div id="s6-af" class="s6-foot">
        <div class="pill" style="background:{SURF2};color:{INK2}">{ic("lock", 18)}Private brief for each side</div>
        <div class="pill" style="background:{OK_SOFT};color:{OK}">{ic("check", 18, 2.6)}Independent evaluation</div>
      </div>
    </div>
    <div id="s6-pb" class="card s6-p" style="left:704px">
      <div class="s6-hd"><div class="s6-ib" style="background:{INFO_SOFT};color:{NAVY}">{ic("gavel", 28)}</div><div><b>Judge assistant</b><span>A neutral bench brief from the case file</span></div></div>
      <div class="s6-tabs">""" + "".join(
        f'<div class="s6-tab{" on" if i == 0 else ""}">{t}<em>{i + 1:02d}</em></div>' for i, t in enumerate(tabs)) + f"""</div>
      <div id="s6-adv"><div class="k">SUGGESTED OUTCOME (ADVISORY)</div><div class="x">Reasoning path and confidence, for the bench to weigh.</div></div>
      <div id="s6-dec">The judge decides.</div>
    </div>
    <div id="s6-pc" class="card s6-p" style="left:1264px">
      <div class="s6-hd"><div class="s6-ib" style="background:{INFO_SOFT};color:{NAVY}">{ic("clip", 28)}</div><div><b>Case readiness</b><span>Checked before the hearing</span></div></div>
      <svg id="s6-ring" viewBox="0 0 200 200"><circle cx="100" cy="100" r="84" stroke="#efede6"/><circle id="s6-arc" cx="100" cy="100" r="84" stroke="#e0a21a" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ:.1f}" transform="rotate(-90 100 100)"/></svg>
      <div id="s6-score">0</div>
      <div id="s6-sl">READINESS</div>
      <div id="s6-ct"><b>CASE TYPE</b>Cheque bounce complaint (NI Act s.138)</div>
      <div id="s6-miss"><div class="k">{ic("alert", 24, 2.2)}Missing critical documents</div>
        <div id="s6-m0" class="s6-mi">{ic("x", 20, 2.6)}Statutory demand notice</div>
        <div id="s6-m1" class="s6-mi">{ic("x", 20, 2.6)}Proof of service of the notice</div></div>
      <div id="s6-risk">Adjournment risk <div id="s6-high">HIGH</div></div>
    </div>"""
    js = header_js("s6") + """    tl.fromTo("#s6-tag", { opacity: 0 }, { opacity: 1, duration: 0.5 }, 0.6);
    // "advocates rehearse a hearing with AI advocates and an AI judge"
    tl.fromTo("#s6-pa", { opacity: 0, y: 50 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }, 1.1);
    tl.fromTo("#s6-a0", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 1.75);
    tl.fromTo("#s6-a1", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 3.0);
    tl.fromTo("#s6-a2", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 4.4);
    tl.fromTo("#s6-af .pill", { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.45, stagger: 0.15, ease: "expo.out" }, 5.1);
    // "Judges get a neutral bench brief"
    tl.fromTo("#s6-pb", { opacity: 0, y: 50 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }, 6.0);
    tl.fromTo("#s6-pb .s6-tab", { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: 0.4, stagger: 0.07, ease: "expo.out" }, 6.3);
    tl.fromTo("#s6-adv", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 6.9);
    tl.fromTo("#s6-dec", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.35, ease: "power2.out" }, 7.35);
    // "the readiness check flags missing documents before they turn into an adjournment"
    tl.fromTo("#s6-pc", { opacity: 0, y: 50 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }, 8.4);
"""
    js += f"""    tl.fromTo("#s6-arc", {{ strokeDashoffset: {circ:.1f} }}, {{ strokeDashoffset: {circ * (1 - 0.68):.1f}, duration: 1.3, ease: "power2.out" }}, 8.75);
    (function () {{ const o = {{ v: 0 }}; const el = document.querySelector("#s6-score");
      tl.to(o, {{ v: 68, duration: 1.3, ease: "power2.out", onUpdate: () => {{ el.textContent = Math.round(o.v); }} }}, 8.75); }})();
    tl.fromTo("#s6-miss", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }}, 9.55);
    tl.fromTo("#s6-m0", {{ opacity: 0, x: -12 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "expo.out" }}, 9.95);
    tl.fromTo("#s6-m1", {{ opacity: 0, x: -12 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "expo.out" }}, 10.35);
    tl.fromTo("#s6-risk", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }}, 11.0);
    tl.fromTo("#s6-high", {{ opacity: 0, scale: 0.7 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "back.out(1.8)" }}, 11.6);
"""
    return scene_file("s6", css, body, js)


# ================================================================ S7 — end card
def s7():
    css = LOGO_CSS + f"""
#s7-name{{top:398px;font-size:124px}}
#s7-deva{{top:544px;font-size:42px}}
#s7-tag{{position:absolute;left:0;top:628px;width:1920px;text-align:center;font-family:'EB Garamond',serif;font-weight:600;font-size:52px;color:{INK};white-space:nowrap}}
#s7-tag .acc{{color:{SAFF_D}}}
#s7-rule{{position:absolute;left:900px;top:730px;width:120px;height:3px;background:{SAFF};transform-origin:50% 50%}}
#s7-dis{{position:absolute;left:0;top:764px;width:1920px;text-align:center;font-size:24px;color:{INK2};white-space:nowrap}}
#s7-help{{position:absolute;left:0;top:812px;width:1920px;display:flex;justify-content:center;gap:16px}}
.s7-h{{display:flex;align-items:center;gap:10px;height:50px;padding:0 22px;border-radius:999px;background:#fff;border:2px solid {BORDER};font-size:21px;color:{INK2};white-space:nowrap}}
.s7-h b{{color:{NAVY}}}
#s7-cred{{position:absolute;left:0;top:990px;width:1920px;text-align:center;font-size:16px;color:{MUTED};white-space:nowrap}}
"""
    body = logo_block("s7", 280) + f"""    <div id="s7-name" class="name">{letters("Nyay Sahayak")}</div>
    <div id="s7-deva" class="deva">न्याय सहायक</div>
    <div id="s7-tag"><span class="w">Indian</span> <span class="w">law,</span> <span class="w">explained</span> <span class="w">and</span> <span class="w acc">cited.</span></div>
    <div id="s7-rule"></div>
    <div id="s7-dis">General legal information, not legal advice.</div>
    <div id="s7-help"><div class="s7-h">Free legal aid <b>15100</b></div><div class="s7-h">Emergency <b>112</b></div></div>
    <div id="s7-cred">Music: Sascha Ende, ende.app (CC BY 4.0) · Voice: Kokoro</div>"""
    js = """    // beat-locked: 80.75s (strong cue) - end card lands on the cut
    tl.fromTo("#s7-glow", { opacity: 0, scale: 0.6 }, { opacity: 0.8, scale: 1, duration: 0.9, ease: "expo.out" }, 0);
    tl.fromTo("#s7-disc", { opacity: 0, scale: 1.25, filter: "blur(10px)" }, { opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.7, ease: "expo.out" }, 0.02);
    tl.fromTo("#s7-name .l", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.28, stagger: 0.045, ease: "power3.out" }, 0.6);  // "Nyay Sahayak"
    tl.fromTo("#s7-deva", { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }, 1.3);
    tl.fromTo("#s7-tag .w", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, stagger: 0.13, ease: "power2.out" }, 2.0);  // "Indian law, explained and cited."
    tl.fromTo("#s7-rule", { scaleX: 0 }, { scaleX: 1, duration: 0.6, ease: "power3.inOut" }, 3.6);
    tl.fromTo("#s7-dis", { opacity: 0 }, { opacity: 1, duration: 0.6, ease: "power2.out" }, 3.9);
    tl.fromTo("#s7-help .s7-h", { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.5, stagger: 0.12, ease: "expo.out" }, 4.3);
    tl.fromTo("#s7-cred", { opacity: 0 }, { opacity: 1, duration: 0.6 }, 4.9);
"""
    js += _shift_glow(glow_js("s7", "s7", "#s7-glow"), 1.0)
    return scene_file("s7", css, body, js, DEVA_FACE)


# ================================================================ index.html
SFX_LEN = {"casino/card-place-1.ogg": 0.68, "casino/card-place-2.ogg": 0.45, "casino/card-slide-1.ogg": 0.6,
           "casino/card-slide-3.ogg": 0.59, "impact/impactBell_heavy_000.ogg": 1.48, "interface/bong_001.ogg": 0.12,
           "interface/click_003.ogg": 0.01, "interface/drop_001.ogg": 0.1, "interface/drop_002.ogg": 0.19,
           "ui/click2.ogg": 0.05, "ui/rollover2.ogg": 0.05}


def sfx(id_, t, src, vol, dur):
    dur = min(dur, SFX_LEN.get(src, dur))
    return f'    <audio id="{id_}" data-start="{t:.2f}" data-duration="{dur}" data-track-index="11" data-volume="{vol}" src="assets/sfx/{src}"></audio>'


def index():
    S = START
    keys = ["keyboard/keypress-003.wav", "keyboard/keypress-012.wav", "keyboard/keypress-021.wav",
            "keyboard/keypress-007.wav", "keyboard/keypress-018.wav", "keyboard/keypress-026.wav"]
    fx = [
        ("fx-s1-cards", S["s1"] + 4.55, "casino/card-slide-1.ogg", 0.35, 0.6),
        ("fx-s1-f0", S["s1"] + 6.85, "casino/card-place-1.ogg", 0.4, 0.4),
        ("fx-s1-f1", S["s1"] + 9.55, "casino/card-place-2.ogg", 0.4, 0.4),
        ("fx-s1-f2", S["s1"] + 11.65, "casino/card-place-1.ogg", 0.4, 0.4),
        ("fx-s2-logo", S["s2"] + 0.0, "interface/drop_001.ogg", 0.5, 0.6),
        ("fx-s3-dd", S["s3"] + 2.15, "ui/rollover2.ogg", 0.3, 0.3),
        ("fx-s3-send", S["s3"] + 7.6, "interface/click_003.ogg", 0.55, 0.1),
        ("fx-s3-src", S["s3"] + 11.05, "interface/drop_002.ogg", 0.32, 0.6),
        ("fx-s3-click", S["s3"] + 12.4, "ui/click2.ogg", 0.45, 0.1),
        ("fx-s3-doc", S["s3"] + 12.7, "casino/card-slide-3.ogg", 0.28, 0.6),
        ("fx-s4-t0", S["s4"] + 3.25, "interface/drop_001.ogg", 0.3, 0.6),
        ("fx-s4-t1", S["s4"] + 6.13, "interface/drop_002.ogg", 0.3, 0.6),
        ("fx-s4-t2", S["s4"] + 8.13, "interface/drop_001.ogg", 0.3, 0.6),
        ("fx-s4-drop", S["s4"] + 13.2, "ui/click2.ogg", 0.45, 0.1),
        ("fx-s5-paste", S["s5"] + 2.8, "interface/drop_002.ogg", 0.32, 0.6),
        ("fx-s5-btn", S["s5"] + 3.9, "interface/click_003.ogg", 0.55, 0.1),
        ("fx-s5-r0", S["s5"] + 4.45, "casino/card-place-1.ogg", 0.3, 0.4),
        ("fx-s5-r1", S["s5"] + 5.15, "casino/card-place-2.ogg", 0.3, 0.4),
        ("fx-s5-r2", S["s5"] + 5.85, "casino/card-place-1.ogg", 0.3, 0.4),
        ("fx-s6-pa", S["s6"] + 1.1, "casino/card-slide-1.ogg", 0.3, 0.6),
        ("fx-s6-pb", S["s6"] + 6.0, "casino/card-slide-3.ogg", 0.3, 0.6),
        ("fx-s6-pc", S["s6"] + 8.4, "casino/card-slide-1.ogg", 0.3, 0.6),
        ("fx-s6-risk", S["s6"] + 11.6, "impact/impactBell_heavy_000.ogg", 0.3, 1.5),
        ("fx-s7-title", S["s7"] + 0.6, "interface/bong_001.ogg", 0.45, 1.2),
    ]
    # key ticks while the question types (every ~4th character, rotating takes)
    for k in range(8):
        fx.append((f"fx-s3-key{k}", S["s3"] + 5.4 + k * 0.24, keys[k % len(keys)], 0.22, 0.2))
    fx.sort(key=lambda f: f[1])
    seg_w = (1632 - 6 * 12) / 7
    segs = "\n".join(
        f'    <div class="seg" style="left:{144 + i * (seg_w + 12):.1f}px;width:{seg_w:.1f}px"><div id="fill{i + 1}" class="fill"></div></div>'
        for i in range(7))
    hosts = "\n".join(
        f'    <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{st}" data-duration="{du}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080" style="position:absolute;left:0;top:0;width:1920px;height:1080px"></div>'
        for sid, st, du, _, _ in SCENES)
    vos = "\n".join(
        f'    <audio id="vo-{i + 1}" data-start="{st + off:.2f}" data-duration="{vd}" data-track-index="3" data-volume="1" src="assets/voice/scene{i + 1}.wav"></audio>'
        for i, (sid, st, du, off, vd) in enumerate(SCENES))
    auto = {"version": 1, "lanes": [{"target": "volume", "points": [
        {"t": 0, "v": 0}, {"t": 0.5, "v": 0.3}, {"t": 1.6, "v": 0.15}, {"t": 84.9, "v": 0.15},
        {"t": 85.8, "v": 0.3}, {"t": 87.6, "v": 0.3}, {"t": TOTAL, "v": 0}]}]}
    seams = ""
    for (a, _, _, _, _), (b, st, _, _, _) in zip(SCENES, SCENES[1:]):
        c = st
        seams += f"""      // SEAM {a}->{b}: cut-the-curve LEFT (cut @{c})
      tl.to("#{a}", {{ xPercent: -12, autoAlpha: 0, duration: 0.34, ease: "power3.in" }}, {c - 0.34:.2f});
      tl.set("#{a}", {{ autoAlpha: 0 }}, {c});
      tl.fromTo("#{b}", {{ xPercent: 10, autoAlpha: 0.35 }}, {{ xPercent: 0, autoAlpha: 1, duration: 0.42, ease: "power4.out", immediateRender: false }}, {c});
"""
    fills = "\n".join(
        f'      tl.fromTo("#fill{i + 1}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {du}, ease: "none" }}, {st});'
        for i, (sid, st, du, _, _) in enumerate(SCENES))
    others = json.dumps([s[0] for s in SCENES[1:]])
    html = f"""<!doctype html>
<html lang="en" data-composition-variables='[
  {{"id":"color-ground","type":"color","label":"Background","default":"{BG}"}},
  {{"id":"color-ink","type":"color","label":"Text","default":"{INK}"}},
  {{"id":"color-brand","type":"color","label":"Brand","default":"{NAVY}"}},
  {{"id":"color-accent","type":"color","label":"Accent","default":"{SAFF}"}}
]'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>Nyay Sahayak</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      html, body {{ margin:0; width:1920px; height:1080px; overflow:hidden; background:{BG}; }}
      #root {{ width:1920px; height:1080px; position:relative; background:var(--color-ground, {BG}); font-family:'Inter',sans-serif; overflow:hidden; }}
      #bg {{ position:absolute; inset:0; background:var(--color-ground, {BG}); }}
      #bgglow {{ position:absolute; left:1180px; top:-380px; width:1200px; height:1200px; border-radius:50%;
        background: radial-gradient(circle, rgba(200,120,26,.13), rgba(200,120,26,0) 62%); }}
      #bgglow2 {{ position:absolute; left:-520px; top:560px; width:1100px; height:1100px; border-radius:50%;
        background: radial-gradient(circle, rgba(31,58,107,.09), rgba(31,58,107,0) 62%); }}
      #bgrule {{ position:absolute; left:0; top:0; width:1920px; height:8px; background:linear-gradient(90deg, {NAVY} 0 70%, {SAFF} 70% 100%); }}
      .seg {{ position:absolute; top:1046px; height:5px; border-radius:3px; background:{BORDER}; overflow:hidden; }}
      .fill {{ width:100%; height:100%; background:{NAVY}; transform-origin:left center; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
    <div id="bg" data-layout-ignore></div>
    <div id="bgglow" data-layout-ignore></div>
    <div id="bgglow2" data-layout-ignore></div>
    <div id="bgrule" data-layout-ignore></div>
{hosts}
{segs}
    <audio id="bg-music" data-start="0" data-duration="{TOTAL}" data-track-index="10" data-volume="1" data-automation='{json.dumps(auto)}' src="assets/music/happy-beats-business-moves-vol-12-by-ende-dot-app.mp3"></audio>
{vos}
{chr(10).join(sfx(*f) for f in fx)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
      gsap.set("#s1", {{ autoAlpha: 1, xPercent: 0 }});
      gsap.set({json.dumps(['#' + s for s in json.loads(others)])}, {{ autoAlpha: 0, xPercent: 0 }});
{seams}
{fills}
      // slow drift of the background light (constant, seek-safe)
      tl.fromTo("#bgglow", {{ x: 0, y: 0 }}, {{ x: -160, y: 90, duration: {TOTAL}, ease: "none" }}, 0);
      tl.fromTo("#bgglow2", {{ x: 0, y: 0 }}, {{ x: 140, y: -60, duration: {TOTAL}, ease: "none" }}, 0);
    </script>
  </body>
</html>
"""
    return html


if __name__ == "__main__":
    os.makedirs(os.path.join(COMP, "compositions"), exist_ok=True)
    for name, fn in [("s1", s1), ("s2", s2), ("s3", s3), ("s4", s4), ("s5", s5), ("s6", s6), ("s7", s7)]:
        with open(os.path.join(COMP, "compositions", f"{name}.html"), "w", encoding="utf-8") as f:
            f.write(fn())
    with open(os.path.join(COMP, "index.html"), "w", encoding="utf-8") as f:
        f.write(index())
    print("built; total", TOTAL)
