"""insight.py - narasi otomatis (interpretasi hasil) untuk dashboard.

Murni fungsi tanpa Streamlit sehingga dapat diuji. Semua kalimat dibangun dari angka hasil simulasi
yang sedang aktif, bukan teks tetap, dan selalu mengingatkan bahwa jadwal, biaya, dan kapasitas
masih asumsi/dummy sampai divalidasi instansi.
"""
from __future__ import annotations

import numpy as np

AMBANG = (0.20, 0.40)          # ambang internal proyek (bukan standar baku); dapat diubah di sidebar
WARNA = {"Rendah": "#1B998B", "Sedang": "#E07A1F", "Tinggi": "#C8553D"}


def fmt(x, d=1, pct=False):
    s = f"{x * 100:.{d}f}%" if pct else f"{x:,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def level(p, amb=AMBANG):
    return "Rendah" if p < amb[0] else ("Sedang" if p < amb[1] else "Tinggi")


def narasi_dasar(nama, p, p90, plan, vendor, porsi, amb=AMBANG):
    arah = "setelah" if p90 > plan else "sebelum"
    return [
        f"Peluang {nama} terlambat dari rencana hari ke-{plan:.0f} adalah **{fmt(p, 1, True)}**, tergolong **{level(p, amb).lower()}** "
        f"menurut ambang proyek ({fmt(amb[0], 0, True)} dan {fmt(amb[1], 0, True)}).",
        f"Pada 90% simulasi, {nama} selesai paling lambat hari ke-**{p90:.0f}**, yaitu {abs(p90 - plan):.0f} hari {arah} rencana.",
        f"**{vendor}** paling sering menjadi penentu jalur menuju {nama} ({fmt(porsi * 100, 0)}% simulasi); vendor ini layak dipantau lebih dulu.",
    ]


def narasi_skenario(nama, s0, s1, ada_skenario, amb=AMBANG):
    if not ada_skenario:
        return ["Belum ada skenario. Isi kolom *Tunda* atau *Percepat* pada tabel skenario untuk melihat dampaknya."]
    dp = (s1.p_terlambat - s0.p_terlambat) * 100
    d90 = s1.p90 - s0.p90
    out = []
    if abs(dp) < 0.05 and abs(d90) < 0.5:
        out.append(f"Skenario ini **tidak mengubah** risiko {nama} secara berarti. Penyebab yang lazim: vendor tersebut bukan penentu jalur "
                   f"menuju {nama}, atau penundaannya terserap oleh waktu longgar pada jadwal.")
    else:
        kata = "menaikkan" if dp > 0 else "menurunkan"
        out.append(f"Skenario ini {kata} peluang {nama} terlambat dari {fmt(s0.p_terlambat, 1, True)} menjadi **{fmt(s1.p_terlambat, 1, True)}** "
                   f"({fmt(abs(dp), 1)} poin).")
        out.append(f"P90 bergeser {fmt(abs(d90), 0)} hari {'lebih lambat' if d90 > 0 else 'lebih cepat'} "
                   f"(dari hari ke-{s0.p90:.0f} menjadi hari ke-{s1.p90:.0f}).")
        l0, l1 = level(s0.p_terlambat, amb), level(s1.p_terlambat, amb)
        out.append(f"Tingkat risiko berubah dari **{l0}** ke **{l1}**." if l0 != l1 else f"Tingkat risiko tetap **{l1}**.")
    out.append("Baca sebagai perbandingan dengan kondisi dasar, bukan prediksi mutlak, karena jadwal dan pemetaan vendor masih asumsi.")
    return out


def narasi_tornado(df, nama, hari):
    d = df.sort_values("naik_p", ascending=False)
    nol = int((d.naik_p.abs() < 0.5).sum())
    top = d.iloc[0]
    out = [f"Bila satu vendor tertunda {hari} hari, **{top.vendor}** memberi dampak terbesar pada {nama}: peluang terlambat naik {fmt(top.naik_p, 1)} poin "
           f"dan P90 bergeser {fmt(top.naik_p90, 0)} hari."]
    if nol:
        out.append(f"{nol} dari {len(d)} vendor praktis tidak memengaruhi {nama} (kenaikan kurang dari 0,5 poin), sehingga pemantauan bisa difokuskan pada sisanya.")
    return out


def narasi_frontier(jejak, by, tipe_lbl, pctf):
    if len(jejak) < 3:
        return ["Anggaran terlalu kecil untuk membentuk kurva; naikkan anggaran atau perkecil langkah."]
    x = np.array([j[1] if by == "biaya" else j[0] for j in jejak], float)
    v = np.array([j[2] for j in jejak], float) * (100 if pctf else 1)
    gain = v[:-1] - v[1:]
    u = "poin" if pctf else "hari"
    pertama, terakhir = gain[0], gain[-1]
    out = [f"Langkah percepatan pertama menurunkan {tipe_lbl} sebesar {fmt(pertama, 1)} {u}; langkah terakhir hanya {fmt(terakhir, 1)} {u}."]
    if pertama > 0 and terakhir < 0.5 * pertama:
        out.append("Penurunan melandai (*diminishing returns*): tambahan anggaran di ujung kurva kurang efisien dibanding awal, sehingga titik berhenti yang wajar bisa dipilih sebelum anggaran habis.")
    else:
        out.append("Penurunan masih relatif stabil sepanjang anggaran; tambahan anggaran masih memberi manfaat berarti.")
    return out


