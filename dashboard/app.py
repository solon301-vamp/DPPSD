"""app.py - Dashboard Simulator What-If Milestone Perakitan Kapal (Streamlit).

Jalankan:  streamlit run app.py
Vendor memakai kode anonim (V###). Jadwal milestone dan pemetaan vendor adalah ASUMSI kalibrasi;
biaya percepatan, kapasitas vendor, dan denda bawaan adalah data DUMMY. Semuanya belum divalidasi
instansi (ganti pada halaman "Input Instansi").
"""
import io
import os
import time

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import engine as E
import insight as I

HERE = os.path.dirname(os.path.abspath(__file__))
IKON = os.path.join(HERE, "assets", "logo_pal_ikon.png")
st.set_page_config(page_title="What-If Simulator Shipyard", page_icon=(IKON if os.path.exists(IKON) else ":material/directions_boat:"), layout="wide")

NAVY, TEAL, ORANGE, RED, GREY, LIGHT = "#1F3A5F", "#1B998B", "#E07A1F", "#C8553D", "#8A94A6", "#DDE3EC"
CSS = """
<style>
.block-container{padding-top:3.6rem;padding-bottom:2rem;max-width:1400px}
h1{font-size:1.75rem!important;color:#1F3A5F} h2,h3{color:#1F3A5F}
[data-testid="stMetric"]{background:#F6F8FB;border:1px solid #DDE3EC;border-radius:10px;padding:10px 14px}
[data-testid="stMetricLabel"]{color:#5B6577}
.badge{display:inline-block;padding:2px 10px;border-radius:12px;font-size:.78rem;font-weight:600}
.b-warn{background:#FCE9D6;color:#9A4A06}.b-ok{background:#D9F2EE;color:#0B6B60}
.small{color:#5B6577;font-size:.85rem}
[data-testid="stSidebar"]{background:#F6F8FB;border-right:1px solid #DDE3EC}
[data-testid="stSidebar"] [role="radiogroup"]{gap:2px}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:9px 12px;border-radius:8px;width:100%;cursor:pointer}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#E8EEF6}
[data-testid="stSidebar"] label[data-selected="true"]{background:#DCE6F2;font-weight:600}
/* sembunyikan bulatan radio; aman: hanya mengenai div yang anaknya kosong (bulatan), teks menu tidak tersentuh */
[data-testid="stSidebar"] label[data-testid="stRadioOption"] div:not([data-testid="stMarkdownContainer"]):has(> div:empty){display:none}
.navgrp{font-size:.72rem;font-weight:700;letter-spacing:.06em;color:#5B6577;margin:14px 0 2px 4px}
.kredit{font-size:.74rem;color:#5B6577;line-height:1.35}
.hero{background:linear-gradient(120deg,#12294A 0%,#1F3A5F 55%,#1B7F8E 100%);color:#fff;border-radius:16px;padding:22px 28px;margin-bottom:14px}
.hero h1{color:#fff!important;font-size:1.65rem!important;margin:0 0 4px 0;padding:0}
.hero .sub{color:#C9D6E8;font-size:.92rem}
.chip{display:inline-block;padding:3px 11px;border-radius:999px;font-size:.76rem;font-weight:600;margin:8px 8px 0 0;background:rgba(255,255,255,.14);color:#fff;border:1px solid rgba(255,255,255,.25)}
.chip.warn{background:#FCE9D6;color:#9A4A06;border-color:#F3C99B}.chip.ok{background:#D9F2EE;color:#0B6B60;border-color:#9FD8CF}
.kpi{background:#fff;border:1px solid #DDE3EC;border-radius:12px;padding:14px 16px;box-shadow:0 1px 3px rgba(31,58,95,.06);height:100%}
.kpi-t{font-size:.8rem;font-weight:600;color:#5B6577;letter-spacing:.02em}
.kpi-v{font-size:2rem;font-weight:700;color:#12294A;line-height:1.15;margin:4px 0}
.kpi-s{font-size:.8rem;color:#5B6577}
.lv{display:inline-block;padding:1px 9px;border-radius:999px;font-size:.74rem;font-weight:700;color:#fff;margin-left:6px;vertical-align:middle}
.steps{display:flex;gap:8px;margin:6px 0 10px 0}
.step{flex:1;background:#fff;border:1px solid #DDE3EC;border-radius:10px;padding:10px 12px;border-left:5px solid #1B998B}
.step.pend{border-left-color:#E07A1F}.step b{display:block;font-size:.86rem;color:#12294A}.step span{font-size:.76rem;color:#5B6577}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)

DATA = E.DATA_DIR
PLOT = dict(template="simple_white", font=dict(family="Inter, Arial", size=13), margin=dict(l=10, r=10, t=44, b=10),
            paper_bgcolor="rgba(0,0,0,0)", hoverlabel=dict(bgcolor="white"), colorway=[NAVY, ORANGE, TEAL, RED, GREY])
PROFIL = ["Dummy bervariasi", "Seragam (sesuai laporan)", "Data instansi (isi sendiri)"]


# ------------------------------------------------------------------ utilitas
fmt = I.fmt


@st.cache_resource
def get_model():
    return E.load_model()


@st.cache_data
def read(name):
    return pd.read_csv(os.path.join(DATA, name))


MODEL = get_model()
MS_COLS = ["milestone", "pendahulu", "durasi", "vendor", "rencana_selesai"]


def init_state():
    ss = st.session_state
    if "ms" not in ss:
        ss.ms = read("milestone_asumsi.csv")[MS_COLS].copy()
        ss.vc = pd.DataFrame(columns=["vendor", "biaya_per_hari", "kapasitas_hari"])
        ss.profil = PROFIL[0]
        ss.denda = float(read("dummy_parameter.csv").nilai.iloc[0])
        ss.valid = dict(jadwal=False, biaya=False, kapasitas=False)
        ss.valid_oleh = ""
        ss.scen = None


init_state()
ss = st.session_state


def get_net():
    try:
        return E.build_net(ss.ms, MODEL.par), None
    except Exception as ex:  # tampilkan pesan, jangan crash
        return None, str(ex)


def vendor_cost_cap(net):
    """Biaya per hari dan kapasitas (hari) per vendor menurut profil aktif."""
    cost, cap = {v: 1.0 for v in net.vendors}, {v: 30 for v in net.vendors}
    if ss.profil == PROFIL[0]:
        d = read("dummy_biaya_kapasitas.csv").set_index("vendor")
        for v in net.vendors:
            if v in d.index:
                cost[v], cap[v] = float(d.loc[v, "biaya_per_hari"]), float(d.loc[v, "kapasitas_hari"])
    elif ss.profil == PROFIL[2]:
        for r in ss.vc.itertuples():
            if r.vendor in cost:
                if pd.notna(r.biaya_per_hari):
                    cost[r.vendor] = float(r.biaya_per_hari)
                if pd.notna(r.kapasitas_hari):
                    cap[r.vendor] = float(r.kapasitas_hari)
    return cost, cap


def profil_label():
    return {PROFIL[0]: "DUMMY (acak, seed tetap)", PROFIL[1]: "seragam (asumsi laporan)", PROFIL[2]: "input pengguna"}[ss.profil]


def banner():
    v = ss.valid
    if all(v.values()):
        st.success(f"Jadwal milestone, biaya percepatan, dan kapasitas vendor ditandai TERVALIDASI instansi"
                   f"{' oleh ' + ss.valid_oleh if ss.valid_oleh else ''}.", icon="✅")
    else:
        belum = [k for k, ok in v.items() if not ok]
        dummy = " Biaya, kapasitas, dan denda memakai data **DUMMY**." if ss.profil == PROFIL[0] else ""
        st.warning("Hasil memakai **asumsi** yang belum divalidasi instansi: " + ", ".join(belum) + "." + dummy +
                   " Baca peluang terlambat sebagai perbandingan antarskenario, bukan nilai mutlak. "
                   "Perbarui di halaman **Input Instansi**.", icon="⚠️")


def insight_box(lines, judul="Interpretasi"):
    with st.container(border=True):
        st.markdown(f"**:material/insights: {judul}**")
        st.markdown("\n".join(f"- {x}" for x in lines))


@st.cache_data(show_spinner=False, max_entries=64)
def run(ms_json, metode, n, seed, delay, speed):
    net = E.build_net(pd.read_json(io.StringIO(ms_json)), MODEL.par)
    U = E.unif(metode, n, net.d, seed)
    t0 = time.perf_counter()
    base_T, base_F = E.simulate(U, MODEL, net)
    T, F = E.simulate(U, MODEL, net, dict(delay), dict(speed))
    return base_F, F, time.perf_counter() - t0


@st.cache_data(show_spinner=False, max_entries=32)
def tornado(ms_json, metode, n, seed, ti, hari):
    """Dampak menunda satu vendor sebesar `hari` hari terhadap milestone ti (dibanding kondisi dasar)."""
    net = E.build_net(pd.read_json(io.StringIO(ms_json)), MODEL.par)
    U = E.unif(metode, n, net.d, seed)
    F0 = E.simulate(U, MODEL, net)[1][:, ti]
    p0, q0 = (F0 > net.plan[ti]).mean(), np.quantile(F0, .9)
    rows = []
    for v in net.vendors:
        F = E.simulate(U, MODEL, net, {v: hari})[1][:, ti]
        rows.append(dict(vendor=v, naik_p=((F > net.plan[ti]).mean() - p0) * 100, naik_p90=np.quantile(F, .9) - q0))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ sidebar
PAGES = ["Ringkasan", "Simulator What-If", "Rekomendasi & Alokasi", "Perbandingan Metode", "Sensitivitas",
         "Kualitas Data & Model", "Input Instansi", "Panduan & Interpretasi"]
ICONS = {"Ringkasan": ":material/dashboard:", "Simulator What-If": ":material/tune:", "Rekomendasi & Alokasi": ":material/lightbulb:",
         "Perbandingan Metode": ":material/compare_arrows:", "Sensitivitas": ":material/query_stats:",
         "Kualitas Data & Model": ":material/database:", "Input Instansi": ":material/fact_check:",
         "Panduan & Interpretasi": ":material/menu_book:"}
LOGO = os.path.join(HERE, "assets", "logo_pal.png")
with st.sidebar:
    if os.path.exists(LOGO):
        st.image(LOGO, width=150)
    st.markdown("### Simulator What-If")
    st.caption("Keterlambatan vendor → milestone perakitan kapal")
    st.markdown('<div class="navgrp">JELAJAHI HASIL</div>', unsafe_allow_html=True)
    page = st.radio("Halaman", PAGES, label_visibility="collapsed", format_func=lambda p: f"{ICONS[p]} {p}")
    st.divider()
    st.markdown("**Pengaturan simulasi**")
    metode = st.selectbox("Metode sampling", E.METODE, index=2,
                          help="Monte Carlo biasa, Latin Hypercube (LHS), atau Sobol terandomisasi (QMC).")
    n = st.select_slider("Jumlah sampel (N)", options=[256, 512, 1024, 2048, 4096, 8192, 16384], value=4096,
                         help="Pangkat dua agar deret Sobol seimbang.")
    seed = st.number_input("Seed", 0, 10 ** 6, 123, help="Seed sama menghasilkan hasil identik (reprodusibel).")
    amb = st.slider("Ambang risiko P(terlambat)", 0.05, 0.80, I.AMBANG, 0.05,
                    help="Batas Rendah/Sedang/Tinggi. Ambang internal proyek, bukan standar baku; sesuaikan dengan kebijakan instansi.")
    st.caption("Data: log pengadaan PO berstatus *purchase*, vendor dianonimkan (V###).")
    st.markdown('<div class="kredit">Proyek magang PMT Manajemen Data, PT PAL Indonesia. '
                'Bukan aplikasi resmi perusahaan; nilai bawaan adalah asumsi/dummy.</div>', unsafe_allow_html=True)

NET, ERR = get_net()
_v = ss.valid
_chip_val = ('<span class="chip ok">Asumsi tervalidasi instansi</span>' if all(_v.values())
             else f'<span class="chip warn">Validasi instansi: {sum(_v.values())}/3 selesai</span>')
_chip_prof = f'<span class="chip warn">Biaya dan kapasitas: {profil_label()}</span>'
st.markdown(f"""<div class="hero"><h1>Simulator What-If Milestone Perakitan Kapal</h1>
<div class="sub">Dampak keterlambatan vendor terhadap milestone perakitan kapal · Latin Hypercube Sampling dan Quasi-Monte Carlo · data pengadaan PT PAL Indonesia (anonim)</div>
<span class="chip">{metode}</span><span class="chip">N = {n:,}</span><span class="chip">Seed {int(seed)}</span>{_chip_val}{_chip_prof}</div>""".replace(",", "."), unsafe_allow_html=True)
if NET is None:
    st.error(f"Jadwal milestone tidak valid: {ERR}. Perbaiki di halaman **Input Instansi**.")
    if page != "Input Instansi":
        st.stop()
else:
    banner()


# ------------------------------------------------------------------ halaman 0
def kpi(judul, nilai, sub, warna=NAVY, lv=None):
    chip = f'<span class="lv" style="background:{I.WARNA[lv]}">{lv}</span>' if lv else ""
    return (f'<div class="kpi" style="border-top:4px solid {warna}"><div class="kpi-t">{judul}</div>'
            f'<div class="kpi-v">{nilai}{chip}</div><div class="kpi-s">{sub}</div></div>')


def gauge(p, nama):
    a0, a1 = amb[0] * 100, amb[1] * 100
    fig = go.Figure(go.Indicator(mode="gauge", value=p * 100, title=dict(text=f"P(terlambat) {nama}", font=dict(size=14)),
                                 gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=NAVY, thickness=.28),
                                            steps=[dict(range=[0, a0], color="#CDEBE6"), dict(range=[a0, a1], color="#F9DDBF"), dict(range=[a1, 100], color="#F1C4BA")],
                                            threshold=dict(line=dict(color=RED, width=3), thickness=.85, value=a1))))
    fig.add_annotation(text=f"<b>{fmt(p, 1, True)}</b>", x=.5, y=.12, xref="paper", yref="paper", showarrow=False, font=dict(size=30, color=NAVY))
    fig.update_layout(**{**PLOT, "margin": dict(l=40, r=45, t=60, b=10)}, height=250)
    return fig


def page_ringkasan():
    F0, _, _ = run(ss.ms.to_json(), metode, n, int(seed), (), ())
    sm = E.summarize(F0, NET)
    last = len(NET.names) - 1
    nama = NET.names[last]
    U = E.unif(metode, n, NET.d, int(seed))
    ci = E.critical_index(U, MODEL, NET, None, None, last).sort_values(ascending=False)
    cost, cap = vendor_cost_cap(NET)
    p, p90 = float(sm.p_terlambat[last]), float(sm.p90[last])
    lv = I.level(p, amb)
    pn = read("15_ringkasan_penanda.csv"); tot = int(pn.jumlah_baris.sum()); mod = int(pn.iloc[-1].jumlah_baris)
    c = st.columns(4)
    c[0].markdown(kpi(f"P(terlambat) {nama}", fmt(p, 1, True), "kondisi dasar, tanpa penundaan", ORANGE, lv), unsafe_allow_html=True)
    c[1].markdown(kpi("P90 penyelesaian (hari)", fmt(p90, 0), f"rencana {NET.plan[last]:.0f} hari; selisih {p90 - NET.plan[last]:+.0f}", RED), unsafe_allow_html=True)
    c[2].markdown(kpi("Vendor paling kritis", ci.index[0], f"penentu jalur pada {fmt(ci.iloc[0] * 100, 0)}% simulasi", TEAL), unsafe_allow_html=True)
    c[3].markdown(kpi("Data dimodelkan", fmt(mod, 0), f"{fmt(mod / tot, 1, True)} dari {fmt(tot, 0)} baris log", NAVY), unsafe_allow_html=True)
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    # ---- ringkasan eksekutif
    rk = E.single_ranking(U, MODEL, NET, 20, target=last)
    dasar = I.narasi_dasar(nama, p, p90, NET.plan[last], ci.index[0], float(ci.iloc[0]), amb)
    aksi = []
    for r in rk.head(3).itertuples():
        pas = cap.get(r.vendor, 0) >= 20
        aksi.append(f"Percepat **{r.vendor}** 20 hari: P90 {nama} turun {fmt(r.turun_p90_hari, 0)} hari dan peluang terlambat turun "
                    f"{fmt(r.turun_p_terlambat_poin, 1)} poin" + ("" if pas else f" (kapasitas {cap[r.vendor]:g} hari, kurang dari 20; kecilkan besar percepatan)"))
    stat = ["Log PO: data aktual PT PAL (vendor dianonimkan).",
            "Jadwal milestone dan pemetaan vendor: asumsi kalibrasi, belum divalidasi instansi.",
            f"Biaya, kapasitas, dan denda: {profil_label()}.", f"Validasi instansi: {sum(ss.valid.values())} dari 3 asumsi."]
    g, t = st.columns([1, 1.7])
    g.plotly_chart(gauge(p, nama), width="stretch")
    with t:
        insight_box(dasar, "Ringkasan eksekutif")
        insight_box(aksi, "Tindakan yang disarankan (berdasarkan asumsi saat ini)")
    st.download_button("Unduh ringkasan eksekutif (.md)", I.ringkasan_md(f"Ringkasan risiko {nama}", [x.replace("**", "") for x in dasar],
                                                                          [x.replace("**", "") for x in aksi], stat).encode(),
                       "ringkasan_eksekutif.md", "text/markdown")

    # ---- tabel risiko per milestone
    st.markdown("##### Risiko per milestone")
    rt = pd.DataFrame({"Milestone": NET.names, "Rencana (hari)": NET.plan, "P(terlambat) (%)": sm.p_terlambat * 100,
                       "P50 (hari)": sm.p50, "P90 (hari)": sm.p90, "Tingkat": [I.level(x, amb) for x in sm.p_terlambat],
                       "Biaya terlambat diharapkan": I.biaya_telat(F0, NET.plan, ss.denda).biaya_rata.to_numpy()})
    st.dataframe(rt, hide_index=True, width="stretch", column_config={
        "P(terlambat) (%)": st.column_config.ProgressColumn("P(terlambat) (%)", min_value=0, max_value=100, format="%.1f"),
        "Rencana (hari)": st.column_config.NumberColumn(format="%.0f"), "P50 (hari)": st.column_config.NumberColumn(format="%.0f"),
        "P90 (hari)": st.column_config.NumberColumn(format="%.0f"),
        "Biaya terlambat diharapkan": st.column_config.NumberColumn("Biaya terlambat diharapkan (satuan, DUMMY)", format="%.1f")})
    w = int(sm.p_terlambat.idxmax())
    sebaran = (sm.p_terlambat.max() - sm.p_terlambat.min()) * 100
    if sebaran < 3:
        st.caption(f"Cara membaca: P(terlambat) hampir sama di semua milestone (selisih {fmt(sebaran, 1)} poin). Ini **artefak kalibrasi**, bukan temuan: "
                   "jadwal rencana saat ini ditetapkan pada kuantil 60% simulasi dasar, sehingga peluang terlambat otomatis mendekati 40%. "
                   "Angka akan berbeda bermakna setelah jadwal resmi instansi dimasukkan; sampai saat itu bacalah dampak *perubahan* (skenario), bukan tingkat dasarnya.")
    else:
        st.caption(f"Cara membaca: milestone paling berisiko adalah {NET.names[w]} ({fmt(sm.p_terlambat[w], 1, True)}). "
                   "Milestone hilir mewarisi keterlambatan hulu sehingga risikonya cenderung menumpuk ke milestone akhir.")

    st.markdown("##### Perkiraan biaya proyek terhambat")
    bt = I.biaya_telat(F0, NET.plan, ss.denda)
    b_last = bt.iloc[last]
    cb = st.columns(3)
    cb[0].metric(f"Biaya terlambat diharapkan ({nama})", f"{fmt(b_last.biaya_rata, 1)} satuan", f"{fmt(b_last.hari_terlambat_rata, 1)} hari x denda {fmt(ss.denda, 1)}", delta_color="off")
    cb[1].metric("Skenario buruk (10% terburuk)", f"{fmt(b_last.biaya_p90, 1)} satuan", f"{fmt(b_last.hari_terlambat_p90, 0)} hari terlambat", delta_color="off")
    cb[2].metric("Total semua milestone (diharapkan)", f"{fmt(bt.biaya_rata.sum(), 1)} satuan", "milestone saling bergantung; jangan dijumlah sebagai biaya proyek", delta_color="off")
    insight_box(I.narasi_biaya(nama, b_last, b_last, ss.denda, False, ss.denda == float(read("dummy_parameter.csv").nilai.iloc[0])), "Membaca biaya keterlambatan")
    st.markdown("##### Alur proyek dan status")
    vs = ss.valid
    steps = [("1 Data", "Audit kualitas dan anonimisasi", True), ("2 Model", "Lead time per vendor", True),
             ("3 Simulasi", "MC, LHS, Sobol (QMC)", True), ("4 Dashboard", f"{len(PAGES)} halaman, 26 skenario uji", True),
             ("5 Validasi instansi", f"{sum(vs.values())} dari 3 asumsi tervalidasi", all(vs.values()))]
    st.markdown('<div class="steps">' + "".join(f'<div class="step{"" if ok else " pend"}"><b>{a}</b><span>{b}</span></div>' for a, b, ok in steps) + '</div>', unsafe_allow_html=True)
    a, b = st.columns([1.5, 1])
    with a:
        pc = sm.p_terlambat.to_numpy()
        fig = go.Figure()
        fig.add_bar(y=NET.names, x=NET.dur, base=NET.start_min, orientation="h", name="Jendela rencana",
                    marker=dict(color=pc, colorscale=[[0, TEAL], [.5, ORANGE], [1, RED]], cmin=0, cmax=max(.6, pc.max()),
                                colorbar=dict(title=dict(text="P(terlambat)", side="top"), tickformat=".0%", len=.6, thickness=12, x=1.02)),
                    hovertemplate="%{y}<br>mulai %{base:.0f}, selesai rencana %{customdata:.0f}<extra></extra>", customdata=NET.plan)
        for i, m in enumerate(NET.names):
            fig.add_trace(go.Scatter(x=[sm.p50[i], sm.p90[i]], y=[m, m], mode="lines+markers", line=dict(color=NAVY, width=3),
                                     marker=dict(symbol="line-ns", size=12, line=dict(width=2, color=NAVY)), showlegend=i == 0, name="P50–P90 simulasi"))
        fig.update_layout(**PLOT, height=360, title="Linimasa milestone: rencana vs sebaran simulasi", yaxis=dict(autorange="reversed"),
                          xaxis_title="Hari sejak awal proyek", legend=dict(orientation="h", y=-0.3))
        st.plotly_chart(fig, width="stretch")
        st.caption("Cara membaca: bar = jendela rencana, warna = peluang terlambat; garis navy = rentang P50–P90 simulasi. "
                   "Bila garis navy melewati ujung kanan bar, milestone cenderung molor.")
    with b:
        top = ci.head(6).sort_values()
        fig = go.Figure(go.Bar(x=top.values * 100, y=top.index, orientation="h", marker_color=TEAL))
        fig.update_layout(**PLOT, height=360, title=f"Vendor penentu {nama}", xaxis_title="% simulasi")
        st.plotly_chart(fig, width="stretch")
        st.caption("Cara membaca: persentase simulasi saat vendor tersebut menjadi penentu jalur kritis.")
    sk = read("08_skenario_whatif.csv")
    mlast = sk.milestone.iloc[-1]
    hm = sk[(sk.metode == "Sobol (QMC)") & (sk.milestone == mlast) & (sk.vendor_tunda != "(tidak ada)")]
    pv = hm.pivot_table(index="vendor_tunda", columns="penundaan_hari", values="p_terlambat") * 100
    pv = pv.sort_values(pv.columns[-1], ascending=False)
    base_p = float(sk[(sk.metode == "Sobol (QMC)") & (sk.milestone == mlast) & (sk.vendor_tunda == "(tidak ada)")].p_terlambat.iloc[0]) * 100
    fig = go.Figure(go.Heatmap(z=pv.values, x=[f"+{c} hari" for c in pv.columns], y=pv.index, colorscale=[[0, "#EAF6F4"], [.5, "#F6C48A"], [1, RED]],
                               text=[[fmt(v, 0) + "%" for v in r] for r in pv.values], texttemplate="%{text}", colorbar=dict(title="%")))
    fig.update_layout(**PLOT, height=380, title=f"Peta risiko: P(terlambat) {mlast} bila satu vendor ditunda (jadwal asumsi laporan, Sobol N = 4.096)",
                      yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, width="stretch")
    naik = pv.iloc[:, -1] - base_p
    insensitif = int((naik < 1).sum())
    insight_box([f"Tanpa penundaan, peluang {mlast} terlambat {fmt(base_p, 1)}%. Penundaan {pv.columns[-1]} hari pada **{naik.idxmax()}** menaikkannya hingga {fmt(pv.iloc[:, -1].max(), 0)}%.",
                 f"{insensitif} dari {len(pv)} vendor tidak menaikkan risiko lebih dari 1 poin meski tertunda {pv.columns[-1]} hari; mereka bukan prioritas pemantauan.",
                 "Peta ini memakai jadwal asumsi pada laporan dan tidak berubah saat jadwal di halaman Input Instansi diedit."], "Membaca peta risiko")
    st.info("Gunakan **Simulator What-If** untuk skenario sendiri, **Rekomendasi & Alokasi** untuk mitigasi, dan **Input Instansi** "
            "untuk mengganti asumsi dengan data yang sudah divalidasi.", icon=":material/info:")


# ------------------------------------------------------------------ halaman 1
def page_sim():
    cost, cap = vendor_cost_cap(NET)
    sc = ss.scen
    if sc is None or list(sc.vendor) != NET.vendors:
        ss.scen = pd.DataFrame({"vendor": NET.vendors, "tunda_hari": 0, "percepat_hari": 0})
        # skenario dapat dibagikan lewat tautan, mis. ?tunda=V042:30,V058:15&percepat=V025:10
        for q, col in (("tunda", "tunda_hari"), ("percepat", "percepat_hari")):
            for item in st.query_params.get(q, "").split(","):
                v, _, x = item.partition(":")
                if v in NET.vendors and x.isdigit():
                    ss.scen.loc[ss.scen.vendor == v, col] = int(x)
    c1, c2 = st.columns([1.25, 2.4])
    with c1:
        st.subheader("Skenario")
        tgt_name = st.selectbox("Milestone yang dipantau", NET.names, index=len(NET.names) - 1)
        st.caption("Isi penundaan (vendor terlambat) atau percepatan (mitigasi) per vendor, dalam hari.")
        ed = st.data_editor(ss.scen, hide_index=True, disabled=["vendor"], width="stretch", key="scen_editor",
                            column_config={"tunda_hari": st.column_config.NumberColumn("Tunda (hari)", min_value=0, max_value=365, step=5),
                                           "percepat_hari": st.column_config.NumberColumn("Percepat (hari)", min_value=0, max_value=200, step=5)})
        ss.scen = ed
        over = [v for v, x in zip(ed.vendor, ed.percepat_hari) if x > cap.get(v, 1e9)]
        if over:
            st.warning("Percepatan melebihi kapasitas vendor: " + ", ".join(over))
    delay = tuple((v, int(x)) for v, x in zip(ed.vendor, ed.tunda_hari) if x)
    speed = tuple((v, int(x)) for v, x in zip(ed.vendor, ed.percepat_hari) if x)
    F0, F1, dt = run(ss.ms.to_json(), metode, n, int(seed), delay, speed)
    ti = NET.names.index(tgt_name)
    s0, s1 = E.summarize(F0, NET).iloc[ti], E.summarize(F1, NET).iloc[ti]
    with c2:
        st.subheader(f"Dampak pada {tgt_name}")
        k = st.columns(4)
        k[0].metric("P(terlambat)", fmt(s1.p_terlambat, 1, True), f"{(s1.p_terlambat - s0.p_terlambat) * 100:+.1f} poin".replace(".", ","), delta_color="inverse")
        k[1].metric("P50 (hari)", fmt(s1.p50, 0), f"{s1.p50 - s0.p50:+.0f}" if abs(s1.p50 - s0.p50) >= 0.5 else "tidak berubah", delta_color="inverse" if abs(s1.p50 - s0.p50) >= 0.5 else "off")
        k[2].metric("P90 (hari)", fmt(s1.p90, 0), f"{s1.p90 - s0.p90:+.0f}", delta_color="inverse")
        k[3].metric("Rata-rata terlambat (hari)", fmt(s1.rata_keterlambatan_hari, 1), f"{s1.rata_keterlambatan_hari - s0.rata_keterlambatan_hari:+.1f}".replace(".", ","), delta_color="inverse")
        b0, b1 = I.biaya_telat(F0, NET.plan, ss.denda).iloc[ti], I.biaya_telat(F1, NET.plan, ss.denda).iloc[ti]
        kb = st.columns(2)
        kb[0].metric("Biaya terlambat diharapkan (satuan)", fmt(b1.biaya_rata, 1), f"{b1.biaya_rata - b0.biaya_rata:+.1f}".replace(".", ","), delta_color="inverse")
        kb[1].metric("Biaya 10% simulasi terburuk (satuan)", fmt(b1.biaya_p90, 1), f"{b1.biaya_p90 - b0.biaya_p90:+.1f}".replace(".", ","), delta_color="inverse")
        plan = NET.plan[ti]
        lo, hi = plan * 0.85, plan * 2.2
        e0, h0 = E.histogram(F0[:, ti], lo, hi)
        e1, h1 = E.histogram(F1[:, ti], lo, hi)
        mid = (e0[:-1] + e0[1:]) / 2
        fig = go.Figure()
        fig.add_bar(x=mid, y=h0 * 100, name="Kondisi dasar", marker_color=LIGHT)
        fig.add_bar(x=mid, y=h1 * 100, name="Skenario", marker_color=ORANGE, opacity=.75)
        fig.add_vline(x=plan, line_color=NAVY, line_dash="dash", annotation_text=f"Rencana {plan:.0f}", annotation_position="top left")
        fig.add_vline(x=s1.p90, line_color=RED, line_dash="dot", annotation_text=f"P90 {s1.p90:.0f}", annotation_position="top right")
        fig.update_layout(**PLOT, barmode="overlay", height=330, xaxis_title="Hari penyelesaian", yaxis_title="% simulasi",
                          legend=dict(orientation="h", y=1.12), title="Sebaran waktu penyelesaian")
        st.plotly_chart(fig, width="stretch")
        insight_box(I.narasi_skenario(tgt_name, s0, s1, bool(delay or speed), amb) + I.narasi_biaya(tgt_name, b0, b1, ss.denda, bool(delay or speed), True)[1:],
                    f"Interpretasi skenario (risiko skenario: {I.level(s1.p_terlambat, amb)})")
    st.caption(f"Waktu hitung simulasi (dasar + skenario): {dt * 1000:.0f} ms untuk {fmt(n, 0)} sampel ({metode}).")
    a, b = st.columns([1.3, 1])
    with a:
        sm0, sm1 = E.summarize(F0, NET), E.summarize(F1, NET)
        fig = go.Figure()
        for i, m in enumerate(NET.names):
            fig.add_trace(go.Scatter(x=[sm1.p50[i], sm1.p90[i]], y=[m, m], mode="lines", line=dict(color=ORANGE, width=8), showlegend=i == 0, name="P50–P90 skenario"))
            fig.add_trace(go.Scatter(x=[sm0.p50[i], sm0.p90[i]], y=[m, m], mode="lines", line=dict(color=LIGHT, width=3), showlegend=i == 0, name="P50–P90 dasar"))
        fig.add_trace(go.Scatter(x=NET.plan, y=NET.names, mode="markers", marker=dict(symbol="diamond", size=11, color=NAVY), name="Rencana"))
        fig.update_layout(**PLOT, height=330, title="Seluruh milestone: rencana vs rentang P50–P90", yaxis=dict(autorange="reversed"),
                          legend=dict(orientation="h", y=-0.12))
        st.plotly_chart(fig, width="stretch")
    with b:
        ci = E.critical_index(E.unif(metode, n, NET.d, int(seed)), MODEL, NET, dict(delay), dict(speed), ti)
        ci = ci.sort_values()
        fig = go.Figure(go.Bar(x=ci.values * 100, y=ci.index, orientation="h", marker_color=TEAL))
        fig.update_layout(**PLOT, height=330, title=f"Vendor penentu jalur menuju {tgt_name}", xaxis_title="% simulasi vendor menjadi penentu")
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Sisa {fmt((1 - ci.sum()) * 100, 0)}% simulasi ditentukan oleh jadwal rencana (tidak ada keterlambatan material).")
    out = pd.DataFrame({"milestone": NET.names, "rencana": NET.plan,
                        "P(terlambat) dasar": sm0.p_terlambat, "P(terlambat) skenario": sm1.p_terlambat,
                        "P50 skenario": sm1.p50, "P90 dasar": sm0.p90, "P90 skenario": sm1.p90})
    st.dataframe(out.style.format({"P(terlambat) dasar": "{:.1%}", "P(terlambat) skenario": "{:.1%}", "P50 skenario": "{:.0f}", "P90 dasar": "{:.0f}", "P90 skenario": "{:.0f}", "rencana": "{:.0f}"}),
                 hide_index=True, width="stretch")
    st.download_button("Unduh hasil skenario (CSV)", out.to_csv(index=False).encode(), "hasil_skenario.csv", "text/csv")

    st.markdown(f"##### Vendor mana yang paling berbahaya bila tertunda? (menuju {tgt_name})")
    hari_t = st.select_slider("Besar penundaan uji (hari)", [15, 30, 45, 60], value=30, key="hari_t")
    tn = tornado(ss.ms.to_json(), metode, n, int(seed), ti, hari_t)
    a, b = st.columns(2)
    for col, key, title, color in ((a, "naik_p", "Kenaikan P(terlambat) (poin %)", ORANGE), (b, "naik_p90", "Pergeseran P90 (hari)", RED)):
        d = tn.sort_values(key)
        fig = go.Figure(go.Bar(x=d[key], y=d.vendor, orientation="h", marker_color=color))
        fig.update_layout(**PLOT, height=330, title=title)
        col.plotly_chart(fig, width="stretch")
    insight_box(I.narasi_tornado(tn, tgt_name, hari_t) + ["Uji ini menunda satu vendor sekali (terhadap kondisi dasar), terpisah dari tabel skenario di atas."], "Membaca analisis tornado")


# ------------------------------------------------------------------ halaman 2
def page_rek():
    cost, cap = vendor_cost_cap(NET)
    st.subheader("Rekomendasi mitigasi dan alokasi percepatan")
    if ss.profil == PROFIL[0]:
        st.warning("Biaya, kapasitas, dan denda per vendor memakai data **DUMMY**. Urutan efisiensi biaya dan alokasi optimal di bawah "
                   "hanya contoh cara kerja sampai data instansi tersedia.", icon=":material/science:")
    tgt_name = st.selectbox("Milestone tujuan", NET.names, index=len(NET.names) - 1, key="tgt2")
    ti = NET.names.index(tgt_name)
    U = E.unif(metode, n, NET.d, int(seed))
    st.markdown("##### 1. Ranking: percepat satu vendor")
    pc = st.segmented_control("Besar percepatan (hari)", [10, 20, 30], default=20) or 20
    rk = E.single_ranking(U, MODEL, NET, pc, target=ti)
    rk["efisiensi"] = rk.turun_p90_hari / np.maximum([cost[v] * pc for v in rk.vendor], 1e-9)
    a, b, c3 = st.columns(3)
    for col, key, title, color in ((a, "turun_p90_hari", "Penurunan P90 (hari)", NAVY), (b, "turun_p_terlambat_poin", "Penurunan P(terlambat) (poin %)", TEAL),
                                   (c3, "efisiensi", "Penurunan P90 per satuan biaya", ORANGE)):
        d = rk.sort_values(key)
        fig = go.Figure(go.Bar(x=d[key], y=d.vendor, orientation="h", marker_color=color))
        fig.update_layout(**PLOT, height=330, title=title)
        col.plotly_chart(fig, width="stretch")
    t1, t2 = rk.iloc[0], rk.sort_values("efisiensi", ascending=False).iloc[0]
    baris = [f"**{t1.vendor}** memberi penurunan P90 terbesar ({fmt(t1.turun_p90_hari, 0)} hari untuk percepatan {pc} hari)."]
    baris.append(f"**{t2.vendor}** juga paling efisien per satuan biaya." if t2.vendor == t1.vendor else
                 f"Per satuan biaya, **{t2.vendor}** paling efisien ({fmt(t2.efisiensi, 2)} hari P90 per satuan biaya), berbeda dari vendor dengan penurunan terbesar.")
    nol = int((rk.turun_p90_hari < 0.5).sum())
    if nol:
        baris.append(f"{nol} dari {len(rk)} vendor hampir tidak menurunkan P90 bila dipercepat; percepatan pada vendor itu tidak efektif.")
    kurang = [v for v in rk.head(5).vendor if cap[v] < pc]
    if kurang:
        baris.append("Kapasitas percepatan lebih kecil dari besar percepatan yang diuji pada: " + ", ".join(kurang) + ".")
    baris.append("Vendor dengan PO terbanyak belum tentu paling berpengaruh; yang menentukan adalah posisi pada jalur kritis dan ketidakpastian lead time.")
    insight_box(baris, "Membaca ranking")
    st.markdown("##### 2. Optimasi alokasi (greedy dengan bilangan acak bersama)")
    c = st.columns(5)
    by = c[0].radio("Anggaran dalam", ["hari", "biaya"], horizontal=True)
    budget = c[1].number_input("Anggaran", 10.0, 1000.0, 60.0, 10.0)
    tipe_lbl = c[2].selectbox("Tujuan", ["P90", "P(terlambat)", "Rata-rata keterlambatan"])
    tipe = {"P90": "p90", "P(terlambat)": "p", "Rata-rata keterlambatan": "tard"}[tipe_lbl]
    step = c[3].selectbox("Langkah (hari)", [5, 10, 15], index=1)
    go_btn = c[4].button("Jalankan optimasi", type="primary")
    st.caption("Biaya per hari dan kapasitas per vendor mengikuti profil di halaman *Input Instansi*. "
               "Optimasi memakai sampel sesuai pengaturan samping; hasilnya diuji pada sampel validasi terpisah (Sobol, N = 32.768).")
    okey = (ss.ms.to_json(), metode, n, int(seed), by, budget, tipe, step, ti, ss.profil, ss.vc.to_json())
    if go_btn or "opt_res" in ss and ss.get("opt_key") == okey:
        if go_btn or ss.get("opt_key") != okey:
            t0 = time.perf_counter()
            x, info = E.greedy_alloc(U, MODEL, NET, budget, tipe, cost, cap, step, by, target=ti)
            Uv = E.unif("Sobol (QMC)", 2 ** 15, NET.d, 78)
            rank = list(rk.vendor)
            top3 = {v: 0 for v in NET.vendors}
            kk = int(info["hari"] // step) or int(budget // step)
            for i in range(kk):
                top3[rank[i % 3]] += step
            unif_ = {v: info["hari"] / NET.d for v in NET.vendors}
            rng = np.random.default_rng(5)
            acak = {v: 0 for v in NET.vendors}
            for _ in range(kk):
                acak[NET.vendors[rng.integers(NET.d)]] += step
            strat = {"Optimasi greedy": x, "Top-3 ranking tunggal": top3, "Seragam": unif_, "Acak": acak}
            res = pd.DataFrame(
                [dict(strategi=k, nilai=E.evaluate_alloc(Uv, MODEL, NET, v, tipe, target=ti), hari=sum(v.values()),
                      biaya=sum(cost[q] * h for q, h in v.items()), alokasi=", ".join(f"{q}:{h:g}" for q, h in v.items() if h))
                 for k, v in strat.items()])
            base = E.evaluate_alloc(Uv, MODEL, NET, {}, tipe, target=ti)
            ss.opt_res, ss.opt_key, ss.opt_base, ss.opt_dt = res, okey, base, time.perf_counter() - t0
            ss.opt_jejak, ss.opt_x = info["jejak"], x
        res, base = ss.opt_res, ss.opt_base
        pctf = tipe == "p"
        fmtv = (lambda v: fmt(v, 1, True)) if pctf else (lambda v: fmt(v, 1))
        m = st.columns(3)
        best = res.iloc[0]
        m[0].metric(f"{tipe_lbl} tanpa percepatan", fmtv(base))
        m[1].metric(f"{tipe_lbl} setelah optimasi", fmtv(best.nilai), (f"{(best.nilai - base) * 100:+.1f} poin" if pctf else f"{best.nilai - base:+.1f} hari").replace(".", ","), delta_color="inverse")
        m[2].metric("Biaya terpakai (satuan)", fmt(best.biaya, 0), f"{best.hari:g} hari percepatan", delta_color="off")
        fig = go.Figure(go.Bar(x=res.strategi, y=res.nilai * (100 if pctf else 1), marker_color=[ORANGE, NAVY, GREY, LIGHT]))
        fig.add_hline(y=base * (100 if pctf else 1), line_dash="dash", line_color=RED, annotation_text="tanpa percepatan")
        sc_ = 100 if pctf else 1
        lo_, hi_ = min(res.nilai.min(), base) * sc_, max(res.nilai.max(), base) * sc_
        fig.update_layout(**PLOT, height=320, title=f"{tipe_lbl} pada sampel validasi (sumbu dipotong agar selisih terlihat)", yaxis_title="%" if pctf else "hari",
                          yaxis_range=[lo_ - (hi_ - lo_) * 0.6, hi_ + (hi_ - lo_) * 0.25])
        st.plotly_chart(fig, width="stretch")
        insight_box(I.narasi_strategi(res, tipe_lbl, pctf), "Membandingkan strategi alokasi")
        show = res.copy()
        show["nilai"] = show.nilai.map(fmtv)
        st.dataframe(show.rename(columns={"nilai": tipe_lbl, "hari": "hari percepatan", "biaya": "biaya (satuan)"}), hide_index=True, width="stretch")
        # kurva anggaran dan sebaran alokasi
        jj = ss.opt_jejak
        fa, fb = st.columns(2)
        xs = [j[1] if by == "biaya" else j[0] for j in jj]
        ys = [j[2] * (100 if pctf else 1) for j in jj]
        fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=NAVY, width=3), marker=dict(size=7)))
        fig.update_layout(**PLOT, height=320, title=f"Kurva manfaat: {tipe_lbl} vs anggaran terpakai", xaxis_title="Biaya terpakai (satuan)" if by == "biaya" else "Hari percepatan terpakai",
                          yaxis_title="%" if pctf else "hari")
        fa.plotly_chart(fig, width="stretch")
        xa = pd.Series(ss.opt_x); xa = xa[xa > 0].sort_values(ascending=False)
        fig = go.Figure()
        if len(xa):
            fig.add_bar(x=xa.index, y=xa.values, marker_color=ORANGE, name="Alokasi (hari)")
            fig.add_trace(go.Scatter(x=list(xa.index), y=[cap[v] for v in xa.index], mode="markers", marker=dict(symbol="line-ew", size=22, line=dict(width=3, color=RED)), name="Kapasitas"))
        fig.update_layout(**PLOT, height=320, title="Alokasi hari percepatan per vendor (hasil greedy)", legend=dict(orientation="h", y=-0.2))
        fb.plotly_chart(fig, width="stretch")
        insight_box(I.narasi_frontier(jj, by, tipe_lbl, pctf) + [f"Alokasi terkonsentrasi pada {len(xa)} vendor; garis merah menandai kapasitas percepatan masing-masing ({profil_label()})."], "Membaca kurva manfaat dan alokasi")
        if ss.denda > 0:
            Uv = E.unif("Sobol (QMC)", 2 ** 15, NET.d, 78)
            x_best = {p.split(":")[0]: float(p.split(":")[1]) for p in best.alokasi.split(", ") if p}
            tard0 = E.evaluate_alloc(Uv, MODEL, NET, {}, "tard", target=ti)
            tard1 = E.evaluate_alloc(Uv, MODEL, NET, x_best, "tard", target=ti)
            st.info(f"Dengan denda {fmt(ss.denda, 1)} satuan/hari: penghematan denda diharapkan {fmt((tard0 - tard1) * ss.denda, 1)} satuan "
                    f"melawan biaya percepatan {fmt(best.biaya, 1)} satuan → bersih {fmt((tard0 - tard1) * ss.denda - best.biaya, 1)}. "
                    "Nilai denda saat ini DUMMY.")
        st.download_button("Unduh alokasi (CSV)", res.to_csv(index=False).encode(), "alokasi_percepatan.csv", "text/csv")
        st.caption(f"Waktu optimasi: {ss.opt_dt:.1f} detik. Greedy tidak dijamin optimal global.")


# ------------------------------------------------------------------ halaman 3
def page_metode():
    st.subheader("Perbandingan MC, LHS, dan Sobol (QMC)")
    st.markdown("Estimasi diulang dengan *seed* berbeda; semakin kecil sebaran estimasi, semakin stabil metodenya. Pengujian langsung memakai jadwal yang sedang aktif.")
    c = st.columns(4)
    R = c[0].slider("Ulangan (R)", 10, 100, 30, 10)
    ns = c[1].multiselect("N", [256, 1024, 4096], default=[256, 1024, 4096])
    ref_n = c[2].select_slider("N acuan (MC)", [2 ** 16, 2 ** 18], value=2 ** 16)
    run_b = c[3].button("Jalankan eksperimen", type="primary")
    key = (ss.ms.to_json(), R, tuple(ns), ref_n)
    if run_b and ns:
        t0 = time.perf_counter()
        with st.spinner("Menjalankan eksperimen..."):
            ss.stab = (key, *E.stability(MODEL, NET, tuple(ns), R, ref_n), time.perf_counter() - t0)
    if "stab" in ss:
        _, df, sd, ref, dt = ss.stab
        fig = go.Figure()
        cmap = {"Monte Carlo": GREY, "LHS": TEAL, "Sobol (QMC)": ORANGE}
        for m in E.METODE:
            d = df[df.metode == m]
            fig.add_trace(go.Box(x=d.N.astype(str), y=d.p_terlambat * 100, name=m, marker_color=cmap[m]))
        fig.add_hline(y=ref["ref_p"] * 100, line_dash="dash", line_color=NAVY, annotation_text="acuan MC besar")
        fig.update_layout(**PLOT, boxmode="group", height=380, xaxis_title="N", yaxis_title="Estimasi P(terlambat) (%)", legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig, width="stretch")
        insight_box(I.narasi_metode(sd), "Membaca hasil eksperimen")
        t = sd.copy()
        t["metode"] = pd.Categorical(t.metode, E.METODE, ordered=True)
        t = t.sort_values(["N", "metode"]).assign(metode=lambda d: d.metode.astype(str))
        t["N"] = t.N.map(lambda v: fmt(v, 0))
        t["sd_p"] = t.sd_p.map(lambda v: fmt(v * 100, 2) + " poin")
        t["sd_p90"] = t.sd_p90.map(lambda v: fmt(v, 1))
        t["penurunan_sd_vs_MC"] = t.penurunan_sd_vs_MC.map(lambda v: fmt(v, 0, True))
        st.dataframe(t.rename(columns={"sd_p": "SD P(terlambat)", "sd_p90": "SD P90 (hari)", "penurunan_sd_vs_MC": "Penurunan SD vs MC"}), hide_index=True, width="stretch")
        st.caption(f"Eksperimen selesai dalam {dt:.1f} detik.")
    st.divider()
    st.markdown("##### Hasil lengkap pada jadwal asumsi (dari laporan)")
    kv = read("11_konvergensi.csv")
    a, b = st.columns(2)
    for col, y, title in ((a, "rmse_p", "Konvergensi RMSE P(terlambat)"), (b, "rmse_p90", "Konvergensi RMSE P90 (hari)")):
        fig = go.Figure()
        for m in E.METODE:
            d = kv[kv.metode == m]
            fig.add_trace(go.Scatter(x=d.N, y=d[y], mode="lines+markers", name=m, line=dict(color={"Monte Carlo": GREY, "LHS": TEAL, "Sobol (QMC)": ORANGE}[m])))
        fig.update_xaxes(type="log", title="N"); fig.update_yaxes(type="log")
        fig.update_layout(**PLOT, height=330, title=title, legend=dict(orientation="h", y=-0.25))
        col.plotly_chart(fig, width="stretch")
    sl = read("11_kemiringan_konvergensi.csv")
    st.dataframe(sl.assign(**{c: sl[c].map(lambda v: fmt(v, 2)) for c in sl.columns if c != "metode"}), hide_index=True, width="stretch")
    slm = sl.set_index("metode")
    insight_box([f"Kemiringan garis log-log: Monte Carlo {fmt(slm.loc['Monte Carlo', 'kemiringan_p'], 2)}, LHS {fmt(slm.loc['LHS', 'kemiringan_p'], 2)}, Sobol {fmt(slm.loc['Sobol (QMC)', 'kemiringan_p'], 2)}. "
                 "Semakin negatif, semakin cepat galat mengecil saat N naik; Monte Carlo biasa secara teori sekitar −0,5.",
                 "Kemiringan diukur pada keluaran P(terlambat) yang berupa indikator 0/1, sehingga laju QMC tidak sebaik pada fungsi mulus; baca sebagai tendensi, bukan jaminan."], "Membaca laju konvergensi")
    ef = read("15_efisiensi_sampel.csv")
    st.markdown("**Efisiensi sampel: berapa sampel Monte Carlo yang setara?**")
    uk = st.radio("Ukuran", ["rmse_p", "rmse_p90"], horizontal=True, format_func=lambda s: "P(terlambat)" if s == "rmse_p" else "P90")
    e = ef[ef.ukuran == uk].copy()
    ts = e.assign(**{"N (metode)": e.N.map(lambda v: fmt(v, 0)), "RMSE": e.rmse.map(lambda v: fmt(v, 4)), "N MC setara": e.N_MC_setara.map(lambda v: fmt(v, 0)),
                     "Hemat": e.hemat.map(lambda v: fmt(v, 0, True)), "Ekstrapolasi": e.ekstrapolasi.map(lambda v: "ya" if v else "tidak")})[
        ["metode", "N (metode)", "RMSE", "N MC setara", "Hemat", "Ekstrapolasi"]]
    st.dataframe(ts, hide_index=True, width="stretch")
    r = e[(e.metode == "Sobol (QMC)") & (e.N == 1024)].iloc[0]
    insight_box([f"Pada N = 1.024, Sobol setara sekitar {fmt(r.N_MC_setara, 0)} sampel Monte Carlo (hemat {fmt(r.hemat, 0, True)})."
                 + (" Angka ini hasil ekstrapolasi garis Monte Carlo ke luar rentang N yang diuji, sehingga hanya perkiraan kasar." if r.ekstrapolasi else ""),
                 "Penghematan sampel berarti simulasi yang sama dapat dijalankan lebih cepat atau lebih sering untuk banyak skenario."], "Membaca efisiensi sampel")
    sk = read("14_kestabilan_keputusan.csv").groupby("metode").agg(irisan=("irisan_acuan", "mean"), sd_irisan=("irisan_acuan", "std"), p90_validasi=("nilai_validasi", "mean")).reset_index()
    st.markdown("**Kestabilan keputusan** (irisan alokasi N = 1.024 terhadap acuan; 1 = identik)")
    skf = sk.assign(**{c: sk[c].map(lambda v: fmt(v, 2 if c != "p90_validasi" else 1)) for c in sk.columns if c != "metode"})
    st.dataframe(skf, hide_index=True, width="stretch")
    mk = sk.set_index("metode")
    insight_box([f"Rata-rata irisan alokasi terhadap acuan: Monte Carlo {fmt(mk.loc['Monte Carlo', 'irisan'], 2)}, LHS {fmt(mk.loc['LHS', 'irisan'], 2)}, Sobol {fmt(mk.loc['Sobol (QMC)', 'irisan'], 2)}.",
                 "Irisan lebih tinggi berarti rekomendasi alokasi lebih konsisten ketika seed diganti; ini ukuran stabilitas keputusan, bukan ukuran kebenaran alokasi."], "Membaca kestabilan keputusan")


# ------------------------------------------------------------------ halaman 4
def page_sens():
    st.subheader("Sensitivitas global (indeks Sobol)")
    st.markdown("Indeks orde pertama (S1) menunjukkan porsi variansi yang dijelaskan satu vendor sendiri; total (ST) menyertakan interaksi. "
                "Jumlah S1 mendekati 1 berarti model hampir aditif — kondisi yang menguntungkan LHS dan QMC.")
    tgt_name = st.selectbox("Milestone", NET.names, index=len(NET.names) - 1, key="tgt4")
    ti = NET.names.index(tgt_name)
    lvl = st.select_slider("Ukuran sampel indeks (N)", [2 ** 10, 2 ** 11, 2 ** 12, 2 ** 13], value=2 ** 13)
    key = (ss.ms.to_json(), lvl, ti)
    if st.button("Hitung indeks", type="primary") or ss.get("sobol_key") == key:
        if ss.get("sobol_key") != key:
            t0 = time.perf_counter()
            ss.sobol_df, ss.sobol_key, ss.sobol_dt = E.sobol_indices(MODEL, NET, lvl, target=ti), key, time.perf_counter() - t0
        si = ss.sobol_df
        a, b = st.columns(2)
        for col, s1, st_, title in ((a, "S1_hari", "ST_hari", "Waktu selesai (hari)"), (b, "S1_terlambat", "ST_terlambat", "Status terlambat (0/1)")):
            d = si.sort_values(st_)
            fig = go.Figure()
            fig.add_bar(x=d[s1], y=d.vendor, orientation="h", name="S1", marker_color=NAVY)
            fig.add_bar(x=d[st_], y=d.vendor, orientation="h", name="ST", marker_color=ORANGE)
            fig.update_layout(**PLOT, barmode="group", height=420, title=title, legend=dict(orientation="h", y=-0.12))
            col.plotly_chart(fig, width="stretch")
            col.caption(f"Jumlah S1 = {fmt(d[s1].sum(), 3)}")
        top2 = si.sort_values("S1_hari", ascending=False).head(2)
        insight_box(I.narasi_sobol(si, tgt_name) + [f"{', '.join(top2.vendor)} bersama menjelaskan {fmt(top2.S1_hari.sum() * 100, 0)}% variansi waktu selesai {tgt_name} (dimensi efektif rendah)."],
                    "Membaca indeks Sobol")
        st.caption(f"Dihitung dalam {ss.sobol_dt:.1f} detik. Urutan vendor mencerminkan struktur jadwal yang aktif; hitung ulang bila jadwal divalidasi.")


# ------------------------------------------------------------------ halaman 5
def page_data():
    st.subheader("Kualitas data dan model lead time")
    pn = read("15_ringkasan_penanda.csv")
    tot = int(pn.jumlah_baris.sum())
    ev = read("03_evaluasi_model_uji_waktu.csv")
    r2 = float(ev[ev.model.str.startswith("GBM")].r2_log.iloc[0])
    c = st.columns(4)
    c[0].metric("Baris log pengadaan", fmt(tot, 0))
    c[1].metric("Dimodelkan", fmt(int(pn.iloc[-1].jumlah_baris), 0), fmt(pn.iloc[-1].jumlah_baris / tot, 1, True) + " dari seluruh baris", delta_color="off")
    c[2].metric("Vendor dalam model", fmt(len(MODEL.par), 0))
    c[3].metric("R² log model GBM", fmt(r2, 3), "daya prediksi lemah" if r2 < 0.2 else "daya prediksi sedang", delta_color="off")
    a, b = st.columns(2)
    d = pn.sort_values("jumlah_baris")
    fig = go.Figure(go.Bar(x=d.jumlah_baris, y=d.penanda, orientation="h", marker_color=[TEAL if "Dimodelkan" in p else GREY for p in d.penanda]))
    fig.update_layout(**PLOT, height=330, title="Penanda baris (KPI-4: setiap baris bertanda)")
    a.plotly_chart(fig, width="stretch")
    yr = read("02_pola_kosong_tahun_po.csv")
    yr.columns = ["tahun", "kosong", "terisi"]
    yr["persen_terisi"] = yr.terisi / (yr.terisi + yr.kosong) * 100
    fig = go.Figure(go.Bar(x=yr.tahun.astype(str), y=yr.persen_terisi, marker_color=NAVY))
    fig.update_layout(**PLOT, height=330, title="Kelengkapan lead time menurut tahun PO", yaxis_title="% baris terisi")
    b.plotly_chart(fig, width="stretch")
    insight_box([f"Hanya {fmt(pn.iloc[-1].jumlah_baris / tot, 1, True)} baris log yang dapat dimodelkan; sisanya dikeluarkan karena lead time kosong, nol, atau negatif (tiap baris diberi penanda).",
                 f"Kelengkapan lead time berkisar {fmt(yr.persen_terisi.min(), 0)}–{fmt(yr.persen_terisi.max(), 0)}% antartahun PO; bila pola kosong tidak acak, estimasi bisa bias (uji pola kosong ada di notebook)."], "Membaca kualitas data")
    st.markdown("**Kinerja model lead time pada uji waktu (563 PO terbaru)**")
    st.dataframe(ev.round(3), hide_index=True, width="stretch")
    insight_box([f"R² log model GBM hanya {fmt(r2, 3)}: fitur yang tersedia hampir tidak memprediksi lead time per PO.",
                 "Karena itu simulator memperlakukan lead time sebagai sebaran acak per vendor (rata-rata dan simpangan per vendor), bukan prediksi per PO. "
                 "Ini batasan yang jujur dan perlu disebut pada laporan."], "Membaca kinerja model")
    sens = read("10_sensitivitas_model.csv")
    st.markdown("**Ketahanan kesimpulan terhadap pilihan model**")
    fig = go.Figure(go.Bar(x=sens.skenario_model, y=sens.p_terlambat * 100, marker_color=[NAVY, TEAL, ORANGE, GREY][:len(sens)],
                           text=[fmt(v, 1) + "%" for v in sens.p_terlambat * 100], textposition="outside"))
    fig.update_layout(**PLOT, height=340, title="P(terlambat) milestone akhir menurut varian model (jadwal asumsi laporan)", yaxis_title="%", yaxis_range=[0, max(60, sens.p_terlambat.max() * 130)])
    st.plotly_chart(fig, width="stretch")
    insight_box([f"P(terlambat) berkisar {fmt(sens.p_terlambat.min() * 100, 1)}–{fmt(sens.p_terlambat.max() * 100, 1)}% (rentang {fmt((sens.p_terlambat.max() - sens.p_terlambat.min()) * 100, 1)} poin) "
                 f"dan P90 berkisar {fmt(sens.p90.min(), 0)}–{fmt(sens.p90.max(), 0)} hari pada {len(sens)} varian model.",
                 "Semakin kecil rentangnya, semakin kecil pengaruh pilihan model terhadap kesimpulan."], "Membaca ketahanan model")
    st.markdown("**Parameter vendor** (log-hari; μ dan σ per vendor, n_po = jumlah PO)")
    topn = st.slider("Tampilkan vendor dengan PO terbanyak", 5, len(MODEL.par), 15)
    pv = MODEL.par.sort_values("n_po", ascending=False).head(topn).reset_index().rename(columns={"index": "vendor"})
    pv["median_hari"] = np.exp(pv.mu).round(0)
    st.dataframe(pv, hide_index=True, width="stretch")
    st.caption("Vendor dengan PO sedikit memakai parameter yang ditarik ke rata-rata umum (shrinkage), sehingga kurang presisi.")
    st.markdown("**Hasil pengujian otomatis simulator**")
    tc = read("16_hasil_pengujian.csv")
    st.dataframe(tc[["kode", "kelompok", "skenario", "kriteria", "hasil", "keterangan"]], hide_index=True, width="stretch")


# ------------------------------------------------------------------ halaman 6
def page_input():
    st.subheader("Input instansi: jadwal, biaya percepatan, dan kapasitas vendor")
    st.markdown("Ketiganya belum tersedia dari instansi. Jadwal dan pemetaan adalah **asumsi kalibrasi**, sedangkan biaya, kapasitas, dan denda bawaan adalah **dummy**. "
                "Ganti dengan data yang divalidasi; seluruh halaman akan memakai nilai baru. Vendor harus memakai kode anonim yang ada pada model.")
    st.markdown("##### 1. Jadwal dan struktur milestone")
    up = st.file_uploader("Unggah jadwal (CSV: milestone, pendahulu, durasi, vendor, rencana_selesai)", type="csv", key="up_ms")
    if up is not None and ss.get("up_ms_name") != up.name:
        try:
            df = pd.read_csv(up)[MS_COLS]
            E.build_net(df, MODEL.par)
            ss.ms, ss.up_ms_name, ss.scen = df, up.name, None
            st.success("Jadwal dimuat.")
        except Exception as ex:
            st.error(f"Berkas ditolak: {ex}")
    ms_ed = st.data_editor(ss.ms, num_rows="dynamic", width="stretch", key="ms_editor", hide_index=True)
    if not ms_ed.equals(ss.ms):
        try:
            E.build_net(ms_ed, MODEL.par)
            ss.ms = ms_ed.copy(); ss.scen = None
            st.rerun()
        except Exception as ex:
            st.error(f"Perubahan belum diterapkan: {ex}")
    st.caption("Pendahulu dan vendor dipisah koma. Contoh vendor: V020,V009.")
    st.markdown("##### 2. Biaya percepatan, kapasitas vendor, dan denda")
    sel = st.radio("Profil biaya dan kapasitas", PROFIL, index=PROFIL.index(ss.profil), horizontal=True,
                   help="Dummy: nilai acak bervariasi (seed tetap) untuk demonstrasi. Seragam: 1 satuan/hari dan 30 hari untuk semua vendor (sama dengan laporan). "
                        "Data instansi: isi atau unggah sendiri.")
    if sel != ss.profil:
        ss.profil = sel
        ss.pop("opt_res", None)
        st.rerun()
    if NET is not None:
        cost, cap = vendor_cost_cap(NET)
        eff = pd.DataFrame({"vendor": NET.vendors, "biaya_per_hari": [cost[v] for v in NET.vendors], "kapasitas_hari": [cap[v] for v in NET.vendors]})
        if ss.profil == PROFIL[2]:
            up2 = st.file_uploader("Unggah biaya dan kapasitas (CSV: vendor, biaya_per_hari, kapasitas_hari)", type="csv", key="up_vc")
            if up2 is not None and ss.get("up_vc_name") != up2.name:
                try:
                    ss.vc = pd.read_csv(up2)[["vendor", "biaya_per_hari", "kapasitas_hari"]]
                    ss.up_vc_name = up2.name
                    st.rerun()
                except Exception as ex:
                    st.error(f"Berkas ditolak: {ex}")
            vc_ed = st.data_editor(eff, disabled=["vendor"], hide_index=True, width="stretch", key="vc_editor",
                                   column_config={"biaya_per_hari": st.column_config.NumberColumn("Biaya per hari percepatan (satuan)", min_value=0.0),
                                                  "kapasitas_hari": st.column_config.NumberColumn("Kapasitas percepatan maks. (hari)", min_value=0)})
            ss.vc = vc_ed
        else:
            st.dataframe(eff.assign(status="DUMMY" if ss.profil == PROFIL[0] else "asumsi seragam"), hide_index=True, width="stretch")
            st.caption("Tabel ini hanya tampilan. Pilih profil *Data instansi* untuk mengedit atau mengunggah.")
    ss.denda = st.number_input("Denda keterlambatan per hari (satuan yang sama dengan biaya; bawaan 2,0 = DUMMY; 0 = tidak dipakai)", 0.0, 1e6, float(ss.denda), 1.0)
    st.markdown("##### 3. Status validasi dengan instansi")
    c = st.columns(3)
    ss.valid["jadwal"] = c[0].checkbox("Jadwal milestone dan pemetaan vendor tervalidasi", ss.valid["jadwal"])
    ss.valid["biaya"] = c[1].checkbox("Biaya percepatan tervalidasi", ss.valid["biaya"])
    ss.valid["kapasitas"] = c[2].checkbox("Kapasitas vendor tervalidasi", ss.valid["kapasitas"])
    ss.valid_oleh = st.text_input("Divalidasi oleh (nama/unit) dan tanggal", ss.valid_oleh)
    st.markdown("##### Templat dan status komponen")
    t1, t2, t3 = st.columns(3)
    t1.download_button("Templat jadwal (CSV)", read("milestone_asumsi.csv")[MS_COLS].to_csv(index=False).encode(), "templat_jadwal.csv", "text/csv")
    t2.download_button("Templat biaya & kapasitas (CSV)", pd.DataFrame({"vendor": MODEL.par.sort_values("n_po", ascending=False).index[:10], "biaya_per_hari": 1.0, "kapasitas_hari": 30}).to_csv(index=False).encode(), "templat_biaya_kapasitas.csv", "text/csv")
    if t3.button("Kembalikan ke asumsi bawaan"):
        for k in ("ms", "vc", "denda", "valid", "valid_oleh", "scen", "up_ms_name", "up_vc_name", "opt_res", "profil"):
            ss.pop(k, None)
        st.rerun()
    st.dataframe(pd.DataFrame([
        ["Jadwal rencana milestone M1–M5", "Dikalibrasi dari simulasi dasar (kuantil 60%)", "Asumsi kalibrasi", "Jadwal perakitan resmi", "Perencana produksi / mentor"],
        ["Pemetaan material kritis ke milestone", "Dua vendor PO terbanyak per milestone", "Asumsi", "Daftar material kritis per milestone", "SCM / perencana produksi"],
        ["Biaya percepatan per vendor", profil_label(), "DUMMY" if ss.profil == PROFIL[0] else "Asumsi", "Kontrak, premi ekspedisi, biaya lembur", "SCM / keuangan"],
        ["Kapasitas percepatan vendor", profil_label(), "DUMMY" if ss.profil == PROFIL[0] else "Asumsi", "Kapasitas dan komitmen vendor", "SCM / vendor"],
        ["Denda keterlambatan per hari", f"{fmt(ss.denda, 1)} satuan/hari", "DUMMY", "Klausul kontrak", "Keuangan / kontrak"],
        ["Kesetaraan lead time PO done dan purchase", "Diasumsikan sama (tidak teruji)", "Asumsi", "Tanggal konfirmasi PO pada PO done", "Tim PMT Manajemen Data"],
    ], columns=["Komponen", "Nilai saat ini", "Status", "Data yang dibutuhkan", "Penanggung jawab validasi"]), hide_index=True, width="stretch")


# ------------------------------------------------------------------ halaman 7
def page_panduan():
    st.subheader("Panduan membaca dashboard dan batasan hasil")
    insight_box(["Seluruh angka adalah **perbandingan antarskenario**, bukan prediksi mutlak, karena jadwal, pemetaan vendor, biaya, kapasitas, dan denda belum divalidasi instansi.",
                 "Lead time vendor bersumber dari log PO aktual (anonim). Biaya, kapasitas, dan denda bawaan adalah **dummy** untuk demonstrasi.",
                 "Rekomendasi (siapa yang dipercepat, berapa hari) bersifat kandidat untuk didiskusikan dengan perencana produksi, bukan keputusan."], "Pesan utama")
    st.markdown("##### Alur membaca yang disarankan")
    st.markdown("1. **Ringkasan**: lihat tingkat risiko milestone akhir dan vendor penentu.  \n"
                "2. **Simulator What-If**: uji skenario sendiri (vendor tertunda atau dipercepat) dan baca interpretasinya.  \n"
                "3. **Rekomendasi & Alokasi**: lihat vendor yang paling efektif dan paling efisien biaya, lalu alokasi anggaran percepatan.  \n"
                "4. **Perbandingan Metode** dan **Sensitivitas**: bukti bahwa LHS dan QMC lebih stabil dan bahwa model hampir aditif.  \n"
                "5. **Kualitas Data & Model** dan **Input Instansi**: batasan data dan cara mengganti asumsi dengan data tervalidasi.")
    st.markdown("##### Istilah")
    st.dataframe(pd.DataFrame([
        ["P(terlambat)", "Proporsi simulasi saat milestone selesai setelah rencana.", "Makin tinggi makin berisiko."],
        ["P50 / P90", "Hari penyelesaian pada persentil ke-50 / ke-90 simulasi.", "P90 = 9 dari 10 simulasi selesai paling lambat pada hari itu."],
        ["Rata-rata terlambat", "Rata-rata hari keterlambatan, dengan nol bila tepat waktu.", "Mengukur besarnya keterlambatan, bukan hanya peluangnya."],
        ["Indeks kekritisan", "Proporsi simulasi saat vendor menentukan jalur kritis.", "Prioritas pemantauan."],
        ["Tornado", "Dampak menunda satu vendor dibanding kondisi dasar.", "Mencari vendor yang paling berbahaya."],
        ["LHS", "Latin Hypercube Sampling: satu titik pada tiap strata tiap dimensi.", "Sebaran estimasi lebih kecil dari Monte Carlo biasa."],
        ["Sobol (QMC)", "Deret quasi-acak berdiskrepansi rendah, diacak (scrambled).", "Menuntut N pangkat dua."],
        ["Indeks Sobol S1 / ST", "Porsi variansi hasil yang dijelaskan satu vendor / termasuk interaksi.", "Jumlah S1 mendekati 1 berarti model hampir aditif."],
        ["Bilangan acak bersama", "Skenario berbeda memakai titik acak yang sama.", "Selisih antarskenario tidak tercampur kebisingan."],
        ["Ambang risiko", "Batas Rendah/Sedang/Tinggi pada P(terlambat), dapat diubah di sidebar.", "Ambang internal proyek, bukan standar baku."],
    ], columns=["Istilah", "Arti", "Cara memakai"]), hide_index=True, width="stretch")
    st.markdown("##### Status data dan asumsi")
    st.dataframe(pd.DataFrame([
        ["Log pengadaan PO", "Data aktual PT PAL (vendor dan kategori dianonimkan)", "Aktual"],
        ["Parameter lead time per vendor", "Diestimasi dari log PO", "Turunan data aktual"],
        ["Jadwal milestone M1–M5", "Dikalibrasi dari simulasi dasar (kuantil 60%)", "Asumsi, belum divalidasi"],
        ["Pemetaan vendor ke milestone", "Dua vendor PO terbanyak per milestone", "Asumsi, belum divalidasi"],
        ["Biaya percepatan dan kapasitas vendor", profil_label(), "DUMMY" if ss.profil == PROFIL[0] else "Asumsi, belum divalidasi"],
        ["Denda keterlambatan", "2,0 satuan/hari", "DUMMY"],
    ], columns=["Komponen", "Sumber", "Status"]), hide_index=True, width="stretch")
    st.markdown("##### Batasan yang perlu dinyatakan pada laporan")
    st.markdown("- Peluang terlambat dasar sekitar 40% pada semua milestone adalah **artefak kalibrasi** (rencana = kuantil 60% simulasi dasar), bukan temuan; yang bermakna adalah perubahan antarskenario.  \n"
                "- Daya prediksi model lead time lemah; lead time diperlakukan sebagai sebaran acak per vendor.  \n"
                "- Hanya PO berstatus *purchase* yang memiliki lead time; kesetaraan dengan PO *done* belum teruji.  \n"
                "- Jaringan milestone hanya lima milestone dan sepuluh vendor teratas; vendor lain tidak masuk simulasi.  \n"
                "- Optimasi greedy tidak dijamin optimal global dan hasilnya bergantung pada biaya serta kapasitas (kini dummy).  \n"
                "- Validasi dengan instansi belum dilakukan; status ini tertera pada halaman Input Instansi.")


{"Ringkasan": page_ringkasan, "Simulator What-If": page_sim, "Rekomendasi & Alokasi": page_rek, "Perbandingan Metode": page_metode,
 "Sensitivitas": page_sens, "Kualitas Data & Model": page_data, "Input Instansi": page_input, "Panduan & Interpretasi": page_panduan}[page]()