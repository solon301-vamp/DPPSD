"""Uji modul narasi dan data dummy (pytest -q tests/test_insight.py)."""
import numpy as np, pandas as pd
import insight as I
import engine as e

def test_level_ambang():
    assert I.level(0.10) == "Rendah" and I.level(0.30) == "Sedang" and I.level(0.55) == "Tinggi"
    assert I.level(0.30, (0.4, 0.6)) == "Rendah"

def test_format_indonesia():
    assert I.fmt(1234.5, 1) == "1.234,5" and I.fmt(0.396, 1, True) == "39,6%"

def test_narasi_skenario_tanpa_dan_dengan_skenario():
    s0 = pd.Series(dict(p_terlambat=0.30, p90=250.0)); s1 = pd.Series(dict(p_terlambat=0.45, p90=270.0))
    assert "Belum ada skenario" in I.narasi_skenario("M5", s0, s1, False)[0]
    t = " ".join(I.narasi_skenario("M5", s0, s1, True))
    assert "menaikkan" in t and "20" in t and "Sedang" in t and "Tinggi" in t
    assert "tidak mengubah" in I.narasi_skenario("M5", s0, s0, True)[0]

def test_narasi_frontier_melandai():
    jj = [(0, 0, 270.0), (10, 10, 255.0), (20, 20, 247.0), (30, 30, 245.0), (40, 40, 244.5)]
    t = " ".join(I.narasi_frontier(jj, "hari", "P90", False))
    assert "melandai" in t
    assert "terlalu kecil" in I.narasi_frontier(jj[:2], "hari", "P90", False)[0]

def test_greedy_menyimpan_jejak():
    M = e.load_model(); NET = e.build_net(pd.read_csv(e.DATA_DIR + "/milestone_asumsi.csv"), M.par)
    U = e.unif("Sobol (QMC)", 1024, NET.d, 1)
    x, info = e.greedy_alloc(U, M, NET, 30, "p90", {v: 1.0 for v in NET.vendors}, {v: 30 for v in NET.vendors})
    jj = info["jejak"]
    assert jj[0][0] == 0 and jj[-1][0] == info["hari"] and all(jj[i][2] >= jj[i + 1][2] - 1e-9 for i in range(len(jj) - 1))

def test_data_dummy_konsisten():
    d = pd.read_csv(e.DATA_DIR + "/dummy_biaya_kapasitas.csv"); par = pd.read_csv(e.DATA_DIR + "/parameter_vendor.csv", index_col=0)
    assert set(d.vendor) == set(par.index) and (d.status == "DUMMY").all()
    assert (d.biaya_per_hari > 0).all() and (d.kapasitas_hari >= 10).all()
    assert pd.read_csv(e.DATA_DIR + "/dummy_parameter.csv").status.iloc[0] == "DUMMY"