def narasi_strategi(res, tipe_lbl, pctf):
    r = res.sort_values("nilai")
    best, greedy = r.iloc[0], res[res.strategi == "Optimasi greedy"].iloc[0]
    sel = abs(best.nilai - greedy.nilai) * (100 if pctf else 1)
    u = "poin" if pctf else "hari"
    if best.strategi == "Optimasi greedy":
        sisa = r.iloc[1]
        return [f"Optimasi greedy menghasilkan {tipe_lbl} terendah; unggul {fmt(abs(sisa.nilai - best.nilai) * (100 if pctf else 1), 1)} {u} "
                f"dari strategi terbaik berikutnya ({sisa.strategi})."]
    return [f"Pada anggaran dan sampel ini, **{best.strategi}** sedikit lebih baik ({fmt(sel, 1)} {u}) daripada optimasi greedy. "
            "Greedy tidak dijamin optimal global, dan selisih kecil dapat berasal dari kebisingan sampel."]


def narasi_metode(sd):
    """sd: kolom metode, N, sd_p. Mengembalikan kalimat tentang penurunan sebaran estimasi pada N terbesar."""
    n = sd.N.max()
    g = sd[sd.N == n].set_index("metode").sd_p
    mc = g["Monte Carlo"]
    out = []
    for m in ("LHS", "Sobol (QMC)"):
        if m in g.index and mc > 0:
            out.append(f"Pada N = {int(n):,}".replace(",", ".") + f", {m} menurunkan sebaran estimasi P(terlambat) sebesar {fmt((1 - g[m] / mc) * 100, 0)}% dibanding Monte Carlo biasa.")
    out.append("Sebaran yang lebih kecil berarti hasil lebih konsisten antarpengulangan, sehingga keputusan tidak berubah hanya karena seed acak berbeda.")
    return out


def narasi_sobol(si, nama):
    s1 = si.S1_hari.sum()
    gap = (si.ST_hari - si.S1_hari).clip(lower=0).sum()
    top = si.sort_values("S1_hari", ascending=False).iloc[0]
    out = [f"Jumlah S1 = {fmt(s1, 2)}: " + ("model hampir aditif, yaitu pengaruh vendor sebagian besar berdiri sendiri." if s1 > 0.85 else
           "ada porsi variansi yang berasal dari interaksi antarvendor, sehingga pengaruh vendor tidak sepenuhnya berdiri sendiri.")]
    out.append(f"Vendor dengan pengaruh terbesar pada waktu selesai {nama} adalah **{top.vendor}** (S1 = {fmt(top.S1_hari, 2)}).")
    out.append(("Interaksi kecil (selisih total ST dan S1 rendah), kondisi yang menguntungkan LHS dan QMC." if gap < 0.15 * max(s1, 1e-9)
                else "Interaksi cukup terlihat (ST jauh di atas S1); keunggulan LHS dan QMC mungkin lebih kecil dibanding model aditif."))
    return out

def biaya_telat(F, plan, denda):
    """Biaya keterlambatan per milestone dari matriks waktu selesai F (N x M).

    Biaya = hari terlambat x denda per hari (nol bila tepat waktu). Mengembalikan DataFrame:
    hari_terlambat_rata, hari_terlambat_p90, biaya_rata, biaya_p90. Dengan denda dummy, hasil hanya mekanisme hitung.
    """
    import pandas as pd
    tard = np.maximum(np.asarray(F, float) - np.asarray(plan, float), 0)
    return pd.DataFrame({"hari_terlambat_rata": tard.mean(0), "hari_terlambat_p90": np.quantile(tard, 0.9, axis=0),
                         "biaya_rata": tard.mean(0) * denda, "biaya_p90": np.quantile(tard, 0.9, axis=0) * denda})


def narasi_biaya(nama, b0, b1, denda, ada_skenario, dummy=True):
    """b0, b1: baris biaya_telat (kondisi dasar, skenario) untuk satu milestone."""
    tag = " (denda DUMMY, hanya contoh mekanisme)" if dummy else ""
    out = [f"Dengan denda {fmt(denda, 1)} satuan/hari{tag}, perkiraan biaya keterlambatan {nama} pada kondisi dasar adalah **{fmt(b0.biaya_rata, 1)} satuan** "
           f"(rata-rata {fmt(b0.hari_terlambat_rata, 1)} hari terlambat); pada 10% simulasi terburuk biayanya paling sedikit {fmt(b0.biaya_p90, 1)} satuan."]
    if ada_skenario:
        d = b1.biaya_rata - b0.biaya_rata
        out.append(f"Skenario ini {'menambah' if d > 0 else 'mengurangi'} perkiraan biaya sebesar **{fmt(abs(d), 1)} satuan** "
                   f"(menjadi {fmt(b1.biaya_rata, 1)}); pada 10% simulasi terburuk biaya menjadi {fmt(b1.biaya_p90, 1)} satuan.")
    out.append("Hanya biaya denda yang dihitung. Biaya menganggur tenaga kerja dan galangan, penyimpanan, serta biaya tidak langsung belum dimodelkan karena datanya belum ada.")
    return out

def ringkasan_md(judul, bullet_dasar, aksi, status_asumsi):
    b = "\n".join(f"- {x}" for x in bullet_dasar)
    a = "\n".join(f"- {x}" for x in aksi) if aksi else "- (belum ada)"
    s = "\n".join(f"- {x}" for x in status_asumsi)
    return (f"# {judul}\n\n## Temuan utama\n{b}\n\n## Tindakan yang disarankan\n{a}\n\n## Status data dan asumsi\n{s}\n\n"
            "_Ringkasan dibuat otomatis oleh dashboard; baca sebagai perbandingan skenario, bukan prediksi mutlak._\n")