import io, re
a = io.open("app.py", encoding="utf-8").read()

SVG = ('<svg viewBox="0 0 600 240" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">\n<defs>\n<linearGradient id="hl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D9E1EA"/><stop offset="1" stop-color="#A9B7C6"/></linearGradient>\n<linearGradient id="sp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EEF2F6"/><stop offset="1" stop-color="#C3CED9"/></linearGradient>\n<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2D7BA8" stop-opacity=".95"/><stop offset="1" stop-color="#0E3558" stop-opacity=".95"/></linearGradient>\n<linearGradient id="fg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset=".13" stop-color="#000"/><stop offset=".38" stop-color="#fff"/></linearGradient><mask id="fadeL" maskUnits="userSpaceOnUse" x="-100" y="0" width="800" height="260"><rect x="-100" y="0" width="800" height="260" fill="url(#fg)"/></mask></defs>\n<circle cx="528" cy="58" r="24" fill="#FFC36B" opacity=".6"/>\n<g transform="translate(0,46)"><g class="ship"><g transform="rotate(-1.2 300 110)">\n<path d="M52 106 L430 98 Q492 94 548 72 L534 104 Q510 128 454 130 L98 132 Q58 132 52 116 Z" fill="url(#hl)"/>\n<path d="M54 122 L530 108 Q510 128 454 130 L98 132 Q58 132 52 116 Z" fill="#5E6E80"/>\n<path d="M52 106 L430 98 Q492 94 548 72" stroke="#F4F7FA" stroke-width="2" fill="none" opacity=".8"/>\n<path d="M118 104 L130 70 L236 68 L250 100 Z" fill="url(#sp)"/>\n<path d="M196 70 L202 48 L226 48 L232 69 Z" fill="#AEBBC8"/>\n<path d="M300 100 L318 64 L376 60 L398 98 Z" fill="url(#sp)"/>\n<path d="M322 64 L334 42 L368 40 L378 60 Z" fill="#F4F7FA"/>\n<path d="M329 50 L370 48 L372 56 L327 58 Z" fill="#1F3A5F"/>\n<rect x="347" y="12" width="5" height="30" fill="#C3CED9"/><circle cx="349.5" cy="10" r="7" fill="#E7EDF3"/>\n<path d="M336 24 H364 M341 32 H358" stroke="#C3CED9" stroke-width="2.5"/>\n<path d="M150 70 L152 52 L176 52 L178 70" fill="#AEBBC8"/><path d="M158 52 V36" stroke="#C3CED9" stroke-width="3"/>\n<path d="M126 90 H232 M308 88 H392" stroke="#8FA0B2" stroke-width="2" opacity=".6"/>\n<g fill="#1F3A5F" opacity=".7"><rect x="140" y="80" width="10" height="5"/><rect x="160" y="80" width="10" height="5"/><rect x="180" y="80" width="10" height="5"/><rect x="316" y="76" width="9" height="5"/><rect x="334" y="76" width="9" height="5"/><rect x="352" y="76" width="9" height="5"/><rect x="370" y="76" width="9" height="5"/></g>\n<ellipse cx="452" cy="95" rx="15" ry="6" fill="#DDE5EC"/><path d="M452 92 L488 84" stroke="#9FB0C1" stroke-width="3" stroke-linecap="round"/>\n<g class="heli"><ellipse cx="86" cy="96" rx="15" ry="6" fill="#6E8094"/><path d="M72 95 L50 88" stroke="#6E8094" stroke-width="3" stroke-linecap="round"/><path d="M68 86 L104 86" stroke="#E7EDF3" stroke-width="2.5" stroke-linecap="round"/><path d="M86 90 V86" stroke="#6E8094" stroke-width="2"/></g>\n</g></g></g>\n<g mask="url(#fadeL)"><path class="sea1" d="M-100 166 Q-60 157 -20 166 T60 166 T140 166 T220 166 T300 166 T380 166 T460 166 T540 166 T620 166 T700 166 L700 260 L-100 260 Z" fill="url(#sea)"/></g>\n<g class="foam"><path d="M440 168 Q500 170 560 140 Q552 172 506 180 Q468 182 440 174 Z" fill="#fff" opacity=".93"/><path d="M476 158 Q528 152 566 126" stroke="#fff" stroke-width="3" fill="none" opacity=".75" stroke-linecap="round"/><circle cx="556" cy="124" r="3" fill="#fff" opacity=".85"/><circle cx="568" cy="114" r="2.2" fill="#fff" opacity=".75"/><circle cx="546" cy="116" r="2" fill="#fff" opacity=".75"/></g>\n<g fill="none" stroke="#fff" stroke-linecap="round" mask="url(#fadeL)"><path d="M70 170 Q30 178 -20 174" stroke-width="5" opacity=".75"/><path d="M110 176 Q60 188 0 186" stroke-width="3.5" opacity=".5"/><path d="M60 166 Q10 168 -40 164" stroke-width="2.5" opacity=".5"/></g>\n<g mask="url(#fadeL)"><g class="sea2" fill="none" stroke="#CFE6F5" stroke-width="2.5" stroke-linecap="round" opacity=".6"><path d="M-100 192 Q-80 184 -60 192 T-20 192 T20 192 T60 192 T100 192 T140 192 T180 192 T220 192 T260 192 T300 192 T340 192 T380 192 T420 192 T460 192 T500 192 T540 192 T580 192 T620 192 T660 192"/><path d="M-100 216 Q-80 208 -60 216 T-20 216 T20 216 T60 216 T100 216 T140 216 T180 216 T220 216 T260 216 T300 216 T340 216 T380 216 T420 216 T460 216 T500 216 T540 216 T580 216 T620 216 T660 216" opacity=".5"/></g></g>\n</svg>')
a = re.sub(r"<svg viewBox=.*?</svg>", lambda m: SVG, a, count=1, flags=re.S)

