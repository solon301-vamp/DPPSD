"""Pengujian mesin simulasi (jalankan: pytest -q)."""
import numpy as np, pandas as pd, pytest
from scipy.stats import norm
import engine as e

M = e.load_model()
MS = pd.read_csv(e.DATA_DIR + "/milestone_asumsi.csv")
NET = e.build_net(MS, M.par)

def test_baseline_cocok_laporan():
    U = e.unif("Sobol (QMC)", 4096, NET.d, 123)
    F = e.simulate(U, M, NET)[1]
    s = e.summarize(F, NET).iloc[-1]
    assert abs(s.p_terlambat - 0.396) < 0.002 and abs(s.p90 - 263) < 1.5

def test_reproduksibilitas():
    a = e.simulate(e.unif("LHS", 1024, NET.d, 5), M, NET)[1]
    b = e.simulate(e.unif("LHS", 1024, NET.d, 5), M, NET)[1]
    assert np.array_equal(a, b)

def test_kasus_analitik():
    v = NET.vendors[:2]
    net = e.build_net(pd.DataFrame(dict(milestone=["A"], pendahulu=[""], durasi=[1], vendor=[",".join(v)], rencana_selesai=[1])), M.par)
    p = M.par.loc[v]; t0 = float(np.exp(p.mu).max())
    an = np.prod(norm.cdf((np.log(t0) - p.mu) / p.sigma))
    T = e.adjust(e.lead_times(e.unif("Sobol (QMC)", 2 ** 14, 2, 5), M, net), net)
    # residual empiris != normal, jadi uji memakai fungsi kuantil normal
    Mn = e.Model(M.par, M.pg, norm.ppf(np.clip(M.pg, 1e-9, 1 - 1e-9)))
    T = e.lead_times(e.unif("Sobol (QMC)", 2 ** 14, 2, 5), Mn, net)
    assert abs((T.max(1) <= t0).mean() - an) < 1e-3

def test_lhs_satu_titik_per_strata():
    U = e.unif("LHS", 512, 6, 1)
    for j in range(6):
        assert sorted((U[:, j] * 512).astype(int)) == list(range(512))

def test_sobol_butuh_pangkat_dua():
    with pytest.raises(ValueError):
        e.unif("Sobol (QMC)", 1000, 3, 0)

def test_urutan_milestone():
    F = e.simulate(e.unif("Sobol (QMC)", 2048, NET.d, 3), M, NET)[1]
    for i, p in enumerate(NET.preds):
        for q in p:
            assert (F[:, i] >= F[:, q] + NET.dur[i] - 1e-9).all()

def test_penundaan_monoton():
    U = e.unif("Sobol (QMC)", 2048, NET.d, 3)
    a = e.summarize(e.simulate(U, M, NET)[1], NET).iloc[-1]
    b = e.summarize(e.simulate(U, M, NET, delay={NET.vendors[-1]: 30})[1], NET).iloc[-1]
    assert b.p90 >= a.p90 and b.p_terlambat >= a.p_terlambat

def test_percepatan_tidak_menaikkan_p90():
    U = e.unif("Sobol (QMC)", 2048, NET.d, 3)
    r = e.single_ranking(U, M, NET, 20)
    assert (r.turun_p90_hari >= -1e-9).all()

def test_alokasi_dalam_anggaran_dan_kapasitas():
    U = e.unif("Sobol (QMC)", 2048, NET.d, 77)
    cap = {v: 20 for v in NET.vendors}; cost = {v: 1.0 for v in NET.vendors}
    x, info = e.greedy_alloc(U, M, NET, 60, "p90", cost, cap)
    assert sum(x.values()) <= 60 and max(x.values()) <= 20

def test_alokasi_batas_biaya():
    U = e.unif("Sobol (QMC)", 2048, NET.d, 77)
    cost = {v: (3.0 if i % 2 else 1.0) for i, v in enumerate(NET.vendors)}
    x, info = e.greedy_alloc(U, M, NET, 90, "p90", cost, {v: 30 for v in NET.vendors}, by="biaya")
    assert info["biaya"] <= 90 + 1e-9

def test_kekritisan_dalam_rentang():
    c = e.critical_index(e.unif("Sobol (QMC)", 2048, NET.d, 3), M, NET)
    assert ((c >= 0) & (c <= 1)).all() and c.max() > 0.1 and c.sum() <= 1.0

def test_validasi_input():
    bad = MS.copy(); bad.loc[0, "pendahulu"] = "M9"
    with pytest.raises(ValueError):
        e.build_net(bad, M.par)
    cyc = MS.copy(); cyc.loc[0, "pendahulu"] = cyc.loc[4, "milestone"]
    with pytest.raises(ValueError):
        e.build_net(cyc, M.par)
    unk = MS.copy(); unk.loc[0, "vendor"] = "V999"
    with pytest.raises(ValueError):
        e.build_net(unk, M.par)

def test_stabilitas_lhs_sobol_lebih_baik():
    _, sd, _ = e.stability(M, NET, ns=(1024,), R=30, ref_n=2 ** 16)
    s = sd.set_index("metode").sd_p
    assert s["LHS"] < s["Monte Carlo"] and s["Sobol (QMC)"] < s["Monte Carlo"]