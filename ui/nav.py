"""Definisi halaman & hak akses (data murni, tanpa Streamlit agar mudah diuji)."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Page:
    key: str      # sekaligus judul halaman & kunci panduan
    icon: str     # ikon Material untuk tombol navigasi
    lucide: str   # nama ikon Lucide untuk header halaman
    role: str     # "admin" atau "member"

ADMIN_PAGES = [
    Page("Dashboard", ":material/dashboard:", "layout-dashboard", "admin"),
    Page("Kasir", ":material/payments:", "credit-card", "admin"),
    Page("Kelola Member", ":material/group:", "users", "admin"),
    Page("Smart Access Gate", ":material/qr_code_scanner:", "scan-line", "admin"),
    Page("Alert Keamanan", ":material/shield:", "shield-alert", "admin"),
    Page("Data & Notifikasi", ":material/database:", "database", "admin"),
]
MEMBER_PAGES = [
    Page("Paket & Pembayaran", ":material/inventory_2:", "package", "member"),
    Page("QR Saya", ":material/qr_code_2:", "qr-code", "member"),
    Page("Notifikasi", ":material/notifications:", "bell", "member"),
]
ALL_PAGES = {p.key: p for p in ADMIN_PAGES + MEMBER_PAGES}

def allowed(role):
    """Halaman yang boleh dibuka: admin = semua, member = halaman member saja."""
    return ADMIN_PAGES + MEMBER_PAGES if role == "admin" else MEMBER_PAGES

def default_page(role):
    return ADMIN_PAGES[0].key if role == "admin" else MEMBER_PAGES[0].key

def resolve(role, requested):
    """Halaman yang valid untuk peran ini; permintaan di luar hak akses dialihkan ke halaman awal."""
    return requested if requested in {p.key for p in allowed(role)} else default_page(role)