# bersihkan CSS animasi/kapal lama, lalu pasang yang baru
a = re.sub(r"\n\.hero svg \.ship\{.*?prefers-reduced-motion[^\n]*\n", "\n", a, flags=re.S)
a = re.sub(r"\.hero svg\{position:absolute;[^}]*\}", "HERO_SVG_RULE", a, count=1)
NEWCSS = """.hero svg{position:absolute;right:0;bottom:0;width:44%;height:auto;pointer-events:none}
.hero svg .ship{animation:bob 5.5s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
.hero svg .sea1{animation:drift 8s linear infinite}.hero svg .sea2{animation:drift 13s linear infinite reverse}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-160px)}}
@media (prefers-reduced-motion:reduce){.hero svg .ship,.hero svg .sea1,.hero svg .sea2{animation:none}}"""
if "HERO_SVG_RULE" in a:
    a = a.replace("HERO_SVG_RULE", NEWCSS, 1)
a = a.replace(".hero .sub{max-width:68%}", "")
a = a.replace("border-radius:16px;padding:22px 28px;margin-bottom:14px}", "border-radius:16px;padding:22px 44% 22px 28px;margin-bottom:14px;min-height:170px}")
a = a.replace("@media (max-width:900px){.hero svg{display:none}}", "@media (max-width:900px){.hero svg{display:none}.hero{padding-right:28px}}")

OLD = """    if os.path.exists(LOGO):
        st.image(LOGO, width=150)
"""
NEW = """    if os.path.exists(LOGO):
        st.image(LOGO, width=150)
    else:
        st.markdown('<div style="display:flex;align-items:center;gap:10px;margin:6px 0 4px 0"><div style="width:42px;height:42px;border-radius:12px;'
                    'background:linear-gradient(135deg,#1F3A5F,#1B7F8E);display:flex;align-items:center;justify-content:center;color:#fff;font-size:22px">⚓</div>'
                    '<div style="line-height:1.15"><b style="color:#12294A">Magang PMT</b><br><span class="small">Manajemen Data</span></div></div>', unsafe_allow_html=True)
"""
if OLD in a and "Magang PMT</b>" not in a:
    a = a.replace(OLD, NEW, 1)
io.open("app.py", "w", encoding="utf-8").write(a)
print("Kapal fregat diterapkan")