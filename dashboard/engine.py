"""engine.py - mesin simulasi what-if keterlambatan vendor terhadap milestone perakitan kapal.

Tidak bergantung pada Streamlit sehingga dapat diuji sendiri (lihat tests/test_engine.py).
Seluruh vendor memakai kode anonim (V###). Jadwal milestone, biaya percepatan, dan kapasitas
vendor yang dipakai secara bawaan adalah ASUMSI yang belum divalidasi instansi.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import qmc

METODE = ["Monte Carlo", "LHS", "Sobol (QMC)"]
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


# --------------------------------------------------------------------------- model
@dataclass
class Model:
    """Parameter lead time per vendor (log-skala) dan fungsi kuantil sisa galat terstandar."""
    par: pd.DataFrame          # index = vendor; kolom mu, sigma, n_po
    pg: np.ndarray             # grid peluang
    qg: np.ndarray             # kuantil sisa galat terstandar pada grid

    def zq(self, U: np.ndarray) -> np.ndarray:
        return np.interp(U, self.pg, self.qg)


def load_model(data_dir: str = DATA_DIR) -> Model:
    par = pd.read_csv(os.path.join(data_dir, "parameter_vendor.csv"), index_col=0)
    kq = pd.read_csv(os.path.join(data_dir, "kuantil_residual.csv"))
    return Model(par, kq["p"].to_numpy(), kq["z"].to_numpy())


# --------------------------------------------------------------------------- sampler
def unif(metode: str, n: int, dim: int, seed: int) -> np.ndarray:
    """Titik pada kubus satuan: Monte Carlo, Latin Hypercube, atau Sobol terandomisasi."""
    if metode == "Monte Carlo":
        return np.random.default_rng(seed).random((n, dim))
    if metode == "LHS":
        return qmc.LatinHypercube(d=dim, seed=seed).random(n)
    if metode == "Sobol (QMC)":
        if n & (n - 1):
            raise ValueError("Sobol menuntut N berupa pangkat dua (256, 1024, 4096, ...).")
        return qmc.Sobol(d=dim, scramble=True, seed=seed).random(n)
    raise ValueError(f"Metode tidak dikenal: {metode}")


# --------------------------------------------------------------------------- jaringan milestone
@dataclass
class Net:
    names: list
    preds: list            # indeks pendahulu per milestone
    dur: np.ndarray
    plan: np.ndarray       # rencana selesai (hari)
    vendors: list          # vendor unik, urutan kemunculan
    mvend: list            # indeks vendor per milestone
    order: list            # urutan topologis

    @property
    def d(self) -> int:
        return len(self.vendors)

    @property
    def start_min(self) -> np.ndarray:
        return self.plan - self.dur


def build_net(ms: pd.DataFrame, par: pd.DataFrame | None = None) -> Net:
    """Validasi tabel milestone lalu ubah menjadi jaringan numerik.

    Kolom: milestone, pendahulu (dipisah koma, boleh kosong), durasi, vendor (dipisah koma),
    rencana_selesai. Menolak nama ganda, pendahulu tak dikenal, siklus, dan vendor tak dikenal.
    """
    ms = ms.copy()
    for c in ("milestone", "pendahulu", "vendor"):
        ms[c] = ms[c].fillna("").astype(str).str.strip()
    names = list(ms["milestone"])
    if not names or any(n == "" for n in names):
        raise ValueError("Nama milestone tidak boleh kosong.")
    if len(set(names)) != len(names):
        raise ValueError("Nama milestone harus unik.")
    idx = {n: i for i, n in enumerate(names)}
    splt = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    preds = []
    for i, s in enumerate(ms["pendahulu"]):
        p = splt(s)
        bad = [x for x in p if x not in idx]
        if bad:
            raise ValueError(f"Pendahulu tidak dikenal pada {names[i]}: {', '.join(bad)}")
        preds.append([idx[x] for x in p])
    dur = pd.to_numeric(ms["durasi"], errors="coerce").to_numpy(float)
    plan = pd.to_numeric(ms["rencana_selesai"], errors="coerce").to_numpy(float)
    if np.isnan(dur).any() or np.isnan(plan).any() or (dur <= 0).any():
        raise ValueError("Durasi harus positif dan rencana selesai harus berupa angka.")
    vl, mv = [], []
    for s in ms["vendor"]:
        row = []
        for v in splt(s):
            if par is not None and v not in par.index:
                raise ValueError(f"Vendor tidak dikenal: {v}")
            if v not in vl:
                vl.append(v)
            row.append(vl.index(v))
        mv.append(row)
    if not vl:
        raise ValueError("Minimal satu vendor harus dipetakan ke milestone.")
    order, seen = [], set()
    def visit(i, stack=()):
        if i in stack:
            raise ValueError("Pendahulu membentuk siklus.")
        if i in seen:
            return
        for p in preds[i]:
            visit(p, stack + (i,))
        seen.add(i); order.append(i)
    for i in range(len(names)):
        visit(i)
    return Net(names, preds, dur, plan, vl, mv, order)


# --------------------------------------------------------------------------- simulasi
def lead_times(U: np.ndarray, model: Model, net: Net) -> np.ndarray:
    p = model.par.loc[net.vendors]
    return np.exp(p["mu"].to_numpy() + p["sigma"].to_numpy() * model.zq(U))


def adjust(T: np.ndarray, net: Net, delay=None, speedup=None) -> np.ndarray:
    T = T.copy()
    for v, x in (delay or {}).items():
        if x and v in net.vendors:
            T[:, net.vendors.index(v)] += x
    for v, x in (speedup or {}).items():
        if x and v in net.vendors:
            j = net.vendors.index(v)
            T[:, j] = np.maximum(T[:, j] - x, 1.0)
    return T


def propagate(T: np.ndarray, net: Net) -> np.ndarray:
    """Penelusuran maju: selesai = max(mulai paling cepat, selesai pendahulu, tiba material) + durasi."""
    n = T.shape[0]
    fin = np.zeros((n, len(net.names)))
    for i in net.order:
        cand = [np.full(n, net.start_min[i])] + [fin[:, p] for p in net.preds[i]] + [T[:, j] for j in net.mvend[i]]
        fin[:, i] = np.maximum.reduce(cand) + net.dur[i]
    return fin


def simulate(U, model: Model, net: Net, delay=None, speedup=None):
    T = adjust(lead_times(U, model, net), net, delay, speedup)
    return T, propagate(T, net)


def summarize(F: np.ndarray, net: Net) -> pd.DataFrame:
    return pd.DataFrame({
        "milestone": net.names,
        "rencana_selesai": net.plan,
        "p_terlambat": (F > net.plan).mean(0),
        "p50": np.quantile(F, .5, axis=0),
        "p90": np.quantile(F, .9, axis=0),
        "rata_keterlambatan_hari": np.maximum(F - net.plan, 0).mean(0),
    })


def histogram(F_last: np.ndarray, lo: float, hi: float, bins: int = 46):
    edges = np.linspace(lo, hi, bins)
    h = np.histogram(np.clip(F_last, edges[0], edges[-1] - 1e-6), bins=edges)[0] / len(F_last)
    return edges, h


def critical_index(U, model: Model, net: Net, delay=None, speedup=None, target: int | None = None) -> pd.Series:
    """Peluang tiap vendor berada pada jalur kritis menuju milestone target.

    Pada tiap simulasi, jalur ditelusuri mundur dari target: pada setiap milestone dipilih
    penentu terbesar (rencana, pendahulu, atau vendor). Mengembalikan proporsi simulasi.
    """
    T, _ = simulate(U, model, net, delay, speedup)
    n = T.shape[0]
    target = len(net.names) - 1 if target is None else target
    fin = propagate(T, net)
    active = np.zeros((n, len(net.names)), bool)
    active[:, target] = True
    crit = np.zeros((n, net.d), bool)
    for i in reversed(net.order):
        a = active[:, i]
        if not a.any():
            continue
        cols = [np.full(n, net.start_min[i])] + [fin[:, p] for p in net.preds[i]] + [T[:, j] for j in net.mvend[i]]
        k = np.argmax(np.vstack(cols), axis=0)
        npd = len(net.preds[i])
        for c in range(len(cols)):
            hit = a & (k == c)
            if 1 <= c <= npd:
                active[:, net.preds[i][c - 1]] |= hit
            elif c > npd:
                crit[:, net.mvend[i][c - 1 - npd]] |= hit
    return pd.Series(crit.mean(0), index=net.vendors, name="indeks_kekritisan")


# --------------------------------------------------------------------------- tujuan dan optimasi
def objective(F_last: np.ndarray, plan_last: float, tipe: str) -> float:
    if tipe == "p":
        return float((F_last > plan_last).mean())
    if tipe == "p90":
        return float(np.quantile(F_last, .9))
    if tipe == "tard":
        return float(np.maximum(F_last - plan_last, 0).mean())
    raise ValueError(tipe)


def greedy_alloc(U, model: Model, net: Net, budget: float, tipe: str, cost: dict, cap: dict,
                 step: int = 10, by: str = "hari", delay=None, target: int | None = None):
    """Alokasi percepatan secara greedy dengan bilangan acak bersama.

    budget: dalam hari percepatan (by='hari') atau satuan biaya (by='biaya').
    cost: biaya per hari per vendor; cap: batas percepatan (hari) per vendor.
    Pada tiap langkah dipilih vendor dengan perbaikan tujuan per satuan biaya terbesar.
    """
    target = len(net.names) - 1 if target is None else target
    plan = net.plan[target]
    T0 = adjust(lead_times(U, model, net), net, delay)
    ev = lambda x: objective(propagate(adjust(T0, net, None, x), net)[:, target], plan, tipe)
    x = {v: 0 for v in net.vendors}
    spent_days, spent_cost = 0.0, 0.0
    cur = ev(x)
    jejak = [(0.0, 0.0, cur)]            # (hari terpakai, biaya terpakai, nilai tujuan) setelah tiap langkah
    while True:
        best, bv = None, None
        for v in net.vendors:
            c = cost.get(v, 1.0) * step
            if x[v] + step > cap.get(v, step * 3):
                continue
            if by == "hari" and spent_days + step > budget + 1e-9:
                continue
            if by == "biaya" and spent_cost + c > budget + 1e-9:
                continue
            val = ev({**x, v: x[v] + step})
            gain = (cur - val) / max(c, 1e-9)
            if best is None or gain > best:
                best, bv = gain, v
        if bv is None or best is None or best <= 0:
            break
        x[bv] += step
        spent_days += step
        spent_cost += cost.get(bv, 1.0) * step
        cur = ev(x)
        jejak.append((spent_days, spent_cost, cur))
    return x, dict(hari=spent_days, biaya=spent_cost, nilai=cur, jejak=jejak)


def evaluate_alloc(U, model: Model, net: Net, x: dict, tipe: str, delay=None, target: int | None = None) -> float:
    target = len(net.names) - 1 if target is None else target
    _, F = simulate(U, model, net, delay, {k: v for k, v in x.items() if v})
    return objective(F[:, target], net.plan[target], tipe)


def single_ranking(U, model: Model, net: Net, pc: int, delay=None, target: int | None = None) -> pd.DataFrame:
    """Dampak mempercepat tiap vendor sebesar pc hari (bilangan acak bersama)."""
    target = len(net.names) - 1 if target is None else target
    T0, F0 = simulate(U, model, net, delay)
    base_p90 = np.quantile(F0[:, target], .9)
    base_p = (F0[:, target] > net.plan[target]).mean()
    rows = []
    for v in net.vendors:
        _, F = simulate(U, model, net, delay, {v: pc})
        rows.append(dict(vendor=v, turun_p90_hari=base_p90 - np.quantile(F[:, target], .9),
                         turun_p_terlambat_poin=(base_p - (F[:, target] > net.plan[target]).mean()) * 100))
    return pd.DataFrame(rows).sort_values("turun_p90_hari", ascending=False).reset_index(drop=True)


# --------------------------------------------------------------------------- kestabilan dan sensitivitas
def stability(model: Model, net: Net, ns=(256, 1024, 4096), R: int = 50, ref_n: int = 2 ** 18,
              delay=None, target: int | None = None):
    """Ulangi estimasi R kali untuk tiap metode dan N; bandingkan dengan acuan MC besar."""
    target = len(net.names) - 1 if target is None else target
    plan = net.plan[target]
    ref_F = simulate(np.random.default_rng(999).random((ref_n, net.d)), model, net, delay)[1][:, target]
    ref_p, ref_90 = (ref_F > plan).mean(), np.quantile(ref_F, .9)
    rows = []
    for m in METODE:
        for n in ns:
            for s in range(R):
                F = simulate(unif(m, n, net.d, s), model, net, delay)[1][:, target]
                rows.append(dict(metode=m, N=n, ulangan=s, p_terlambat=(F > plan).mean(), p90=np.quantile(F, .9)))
    df = pd.DataFrame(rows)
    sd = df.groupby(["metode", "N"]).agg(sd_p=("p_terlambat", "std"), sd_p90=("p90", "std")).reset_index()
    mc = sd[sd.metode == "Monte Carlo"].set_index("N").sd_p
    sd["penurunan_sd_vs_MC"] = 1 - sd.sd_p / sd.N.map(mc)
    return df, sd, dict(ref_p=float(ref_p), ref_p90=float(ref_90))


def sobol_indices(model: Model, net: Net, n: int = 2 ** 12, seed: int = 11, delay=None, target: int | None = None):
    """Indeks sensitivitas global Sobol (S1: Saltelli 2010; ST: Jansen) untuk waktu selesai dan status terlambat."""
    target = len(net.names) - 1 if target is None else target
    d = net.d
    AB = qmc.Sobol(d=2 * d, scramble=True, seed=seed).random(n)
    A, B = AB[:, :d], AB[:, d:]
    f_t = lambda U: simulate(U, model, net, delay)[1][:, target]
    f_l = lambda U: (f_t(U) > net.plan[target]).astype(float)
    out = {}
    for nama, g in (("hari", f_t), ("terlambat", f_l)):
        yA, yB = g(A), g(B)
        var = np.concatenate([yA, yB]).var()
        s1, st = [], []
        for i in range(d):
            C = A.copy(); C[:, i] = B[:, i]
            yC = g(C)
            s1.append(np.mean(yB * (yC - yA)) / var if var > 0 else 0.0)
            st.append(0.5 * np.mean((yA - yC) ** 2) / var if var > 0 else 0.0)
        out[f"S1_{nama}"], out[f"ST_{nama}"] = s1, st
    return pd.DataFrame(out, index=net.vendors).rename_axis("vendor").reset_index()