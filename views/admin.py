"""Halaman admin. Setiap halaman memeriksa peran lewat service (bukan hanya menyembunyikan menu)."""
import pandas as pd
import plotly.express as px
import streamlit as st

from core import analytics as A, seed, service as S
from ui import nav, theme
from ui.theme import rp

ID_DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

def _head(key, subtitle):
    theme.page_header(key, subtitle, key, nav.ALL_PAGES[key].lucide)

def _guard(u):
    try:
        S.require_admin(u["id"])
        return True
    except PermissionError as ex:
        st.error(str(ex))
        return False

# ---------------------------------------------------------------- Dashboard
def dashboard(u):
    _head("Dashboard", "Ringkasan operasional dan analisis member")
    if not _guard(u):
        return
    scope = A.data_scope()
    if scope["synthetic"]:
        theme.banner("Data simulasi aktif", f"{scope['synthetic']} dari {scope['synthetic'] + scope['real']} member adalah data "
                     "SINTETIS untuk demonstrasi, bukan data asli Malibu Gym. Angka di bawah mencakup data tersebut.")
    k = A.kpis()
    theme.kpi_row([("Omzet total", rp(k["revenue"]), "Transaksi lunas", "wallet"),
                   ("Omzet hari ini", rp(k["revenue_today"]), "Pembayaran lunas hari ini", "calendar"),
                   ("Member aktif", f"{int(k['active_members'])}", "Masa aktif belum habis", "users"),
                   ("Kunjungan hari ini", f"{int(k['visits_today'])}", "Scan gate diterima", "activity")])
    df = A.features()
    t1, t2, t3, t4 = st.tabs(["Ringkasan Omzet", "Jam Tersibuk", "Segmentasi Member", "Prediksi Churn"])
    with t1:
        _tab_revenue()
    with t2:
        _tab_busiest()
    with t3:
        _tab_clusters(df)
    with t4:
        _tab_churn(df)

def _tab_revenue():
    rd = A.revenue_daily()
    if rd.empty:
        theme.empty_state("Belum ada transaksi lunas", "Konfirmasi pesanan di Kasir atau buat data sintetis di Data & Notifikasi.")
        return
    theme.section("Omzet harian", "Total pembayaran lunas per tanggal")
    fig = px.bar(rd, x="date", y="revenue", labels={"date": "Tanggal", "revenue": "Omzet (Rp)"})
    theme.chart(fig, "chart_revenue")

def _tab_busiest():
    h = A.busiest()
    if h is None:
        theme.empty_state("Belum ada data kunjungan", "Jam tersibuk dihitung dari scan gate yang diterima.")
        return
    pk = A.peak_summary(h)
    if pk:
        st.caption(f"Puncak kunjungan: {ID_DAYS[A.DAYS.index(pk['day'])]}, sekitar pukul {pk['hour']:02d}.00 "
                   f"(total {pk['total']} kunjungan tercatat).")
    h = h.copy(); h.index = ID_DAYS
    fig = px.imshow(h, aspect="auto", color_continuous_scale=[[0, "#141922"], [1, "#F5A524"]],
                    labels=dict(x="Jam", y="Hari", color="Kunjungan"))
    theme.chart(fig, "chart_busiest")

def _tab_clusters(df):
    cl, sil = A.clusters(df)
    if cl is None:
        theme.empty_state("Data member belum cukup", "K-Means membutuhkan minimal 8 member berpaket. Buat data sintetis untuk demo.")
        return
    theme.section("Kelompok member (K-Means)", f"Silhouette {sil}: makin dekat 1, kelompok makin terpisah jelas.")
    summ = A.cluster_summary(cl)
    for col, r in zip(st.columns(len(summ)), summ.itertuples()):
        with col:
            theme.md(f'<div class="mg-card"><small style="color:#8B94A5">{theme.esc(r.cluster)}</small>'
                     f'<b style="font-size:1.5rem;display:block">{r.jumlah} member</b><small>{r.persen}% dari total</small></div>')
    fig = px.scatter(cl, x="frequency", y="recency", color="cluster", hover_data=["name", "tenure"],
                     labels={"frequency": "Kunjungan 30 hari", "recency": "Hari sejak kunjungan terakhir", "cluster": "Kelompok"})
    theme.chart(fig, "chart_clusters")
    theme.table(summ.rename(columns={"cluster": "Kelompok", "frequency": "Rata-rata kunjungan 30 hari",
                                     "recency": "Rata-rata hari sejak kunjungan", "tenure": "Rata-rata lama member (hari)",
                                     "jumlah": "Jumlah", "persen": "Persen (%)"}))
    for name in summ["cluster"]:
        st.markdown(f"- **{name}**: {A.CLUSTER_NOTES.get(name, '')}")

