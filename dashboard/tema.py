import io, re, os
a = io.open("app.py", encoding="utf-8").read()

CSS_EXTRA = r'''
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.stApp{font-family:'Inter',system-ui,sans-serif;background:linear-gradient(180deg,#EAF0F8 0%,#F4F7FB 320px,#F4F7FB 100%)}
:root{--acc:#1B7F8E}
h5{border-left:4px solid var(--acc);padding-left:10px;margin-top:1.1rem!important}
[data-testid="stPlotlyChart"],[data-testid="stDataFrame"]{background:#fff;border:1px solid #DDE3EC;border-radius:14px;padding:6px;box-shadow:0 2px 8px rgba(31,58,95,.06);overflow:hidden}
[data-testid="stMetric"]{background:#fff;border-top:4px solid var(--acc);box-shadow:0 2px 8px rgba(31,58,95,.06)}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-left:5px solid var(--acc)!important;border-radius:12px;box-shadow:0 2px 8px rgba(31,58,95,.05)}
[data-testid="stSidebar"]{background:#fff}
.hero{position:relative;overflow:hidden}
.hero svg{position:absolute;right:-8px;bottom:-4px;height:125%;opacity:.30;pointer-events:none}
.hero h1,.hero .sub,.hero .chip{position:relative;z-index:1}
@media (max-width:900px){.hero svg{display:none}}
.foot{margin-top:2.2rem;padding:14px 4px;border-top:1px solid #DDE3EC;color:#5B6577;font-size:.8rem;text-align:center}
'''
if "--acc" not in a:
    a = a.replace('</style>"""', CSS_EXTRA + '</style>"""', 1)

SVG = ('<svg viewBox="0 0 520 150" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
       '<g fill="#fff"><path d="M110 96 H410 L388 124 H138 Z"/><rect x="300" y="68" width="64" height="28"/><rect x="312" y="50" width="38" height="18"/>'
       '<rect x="326" y="32" width="12" height="18"/><rect x="150" y="80" width="24" height="16"/><rect x="178" y="80" width="24" height="16"/>'
       '<rect x="206" y="80" width="24" height="16"/><rect x="164" y="64" width="24" height="16"/><rect x="192" y="64" width="24" height="16"/>'
       '<rect x="244" y="44" width="5" height="52"/><rect x="244" y="44" width="52" height="5"/><rect x="291" y="44" width="3" height="24"/></g>'
       '<g fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"><path d="M0 132 Q22 118 44 132 T88 132 T132 132 T176 132 T220 132 T264 132 T308 132 T352 132 T396 132 T440 132 T484 132 T528 132"/>'
       '<path d="M0 144 Q22 132 44 144 T88 144 T132 144 T176 144 T220 144 T264 144 T308 144 T352 144 T396 144 T440 144 T484 144 T528 144" opacity=".6"/></g></svg>')
if "<svg viewBox" not in a:
    a = a.replace('<div class="hero"><h1>', '<div class="hero">' + SVG + '<h1>', 1)

ACC = '''AKSEN = {"Ringkasan": "#1B7F8E", "Simulator What-If": "#E07A1F", "Rekomendasi & Alokasi": "#1B998B", "Perbandingan Metode": "#5B6FD6",
         "Sensitivitas": "#8E5BD6", "Kualitas Data & Model": "#C8553D", "Panduan & Interpretasi": "#1F3A5F"}
st.markdown(f"<style>:root{{--acc:{AKSEN.get(page, '#1B7F8E')}}}</style>", unsafe_allow_html=True)
'''
if "AKSEN =" not in a:
    a = a.replace("NET, ERR = get_net()\n", ACC + "NET, ERR = get_net()\n", 1)

a = a.replace('"Tingkat": [I.level(x, amb) for x in sm.p_terlambat],', '"Tingkat": [{"Rendah": "🟢 Rendah", "Sedang": "🟠 Sedang", "Tinggi": "🔴 Tinggi"}[I.level(x, amb)] for x in sm.p_terlambat],')

FOOT = '''
st.markdown('<div class="foot">Simulator What-If Milestone Perakitan Kapal · Nerissabila Uswatun Istiqomah · Sains Data, UPN Veteran Jawa Timur · Tugas DPPSD<br>'
            'Dibuat dengan Streamlit. Nilai biaya, kapasitas, dan denda adalah dummy; jadwal adalah asumsi kalibrasi.</div>', unsafe_allow_html=True)
'''
if 'class="foot"' not in a:
    a = a.rstrip("\n") + "\n" + FOOT
io.open("app.py", "w", encoding="utf-8").write(a)

io.open(".streamlit/config.toml", "w", encoding="utf-8").write('''[theme]
primaryColor = "#1B7F8E"
backgroundColor = "#F4F7FB"
secondaryBackgroundColor = "#E9EFF7"
textColor = "#1B2430"
font = "sans serif"

[server]
headless = true
''')

a = io.open("app.py", encoding="utf-8").read()
i = a.index("def insight_box("); j = a.index("\n\n\n", i)
NEW = '''def insight_box(lines, judul="Interpretasi"):
    def md(t):
        t = t.replace("&", "&amp;").replace("<", "&lt;")
        t = re.sub(r"\\*\\*(.+?)\\*\\*", r"<b>\\1</b>", t)
        return re.sub(r"\\*(.+?)\\*", r"<i>\\1</i>", t)
    st.markdown('<div class="insight"><div class="ih">' + md(judul) + "</div><ul>" + "".join(f"<li>{md(x)}</li>" for x in lines) + "</ul></div>",
                unsafe_allow_html=True)'''
if "class=\"insight\"" not in a:
    a = a[:i] + NEW + a[j:]
    a = a.replace("import io\nimport os\n", "import io\nimport os\nimport re\n", 1)
a = a.replace('[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-left:5px solid var(--acc)!important;border-radius:12px;box-shadow:0 2px 8px rgba(31,58,95,.05)}',
              '.insight{background:#fff;border:1px solid #DDE3EC;border-left:5px solid var(--acc);border-radius:12px;padding:12px 18px 8px 18px;margin:8px 0 14px 0;box-shadow:0 2px 8px rgba(31,58,95,.05)}\n'
              '.insight .ih{font-weight:700;color:#12294A;margin-bottom:4px}.insight ul{margin:4px 0 6px 0;padding-left:20px}.insight li{margin:3px 0;line-height:1.5}')
a = a.replace(".hero svg{position:absolute;right:-8px;bottom:-4px;height:125%;opacity:.30;pointer-events:none}",
              ".hero svg{position:absolute;right:-30px;bottom:-14px;height:120%;opacity:.17;pointer-events:none}\n.hero .sub{max-width:68%}")
a = a.replace("Peta ini memakai jadwal asumsi pada laporan dan bersumber dari berkas hasil simulasi pada laporan.",
              "Peta ini dibaca dari hasil simulasi pada laporan (jadwal asumsi, Sobol N = 4.096), sehingga tidak mengikuti pengaturan di sidebar.")
io.open("app.py", "w", encoding="utf-8").write(a)
print("Tema diterapkan")