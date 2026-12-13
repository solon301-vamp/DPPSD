import io, re
a = io.open("app.py", encoding="utf-8").read()

SVG = ('<svg viewBox="0 0 560 170" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
 '<circle cx="470" cy="46" r="26" fill="#FFB454" opacity=".55"/>'
 '<g class="ship"><path d="M70 104 L452 104 Q476 102 492 86 L462 134 Q455 144 440 144 L112 144 Q92 144 84 128 Z" fill="#EAF2FB"/>'
 '<path d="M84 128 L476 128 L462 134 Q455 144 440 144 L112 144 Q92 144 84 128 Z" fill="#C8553D" opacity=".9"/>'
 '<g><rect x="132" y="86" width="28" height="18" rx="2" fill="#1B998B"/><rect x="162" y="86" width="28" height="18" rx="2" fill="#E07A1F"/>'
 '<rect x="192" y="86" width="28" height="18" rx="2" fill="#EAF2FB"/><rect x="222" y="86" width="28" height="18" rx="2" fill="#1B998B"/>'
 '<rect x="147" y="68" width="28" height="18" rx="2" fill="#E07A1F"/><rect x="177" y="68" width="28" height="18" rx="2" fill="#EAF2FB"/>'
 '<rect x="207" y="68" width="28" height="18" rx="2" fill="#C8553D"/></g>'
 '<g fill="#EAF2FB"><rect x="360" y="66" width="62" height="38" rx="3"/><rect x="372" y="48" width="40" height="18" rx="3"/><rect x="384" y="30" width="14" height="18" rx="2"/></g>'
 '<g fill="#1F3A5F" opacity=".75"><rect x="378" y="52" width="6" height="6"/><rect x="390" y="52" width="6" height="6"/><rect x="402" y="52" width="6" height="6"/>'
 '<rect x="368" y="74" width="8" height="7"/><rect x="382" y="74" width="8" height="7"/><rect x="396" y="74" width="8" height="7"/><rect x="410" y="74" width="8" height="7"/></g>'
 '<rect x="384" y="30" width="14" height="5" fill="#E07A1F"/>'
 '<g stroke="#EAF2FB" stroke-width="4" stroke-linecap="round" fill="none"><path d="M290 104 V52 L338 52"/><path d="M290 52 L318 28 L338 52" stroke-width="3"/></g>'
 '<path d="M398 24 q8 -10 16 -2 t16 -6" stroke="#EAF2FB" stroke-width="5" fill="none" stroke-linecap="round" opacity=".5"/></g>'
 '<g class="w1" fill="none" stroke="#EAF2FB" stroke-width="3" stroke-linecap="round" opacity=".85"><path d="M-90 146 Q-68 130 -46 146 T-2 146 T42 146 T86 146 T130 146 T174 146 T218 146 T262 146 T306 146 T350 146 T394 146 T438 146 T482 146 T526 146 T570 146 T614 146"/></g>'
 '<g class="w2" fill="none" stroke="#EAF2FB" stroke-width="3" stroke-linecap="round" opacity=".45"><path d="M-90 158 Q-68 144 -46 158 T-2 158 T42 158 T86 158 T130 158 T174 158 T218 158 T262 158 T306 158 T350 158 T394 158 T438 158 T482 158 T526 158 T570 158 T614 158"/></g>'
 '</svg>')
a = re.sub(r"<svg viewBox=.*?</svg>", lambda m: SVG, a, count=1, flags=re.S)

ANIM = '''
.hero svg .ship{animation:bob 5.5s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
.hero svg .w1{animation:drift 7s linear infinite}.hero svg .w2{animation:drift 11s linear infinite reverse}
@keyframes bob{0%,100%{transform:translateY(0) rotate(-.7deg)}50%{transform:translateY(-5px) rotate(.7deg)}}
@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-88px)}}
@media (prefers-reduced-motion:reduce){.hero svg .ship,.hero svg .w1,.hero svg .w2{animation:none}}
'''
if "@keyframes bob" not in a:
    a = a.replace('.hero .sub{max-width:68%}', '.hero .sub{max-width:68%}' + ANIM, 1)
a = re.sub(r"\.hero svg\{position:absolute;[^}]*\}", ".hero svg{position:absolute;right:-6px;bottom:-6px;height:118%;opacity:.5;pointer-events:none}", a, count=1)

OLD = '''    if os.path.exists(LOGO):
        st.image(LOGO, width=150)
'''
NEW = '''    if os.path.exists(LOGO):
        st.image(LOGO, width=150)
    else:
        st.markdown('<div style="display:flex;align-items:center;gap:10px;margin:6px 0 4px 0"><div style="width:42px;height:42px;border-radius:12px;'
                    'background:linear-gradient(135deg,#1F3A5F,#1B7F8E);display:flex;align-items:center;justify-content:center;color:#fff;font-size:22px">⚓</div>'
                    '<div style="line-height:1.15"><b style="color:#12294A">Magang PMT</b><br><span class="small">Manajemen Data</span></div></div>', unsafe_allow_html=True)
'''
if OLD in a and "Magang PMT</b>" not in a:
    a = a.replace(OLD, NEW, 1)
io.open("app.py", "w", encoding="utf-8").write(a)
print("Kapal dan pengganti logo diterapkan")