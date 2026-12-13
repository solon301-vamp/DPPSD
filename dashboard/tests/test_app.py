"""Uji antarmuka dengan Streamlit AppTest (pytest -q tests/test_app.py)."""
import os
from streamlit.testing.v1 import AppTest

def _at():
    at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=120); at.run(); return at

def test_halaman_awal_tanpa_error():
    at = _at()
    assert not at.exception, at.exception
    assert not at.exception
    at.sidebar.radio[0].set_value("Simulator What-If").run()
    assert len(at.metric) == 6
    assert any("asumsi" in w.value for w in at.warning)

def test_setiap_halaman_terbuka():
    at = _at()
    for p in ["Ringkasan", "Rekomendasi & Alokasi", "Perbandingan Metode", "Sensitivitas", "Kualitas Data & Model", "Input Instansi", "Panduan & Interpretasi"]:
        at.sidebar.radio[0].set_value(p).run()
        assert not at.exception, (p, at.exception)

def test_ubah_metode_dan_n():
    at = _at()
    at.sidebar.selectbox[0].set_value("LHS").run()
    assert not at.exception
    at.sidebar.select_slider[0].set_value(1024).run()
    assert not at.exception

def test_ganti_profil_tidak_error():
    at = _at()
    at.sidebar.radio[0].set_value("Input Instansi").run()
    for pr in ["Seragam (sesuai laporan)", "Data instansi (isi sendiri)", "Dummy bervariasi"]:
        r = [x for x in at.radio if x.options and "Dummy bervariasi" in list(x.options)][0]
        r.set_value(pr).run()
        assert not at.exception, (pr, at.exception)