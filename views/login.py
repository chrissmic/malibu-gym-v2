"""Halaman login & registrasi."""
import streamlit as st

from core import db, service as S
from ui import nav, theme

def _start_session(user):
    st.session_state["uid"] = user["id"]
    st.session_state["page"] = nav.default_page(user["role"])
    st.rerun()

def _hero():
    items = ["Paket membership dan pembayaran lewat kasir", "QR Code akses dengan Smart Access Gate (simulasi)",
             "Dashboard omzet, jam tersibuk, K-Means, dan prediksi churn"]
    lis = "".join(f'<li>{theme.icon("activity", 16)}<span>{theme.esc(i)}</span></li>' for i in items)
    theme.md(f'<div class="mg-hero"><div class="mg-logo" style="width:52px;height:52px">{theme.icon("dumbbell", 30)}</div>'
             '<h1>Malibu Gym V2</h1><p>Prototype transformasi digital gym: dari pendaftaran member hingga analisis '
             f'data operasional.</p><ul>{lis}</ul><p style="font-size:.8rem">Prototype akademik. Gerbang, pembayaran, '
             'dan notifikasi adalah simulasi.</p></div>')

def _login_form():
    cfg = db.demo_config()
    with st.form("login_form"):
        email = st.text_input("Email", value=cfg["email"], key="login_email", placeholder="nama@email.com")
        pw = st.text_input("Password", type="password", key="login_password")
        go = st.form_submit_button("Masuk", type="primary", **theme.fit(st.form_submit_button))
    if go:
        if not email.strip() or not pw:
            st.error("Email dan password wajib diisi.")
        else:
            u = S.login(email, pw)
            if u:
                _start_session(u)
            else:
                st.error("Email atau password salah. Periksa kembali, atau daftar di tab Daftar.")
    _demo_section()

def _demo_section():
    d = S.demo_status()
    if not d["enabled"]:
        return
    st.markdown("---")
    if not d["ready"]:
        st.warning("Login cepat aktif tetapi konfigurasinya belum lengkap:\n\n" + "\n".join(f"- {p}" for p in d["problems"])
                   + "\n\nPerbaiki di file `.env` (lihat `.env.example`), lalu jalankan ulang aplikasi.")
        return
    st.caption("Akses demo untuk konsultasi (hanya aktif di lingkungan lokal yang mengizinkannya).")
    if st.button(f"Masuk sebagai {d['name']}", key="btn_demo_login", type="primary", icon=":material/bolt:",
                 **theme.fit(st.button)):
        try:
            _start_session(S.login_demo())
        except S.DemoLoginError as ex:
            st.error(str(ex))

def _register_form():
    with st.form("register_form", clear_on_submit=False):
        n = st.text_input("Nama lengkap", key="reg_name")
        e = st.text_input("Email", key="reg_email", placeholder="nama@email.com")
        p = st.text_input("Password (minimal 8 karakter)", type="password", key="reg_pw")
        p2 = st.text_input("Ulangi password", type="password", key="reg_pw2")
        go = st.form_submit_button("Daftar sebagai member", type="primary", **theme.fit(st.form_submit_button))
    if go:
        if p != p2:
            st.error("Password dan pengulangannya tidak sama.")
            return
        try:
            S.register(n, e, p)
            st.success("Registrasi berhasil. Silakan pindah ke tab Masuk dan login dengan akun Anda.")
        except ValueError as ex:
            st.error(str(ex))

def render():
    theme.hide_sidebar()
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        _hero()
    with right:
        a, b = st.columns([3, 2], vertical_alignment="center")
        a.markdown("### Selamat datang")
        with b:
            theme.guide_button("Login")
        if not db.admin_exists():
            st.warning("Akun admin belum dibuat. Salin `.env.example` menjadi `.env`, isi `ADMIN_EMAIL` dan "
                       "`ADMIN_PASSWORD`, lalu restart aplikasi. Atau jalankan `python -m scripts.create_admin`.")
        t1, t2 = st.tabs(["Masuk", "Daftar"])
        with t1:
            _login_form()
        with t2:
            _register_form()
