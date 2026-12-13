import io
a = io.open("app.py", encoding="utf-8").read()
old = '''    st.dataframe(ev.round(3), hide_index=True, width="stretch")
    insight_box([f"R² log model GBM hanya {fmt(r2, 3)}: fitur yang tersedia hampir tidak memprediksi lead time per PO.",'''
new = '''    g = ev[ev.model.str.startswith("GBM")].iloc[0]
    kk = st.columns(3)
    kk[0].metric("RMSE log (GBM)", fmt(g.rmse_log, 3), f"global {fmt(ev.iloc[0].rmse_log, 3)}", delta_color="off", help="Galat kuadrat rata-rata pada skala log hari; makin kecil makin baik.")
    kk[1].metric("MAE (hari)", fmt(g.mae_hari, 1), f"global {fmt(ev.iloc[0].mae_hari, 1)}", delta_color="off", help="Rata-rata selisih mutlak prediksi dan lead time sebenarnya, dalam hari.")
    kk[2].metric("Cakupan interval 80%", fmt(g.cakupan_interval80, 1, True), "target 80%", delta_color="off", help="Proporsi PO uji yang jatuh dalam interval prediksi 80%.")
    tb = ev.rename(columns={"model": "Model", "mae_hari": "MAE (hari)", "rmse_log": "RMSE log", "r2_log": "R² log",
                            "cakupan_interval80": "Cakupan interval 80%", "lebar_interval_log": "Lebar interval (log)"}).round(3)
    st.dataframe(tb, hide_index=True, width="stretch")
    fig = go.Figure(go.Bar(x=ev.model, y=ev.rmse_log, marker_color=[GREY, TEAL, ORANGE][:len(ev)], text=[fmt(v, 3) for v in ev.rmse_log], textposition="outside"))
    fig.update_layout(**PLOT, height=300, title="RMSE log pada data uji menurut model (makin kecil makin baik)", yaxis_title="RMSE log", yaxis_range=[0, ev.rmse_log.max() * 1.25])
    st.plotly_chart(fig, width="stretch")
    turun = (1 - g.rmse_log / ev.iloc[0].rmse_log) * 100
    insight_box([f"GBM menurunkan RMSE log {fmt(turun, 1)}% dibanding model global (dari {fmt(ev.iloc[0].rmse_log, 3)} menjadi {fmt(g.rmse_log, 3)}) dan MAE menjadi {fmt(g.mae_hari, 1)} hari; perbaikannya ada tetapi kecil.",
                 f"Cakupan interval 80% sebesar {fmt(g.cakupan_interval80, 1, True)} mendekati targetnya, sehingga lebar ketidakpastian yang dipakai simulator cukup terkalibrasi.",
                 "RMSE dihitung pada skala log, jadi 0,78 berarti galat prediksi sekitar faktor e^0,78 ≈ 2,2 kali lipat dari lead time sebenarnya (satu simpangan baku)."], "Membaca galat model")
    insight_box([f"R² log model GBM hanya {fmt(r2, 3)}: fitur yang tersedia hampir tidak memprediksi lead time per PO.",'''
if new not in a:
    assert old in a, "bagian lama tidak ditemukan (app.py berbeda)"
    a = a.replace(old, new)
io.open("app.py", "w", encoding="utf-8").write(a)
print("Selesai")