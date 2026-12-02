"""Halaman member: Paket & Pembayaran, QR Saya, Notifikasi."""
import pandas as pd
import streamlit as st

from core import service as S
from ui import nav, theme
from ui.theme import rp

def _head(key, subtitle):
    theme.page_header(key, subtitle, key, nav.ALL_PAGES[key].lucide)

def _membership(u):
    """Return (status, label tone) untuk akun."""
    if not u.get("qr_token") or not u.get("active_until"):
        return "Belum aktif", "muted"
    return ("Aktif", "ok") if S.parse(u["active_until"]) >= S.now() else ("Kedaluwarsa", "bad")

def paket(u):
    _head("Paket & Pembayaran", "Pilih paket membership, buat pesanan, lalu bayar di kasir")
    pk = S.packages()
    status, tone = _membership(u)
    until = "Tanpa batas" if u["role"] == "admin" else (u["active_until"] or "-")
    theme.md(f'<div class="mg-card">Status membership: {theme.badge(status, tone)} &nbsp; Aktif sampai: <b>{theme.esc(until)}</b></div>')
    theme.section("Pilihan paket")
    for col, p in zip(st.columns(len(pk)), pk):
        with col:
            theme.md(f'<div class="mg-card mg-price"><small>{theme.esc(p["name"])}</small><b>{rp(p["price"])}</b>'
                     f'<small>{p["days"]} hari</small></div>')
    theme.section("Buat pesanan", "Pembayaran dilakukan di kasir (simulasi).")
    labels = {f"{p['name']} · {p['days']} hari · {rp(p['price'])}": p["id"] for p in pk}
    with st.form("order_form"):
        choice = st.selectbox("Paket", list(labels), key="order_pkg")
        method = st.radio("Metode pembayaran", S.METHODS, horizontal=True, key="order_method")
        go = st.form_submit_button("Buat pesanan", type="primary")
    if go:
        try:
            oid = S.create_order(u["id"], labels[choice], method)
            st.success(f"Pesanan #{oid} dibuat. Selesaikan pembayaran ({method}) di kasir; status akan menjadi Lunas setelah dikonfirmasi.")
        except ValueError as ex:
            st.error(str(ex))
    theme.section("Riwayat transaksi")
    rows = S.my_orders(u["id"])
    if not rows:
        theme.empty_state("Belum ada transaksi", "Buat pesanan pertama Anda lewat formulir di atas.")
        return
    df = pd.DataFrame(rows)
    df["status"] = df["status"].map({"pending": "Menunggu kasir", "paid": "Lunas"})
    df["amount"] = df["amount"].map(rp)
    theme.table(df.rename(columns={"id": "No", "paket": "Paket", "amount": "Nominal", "method": "Metode",
                                   "status": "Status", "created_at": "Dibuat"}))

def qr_saya(u):
    _head("QR Saya", "QR Code pribadi untuk masuk gym")
    status, tone = _membership(u)
    if status == "Belum aktif":
        theme.empty_state("QR belum tersedia", "QR terbit setelah pembayaran pertama dikonfirmasi kasir. Buat pesanan di Paket & Pembayaran.")
        return
    forever = u["role"] == "admin"
    left, right = st.columns([1, 1.4], gap="large")
    with left:
        if status == "Aktif":
            st.image(S.qr_png(u["qr_token"]), width=260)
        else:
            theme.empty_state("QR kedaluwarsa", "Perpanjang paket agar QR dapat dipakai lagi.")
    with right:
        sisa = "" if forever else f" ({max((S.parse(u['active_until']) - S.now()).days, 0)} hari lagi)" if status == "Aktif" else ""
        theme.md(f'<div class="mg-card">Status: {theme.badge(status, tone)}<br><br>Aktif sampai: '
                 f'<b>{"Tanpa batas" if forever else theme.esc(u["active_until"])}</b>{theme.esc(sisa)}</div>')
        if status == "Aktif":
            st.caption("Token QR (untuk uji coba di Smart Access Gate):")
            st.code(u["qr_token"], language=None)
        else:
            st.warning(f"Masa aktif habis pada {u['active_until']}. Silakan perpanjang di Paket & Pembayaran.")

def notifikasi(u):
    _head("Notifikasi", "Pesan dari pengelola gym (tampil di dalam aplikasi)")
    rows = S.notifications(u["id"])
    if not rows:
        theme.empty_state("Belum ada notifikasi", "Pesan dari pengelola gym akan muncul di sini.")
        return
    for x in rows:
        theme.md(f'<div class="mg-card mg-notif" style="margin-bottom:10px"><small>{theme.esc(x["created_at"])}</small>{theme.esc(x["message"])}</div>')

PAGES = {"Paket & Pembayaran": paket, "QR Saya": qr_saya, "Notifikasi": notifikasi}
