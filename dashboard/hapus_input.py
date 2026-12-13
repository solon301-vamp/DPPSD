import io, re
a = io.open("app.py", encoding="utf-8").read()
R = [
 ('instansi (ganti pada halaman "Input Instansi").', 'instansi.'),
 ('"Perbarui di halaman **Input Instansi**.", icon="⚠️")', '"Validasi dengan instansi merupakan pekerjaan lanjutan.", icon="⚠️")'),
 ('"Kualitas Data & Model", "Input Instansi", "Panduan & Interpretasi"]', '"Kualitas Data & Model", "Panduan & Interpretasi"]'),
 ('"Kualitas Data & Model": ":material/database:", "Input Instansi": ":material/fact_check:",', '"Kualitas Data & Model": ":material/database:",'),
 ('Perbaiki di halaman **Input Instansi**.")\n    if page != "Input Instansi":\n        st.stop()', 'Hubungi pengelola dashboard.")\n    st.stop()'),
 ('dan tidak berubah saat jadwal di halaman Input Instansi diedit."', 'dan bersumber dari berkas hasil simulasi pada laporan."'),
 ('dan **Input Instansi** "\n            "untuk mengganti asumsi dengan data yang sudah divalidasi."', 'dan **Panduan & Interpretasi** "\n            "untuk cara membaca hasil dan batasannya."'),
 ('mengikuti profil di halaman *Input Instansi*. "', 'mengikuti data dummy bawaan (lihat label DUMMY). "'),
 ('5. **Kualitas Data & Model** dan **Input Instansi**: batasan data dan cara mengganti asumsi dengan data tervalidasi.', '5. **Kualitas Data & Model**: batasan data dan kinerja model lead time.'),
 ('status ini tertera pada halaman Input Instansi.', 'status ini tertera pada banner dan halaman Panduan.'),
 (', "Input Instansi": page_input, ', ', '),
 ('pakai unit yang sama dengan biaya per hari pada halaman Input Instansi.', 'pakai unit biaya yang sama dengan label di dashboard.'),
]
for o, n in R:
    a = a.replace(o, n)
i = a.find("# ------------------------------------------------------------------ halaman 6")
j = a.find("# ------------------------------------------------------------------ halaman 7")
if i >= 0 and j > i: a = a[:i] + a[j:]
io.open("app.py", "w", encoding="utf-8").write(a)
t = io.open("tests/test_app.py", encoding="utf-8").read()
t = t.replace('"Kualitas Data & Model", "Input Instansi", ', '"Kualitas Data & Model", ')
k = t.find("def test_ganti_profil_tidak_error")
if k >= 0: t = t[:k].rstrip() + "\n"
io.open("tests/test_app.py", "w", encoding="utf-8").write(t)
sisa = [m.group(0)[:70] for m in re.finditer(r".{0,40}Input Instansi.{0,30}", a)]
print("Sisa penyebutan 'Input Instansi':", sisa if sisa else "tidak ada")