"""Malibu Gym V2: titik masuk Streamlit (session, navigasi, pemanggilan halaman)."""
import streamlit as st

st.set_page_config(page_title="Malibu Gym V2", page_icon=":material/fitness_center:", layout="wide",
                   initial_sidebar_state="expanded")

from core import db, service as S  # noqa: E402
from ui import nav, theme  # noqa: E402
from views import admin, login, member  # noqa: E402

def _go(key):
    st.session_state["page"] = key

def _logout():
    for k in list(st.session_state.keys()):
        del st.session_state[k]

def _sidebar(u, current):
    with st.sidebar:
        theme.brand_block()
        theme.user_block(u["name"], u["role"])
        groups = [("Admin", nav.ADMIN_PAGES), ("Member", nav.MEMBER_PAGES)] if u["role"] == "admin" else [("Menu", nav.MEMBER_PAGES)]
        for label, pages in groups:
            theme.nav_label(label if u["role"] == "admin" else "Menu")
            for p in pages:
                st.button(p.key, key=f"nav_{p.key}", icon=p.icon, on_click=_go, args=(p.key,),
                          type="primary" if p.key == current else "secondary", **theme.fit(st.button))
        st.divider()
        st.button("Keluar", key="btn_logout", icon=":material/logout:", on_click=_logout, **theme.fit(st.button))

def main():
    try:
        db.init()
    except Exception as ex:  # tampilkan pesan jelas, bukan stack trace
        st.error(f"Database tidak dapat disiapkan: {ex}")
        st.stop()
    theme.inject_css()
    uid = st.session_state.get("uid")
    u = S.get_user(uid) if uid else None
    if uid and not u:
        _logout()
    if not u:
        login.render()
        return
    current = nav.resolve(u["role"], st.session_state.get("page"))
    st.session_state["page"] = current
    _sidebar(u, current)
    if current in admin.PAGES and u["role"] == "admin":
        admin.PAGES[current](u)
    else:
        member.PAGES[current](u)

main()