def _tab_churn(df):
    ok, why = A.churn_readiness(df)
    if not ok:
        theme.empty_state("Prediksi churn belum dapat ditampilkan", why)
        return
    m, act = A.churn_model(df)
    theme.section("Evaluasi model", "Logistic Regression dibandingkan dengan Random Forest pada data uji.")
    theme.table(m.rename(columns={"model": "Model", "precision": "Precision", "recall": "Recall", "f1": "F1"}))
    st.caption("Skor member di bawah memakai Logistic Regression. Label churn = masa aktif habis tanpa perpanjangan. "
               "Skor member aktif bersifat in-sample, dan bila data sintetis dipakai, metrik hanya untuk demo.")
    risk = act[act.at_risk]
    theme.section("Member At-Risk", f"{len(risk)} member aktif dengan skor churn 60% atau lebih")
    if risk.empty:
        theme.empty_state("Tidak ada member At-Risk", "Semua member aktif berada di bawah ambang 60%.")
        return
    out = risk[["id", "name", "frequency", "recency", "churn_prob"]].copy()
    out["churn_prob"] = (out["churn_prob"] * 100).round(1)
    theme.table(out.rename(columns={"id": "ID", "name": "Nama", "frequency": "Kunjungan 30 hari",
                                    "recency": "Hari sejak kunjungan", "churn_prob": "Skor churn (%)"}))

# ---------------------------------------------------------------- Kasir
def kasir(u):
    _head("Kasir", "Konfirmasi pembayaran pesanan member")
    if not _guard(u):
        return
    orders = S.admin_pending_orders(u["id"])
    theme.section("Pesanan pending", f"{len(orders)} menunggu konfirmasi")
    if not orders:
        theme.empty_state("Tidak ada pesanan pending", "Pesanan baru dari member akan muncul di sini.")
    else:
        by_id = {o["id"]: o for o in orders}
        theme.table(pd.DataFrame(orders)[["id", "name", "paket", "amount", "method", "created_at"]]
                    .assign(amount=lambda d: d["amount"].map(rp))
                    .rename(columns={"id": "No", "name": "Member", "paket": "Paket", "amount": "Nominal",
                                     "method": "Metode", "created_at": "Dibuat"}))
        sel = st.selectbox("Pilih pesanan untuk diperiksa", list(by_id), key="kasir_sel",
                           format_func=lambda i: f"#{i} · {by_id[i]['name']} · {by_id[i]['paket']} · {rp(by_id[i]['amount'])}")
        o = by_id[sel]
        theme.md(f'<div class="mg-card"><b>Pesanan #{o["id"]}</b><br>Member: {theme.esc(o["name"])} ({theme.esc(o["email"])})<br>'
                 f'Paket: {theme.esc(o["paket"])} ({o["days"]} hari) · Nominal: <b>{rp(o["amount"])}</b> · Metode: {theme.esc(o["method"])}<br>'
                 f'Masa aktif saat ini: {theme.esc(o["current_end"] or "belum ada")}<br>'
                 f'Masa aktif setelah konfirmasi: <b>{theme.esc(S.projected_end(o))}</b></div>')
        st.write("")
        if st.button("Konfirmasi pembayaran", key="kasir_confirm", type="primary", icon=":material/check_circle:"):
            try:
                end = S.admin_confirm_payment(u["id"], sel)
                st.success(f"Pesanan #{sel} lunas. Masa aktif {o['name']} sampai {end}; QR akses telah diterbitkan.")
            except (ValueError, PermissionError) as ex:
                st.error(str(ex))
    theme.section("Pembayaran terbaru")
    paid = S.admin_recent_paid(u["id"])
    if paid:
        theme.table(pd.DataFrame(paid).assign(amount=lambda d: d["amount"].map(rp))
                    .rename(columns={"id": "No", "name": "Member", "paket": "Paket", "amount": "Nominal",
                                     "method": "Metode", "paid_at": "Dibayar"}))
    else:
        st.caption("Belum ada pembayaran lunas.")

