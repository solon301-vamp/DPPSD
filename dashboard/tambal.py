import io
a = io.open("app.py", encoding="utf-8").read()
s = io.open("insight.py", encoding="utf-8").read()
LOGO = 'os.path.join(HERE, "assets", "logo_pal.png")'
A = [
 ('page_icon=' + LOGO, 'page_icon=(' + LOGO + ' if os.path.exists(' + LOGO + ') else None)'),
 ('PROFIL = ["Dummy', 'UNITS = ["satuan", "juta Rp", "miliar Rp"]\nPROFIL = ["Dummy'),
 ('fmt = I.fmt\n', 'fmt = I.fmt\n\n\ndef UN():\n    return st.session_state.get("unit", UNITS[0])\n'),
 ('        ss.profil = PROFIL[0]\n', '        ss.profil = PROFIL[0]\n        ss.unit = UNITS[0]\n'),
 ('"Biaya terlambat diharapkan (satuan, DUMMY)"', 'f"Biaya terlambat diharapkan ({UN()}, DUMMY)"'),
 ('f"{fmt(b_last.biaya_rata, 1)} satuan"', 'f"{fmt(b_last.biaya_rata, 1)} {UN()}"'),
 ('f"{fmt(b_last.biaya_p90, 1)} satuan"', 'f"{fmt(b_last.biaya_p90, 1)} {UN()}"'),
 ('f"{fmt(bt.biaya_rata.sum(), 1)} satuan"', 'f"{fmt(bt.biaya_rata.sum(), 1)} {UN()}"'),
 ('"Biaya terlambat diharapkan (satuan)"', 'f"Biaya terlambat diharapkan ({UN()})"'),
 ('"Biaya 10% simulasi terburuk (satuan)"', 'f"Biaya 10% simulasi terburuk ({UN()})"'),
 ('"Penurunan P90 per satuan biaya"', 'f"Penurunan P90 per {UN()}"'),
 ('paling efisien per satuan biaya."', 'paling efisien per {UN()} biaya."'),
 ('f"Per satuan biaya, **', 'f"Per {UN()} biaya, **'),
 ('hari P90 per satuan biaya)', 'hari P90 per {UN()})'),
 ('"Biaya terpakai (satuan)"', 'f"Biaya terpakai ({UN()})"'),
 ('"biaya": "biaya (satuan)"', '"biaya": f"biaya ({UN()})"'),
 ('{fmt(ss.denda, 1)} satuan/hari: penghematan', '{fmt(ss.denda, 1)} {UN()}/hari: penghematan'),
 ('{fmt((tard0 - tard1) * ss.denda, 1)} satuan "', '{fmt((tard0 - tard1) * ss.denda, 1)} {UN()} "'),
 ('{fmt(best.biaya, 1)} satuan → bersih', '{fmt(best.biaya, 1)} {UN()} → bersih'),
 ('"Biaya per hari percepatan (satuan)"', 'f"Biaya per hari percepatan ({UN()})"'),
 ('f"{fmt(ss.denda, 1)} satuan/hari", "DUMMY", "Klausul', 'f"{fmt(ss.denda, 1)} {UN()}/hari", "DUMMY", "Klausul'),
 ('["Denda keterlambatan", "2,0 satuan/hari", "DUMMY"]', '["Denda keterlambatan", f"{fmt(ss.denda, 1)} {UN()}/hari", "DUMMY"]'),
 ('ss.denda == float(read("dummy_parameter.csv").nilai.iloc[0]))', 'ss.denda == float(read("dummy_parameter.csv").nilai.iloc[0]), UN())'),
 ('bool(delay or speed), True)[1:]', 'bool(delay or speed), True, UN())[1:]'),
 ('st.select_slider("Besar penundaan uji (hari)", [15, 30, 45, 60], value=30, key="hari_t")', 'st.slider("Besar penundaan uji (hari)", 5, 180, 30, 5, key="hari_t")'),
 ('c[1].number_input("Anggaran", 10.0, 1000.0, 60.0, 10.0)', 'c[1].number_input(f"Anggaran ({\'hari\' if by == \'hari\' else UN()})", 1.0, 1e12, 60.0, 10.0, format="%g", help="Isi bebas. Bila memilih biaya, pakai unit yang sama dengan biaya per hari pada halaman Input Instansi.")'),
 ('select_slider("N acuan (MC)", [2 ** 16, 2 ** 18], value=2 ** 16)', 'select_slider("N acuan (MC)", [2 ** 14, 2 ** 15, 2 ** 16, 2 ** 17, 2 ** 18, 2 ** 19, 2 ** 20], value=2 ** 16, help="Makin besar makin mendekati nilai sebenarnya tetapi makin lama dihitung.")'),
 ('[2 ** 10, 2 ** 11, 2 ** 12, 2 ** 13], value=2 ** 13)', '[2 ** 8, 2 ** 9, 2 ** 10, 2 ** 11, 2 ** 12, 2 ** 13, 2 ** 14, 2 ** 15], value=2 ** 13, help="Pangkat dua (syarat deret Sobol). 2^15 dapat memakan waktu beberapa menit.")'),
 ('    ss.denda = st.number_input("Denda', '    ss.unit = st.selectbox("Unit biaya (dipakai pada semua label biaya dan denda)", UNITS, index=UNITS.index(ss.unit),\n                           help="Pilih unit yang sama untuk biaya percepatan per hari, denda, dan anggaran. Mengganti unit hanya mengubah label, bukan nilai angkanya.")\n    ss.denda = st.number_input("Denda'),
 ('(satuan yang sama dengan biaya; bawaan 2,0 = DUMMY; 0 = tidak dipakai)', '(unit sama dengan biaya; bawaan 2,0 = DUMMY; 0 = tidak dipakai)'),
]
lewat = []
for o, n in A:
    if o in a and n not in a: a = a.replace(o, n, 1) if o.startswith("    ss.denda") else a.replace(o, n)
    elif n not in a: lewat.append(o[:60])
i, j = s.find("def narasi_biaya"), s.find("def ringkasan_md")
if i >= 0 and 'unit="satuan"' not in s:
    b = s[i:j].replace("dummy=True):", 'dummy=True, unit="satuan"):').replace("satuan/hari{tag}", "{unit}/hari{tag}").replace("satuan**", "{unit}**").replace('satuan."', '{unit}."').replace('satuan.")', '{unit}.")')
    s = s[:i] + b + s[j:]
io.open("app.py", "w", encoding="utf-8").write(a); io.open("insight.py", "w", encoding="utf-8").write(s)
print("Selesai. Bagian yang dilewati (tidak ditemukan):", lewat if lewat else "tidak ada")