# ---------------------------------------------------------------- Kelola Member
def members(u):
    _head("Kelola Member", "Aktifkan paket, reset password, dan ubah peran akun")
    if not _guard(u):
        return
    users = S.list_users(u["id"])
    q = st.text_input("Cari nama atau email", key="mm_search", placeholder="ketik untuk menyaring").strip().lower()
    shown = [x for x in users if q in x["name"].lower() or q in x["email"].lower()] if q else users
    theme.table(pd.DataFrame(shown).rename(columns={"id": "ID", "name": "Nama", "email": "Email", "role": "Peran",
                                                    "active_until": "Aktif sampai", "created_at": "Terdaftar"}) if shown else pd.DataFrame())
    st.caption("Akun sintetis (demo) tidak ditampilkan.")
    if not shown:
        theme.empty_state("Akun tidak ditemukan", "Ubah kata kunci pencarian.")
        return
    opts = {f"#{x['id']} · {x['name']} · {x['email']} ({x['role']})": x["id"] for x in shown}
    tid = opts[st.selectbox("Pilih akun", list(opts), key="mm_target")]
    t1, t2, t3 = st.tabs(["Aktifkan paket", "Reset password", "Ubah peran"])
    with t1:
        pk = {f"{p['name']} · {p['days']} hari · {rp(p['price'])}": p["id"] for p in S.packages()}
        ch = st.selectbox("Paket", list(pk), key="mm_pkg")
        mt = st.radio("Metode bayar", S.METHODS, horizontal=True, key="mm_method")
        if st.button("Aktifkan sekarang", key="mm_activate", type="primary"):
            try:
                st.success(f"Aktif sampai {S.activate_package(u['id'], tid, pk[ch], mt)}")
            except (ValueError, PermissionError) as ex:
                st.error(str(ex))
    with t2:
        npw = st.text_input("Password baru (minimal 8 karakter)", type="password", key="mm_newpw")
        if st.button("Reset password", key="mm_reset", type="primary"):
            try:
                S.reset_password(u["id"], tid, npw)
                st.success("Password diperbarui.")
            except (ValueError, PermissionError) as ex:
                st.error(str(ex))
    with t3:
        role = st.radio("Peran", ["member", "admin"], horizontal=True, key="mm_role")
        st.caption("Admin tidak dapat mengubah peran akunnya sendiri.")
        if st.button("Simpan peran", key="mm_saverole", type="primary"):
            try:
                S.set_role(u["id"], tid, role)
                st.success("Peran diperbarui.")
            except (ValueError, PermissionError) as ex:
                st.error(str(ex))

# ---------------------------------------------------------------- Gate
def _show_gate_result():
    r = st.session_state.get("gate_result")
    if r:
        ok, msg, at = r
        theme.md(f'<div class="mg-result {"ok" if ok else "bad"}"><b>{"AKSES DITERIMA" if ok else "AKSES DITOLAK"}</b>'
                 f'{theme.esc(msg)}<br><span>{theme.esc(at)}</span></div>')

def gate(u):
    _head("Smart Access Gate", "Simulasi gerbang: periksa QR member")
    if not _guard(u):
        return
    theme.banner("Simulasi", "Gate ini tidak terhubung ke perangkat fisik.")
    t1, t2 = st.tabs(["Token manual", "Kamera"])
    with t1:
        tok = st.text_input("Token QR", key="gate_token", placeholder="tempel token dari halaman QR Saya")
        if st.button("Periksa token", key="gate_scan_text", type="primary"):
            _do_scan(u, tok)
    with t2:
        img = st.camera_input("Arahkan QR ke kamera", key="gate_cam")
        if st.button("Periksa foto QR", key="gate_scan_cam", type="primary"):
            if not img:
                st.warning("Ambil foto QR terlebih dahulu.")
            else:
                try:
                    val = S.decode_qr(img.getvalue())
                except Exception:
                    st.error("Pembaca QR (OpenCV) tidak tersedia. Gunakan token manual.")
                    val = None
                if val is not None:
                    _do_scan(u, val)
    _show_gate_result()
    theme.section("Aktivitas gate terbaru")
    log = S.admin_gate_log(u["id"])
    if log:
        theme.table(pd.DataFrame(log).assign(result=lambda d: d["result"].map({"GRANTED": "Diterima", "DENIED": "Ditolak"}))
                    .rename(columns={"ts": "Waktu", "nama": "Nama", "result": "Hasil", "reason": "Keterangan"}))
    else:
        st.caption("Belum ada aktivitas.")

def _do_scan(u, token):
    try:
        ok, msg = S.admin_scan(u["id"], token)
        st.session_state["gate_result"] = (ok, msg, S.ts(S.now()))
    except PermissionError as ex:
        st.error(str(ex))

# ---------------------------------------------------------------- Alert
def _alert_type(msg):
    m = msg.lower()
    return "QR tidak valid" if "tidak valid" in m else "QR kedaluwarsa" if "kedaluwarsa" in m else "Scan ganda" if "bergantian" in m else "Lainnya"

def alerts(u):
    _head("Alert Keamanan", "Riwayat kejadian mencurigakan dari Smart Access Gate")
    if not _guard(u):
        return
    rows = S.admin_alerts(u["id"])
    if not rows:
        theme.empty_state("Tidak ada alert", "Alert muncul saat gate menolak QR tidak valid, kedaluwarsa, atau scan ganda.")
        return
    df = pd.DataFrame(rows).assign(jenis=lambda d: d["message"].map(_alert_type))
    counts = df["jenis"].value_counts()
    theme.kpi_row([("Total alert", str(len(df)), "50 terbaru", "shield-alert"),
                   ("QR tidak valid", str(int(counts.get("QR tidak valid", 0))), "Token tidak dikenal", "scan-line"),
                   ("QR kedaluwarsa", str(int(counts.get("QR kedaluwarsa", 0))), "Masa aktif habis", "calendar"),
                   ("Scan ganda", str(int(counts.get("Scan ganda", 0))), "< 10 menit", "users")])
    st.write("")
    theme.table(df[["ts", "jenis", "message"]].rename(columns={"ts": "Waktu", "jenis": "Jenis", "message": "Pesan"}))

# ---------------------------------------------------------------- Data & Notifikasi
def data_notif(u):
    _head("Data & Notifikasi", "Data demonstrasi dan notifikasi member At-Risk")
    if not _guard(u):
        return
    scope = A.data_scope()
    theme.section("Data sintetis", f"Saat ini: {scope['synthetic']} member sintetis, {scope['real']} member asli.")
    theme.banner("Data simulasi", "Data sintetis bukan data asli Malibu Gym dan hanya untuk memperagakan analisis.")
    n = st.number_input("Jumlah member sintetis", 10, 500, 150, step=10, key="seed_n")
    ok = st.checkbox("Saya paham ini menambah data simulasi ke database", key="seed_ok")
    if st.button("Buat data sintetis", key="seed_btn", type="primary", disabled=not ok):
        try:
            with st.spinner("Membuat data sintetis..."):
                made = seed.seed_as_admin(u["id"], int(n))
            st.success(f"{made} member sintetis dibuat. Buka Dashboard untuk melihat analisisnya.")
        except (ValueError, PermissionError) as ex:
            st.error(str(ex))
    theme.section("Notifikasi member At-Risk", "Dicatat di dalam aplikasi; tidak dikirim lewat WhatsApp/email.")
    df = A.features()
    ready, why = A.churn_readiness(df)
    if not ready:
        theme.empty_state("Belum bisa menentukan member At-Risk", why)
        return
    _, act = A.churn_model(df)
    ids = act[act.at_risk].id.tolist()
    st.write(f"Member At-Risk saat ini: **{len(ids)}**")
    if st.button("Catat notifikasi ke member At-Risk", key="notif_btn", type="primary", disabled=not ids):
        try:
            c = S.admin_notify(u["id"], ids, "Masa aktifmu segera berakhir. Perpanjang sekarang dan dapatkan promo!")
            st.success(f"{c} notifikasi dicatat di sistem (simulasi, tidak dikirim keluar).")
        except PermissionError as ex:
            st.error(str(ex))

PAGES = {"Dashboard": dashboard, "Kasir": kasir, "Kelola Member": members, "Smart Access Gate": gate,
         "Alert Keamanan": alerts, "Data & Notifikasi": data_notif}
