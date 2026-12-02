import os
from contextlib import contextmanager
import pytest
from core import analytics as A, db, seed, service as S
from ui import nav
from ui.guide_content import GUIDES

db.init()
KEYS = ("DEMO_LOGIN_ENABLED", "DEMO_LOGIN_NAME", "DEMO_LOGIN_EMAIL", "DEMO_LOGIN_PASSWORD")

@contextmanager
def demo_env(**kw):
    old = {k: os.environ.get(k) for k in KEYS}
    for k in KEYS: os.environ.pop(k, None)
    os.environ.update({k: v for k, v in kw.items()})
    try: yield
    finally:
        for k, v in old.items():
            os.environ.pop(k, None)
            if v is not None: os.environ[k] = v

def _admin(): return S.login("admin@test.local", "adminpass123")

def _count(email):
    with db.conn() as c: return c.execute("SELECT COUNT(*) FROM users WHERE email=?", (email,)).fetchone()[0]

# ---------- login cepat ----------
def test_demo_disabled_by_default():
    with demo_env():
        assert not S.demo_status()["enabled"]
        with pytest.raises(S.DemoLoginError): S.login_demo()

def test_demo_incomplete_and_placeholder_rejected():
    with demo_env(DEMO_LOGIN_ENABLED="true", DEMO_LOGIN_EMAIL="inc@malibu.local"):
        st = S.demo_status(); assert st["enabled"] and not st["ready"] and st["problems"]
        with pytest.raises(S.DemoLoginError): S.login_demo()
    with demo_env(DEMO_LOGIN_ENABLED="true", DEMO_LOGIN_EMAIL="ph@malibu.local", DEMO_LOGIN_PASSWORD=db.DEMO_PW_PLACEHOLDER):
        with pytest.raises(S.DemoLoginError): S.login_demo()
    assert _count("inc@malibu.local") == 0 and _count("ph@malibu.local") == 0

def test_demo_login_creates_admin_and_logs_in():
    with demo_env(DEMO_LOGIN_ENABLED="true", DEMO_LOGIN_NAME="Pa Andi", DEMO_LOGIN_EMAIL="pa.andi@malibu.local", DEMO_LOGIN_PASSWORD="passdemo-123"):
        assert S.demo_status()["ready"]
        u = S.login_demo()
        assert u["role"] == "admin" and u["name"] == "Pa Andi" and u["active_until"] == db.FOREVER
        assert S.login("pa.andi@malibu.local", "passdemo-123")  # login biasa tetap jalan
        assert u["pw_hash"] != "passdemo-123"  # tersimpan sebagai hash
        S.login_demo(); assert _count("pa.andi@malibu.local") == 1  # idempotent

def test_demo_never_resets_existing_account():
    S.register("Demo Member", "taken@malibu.local", "passwordasli1")
    with demo_env(DEMO_LOGIN_ENABLED="true", DEMO_LOGIN_EMAIL="taken@malibu.local", DEMO_LOGIN_PASSWORD="passdemo-123"):
        with pytest.raises(S.DemoLoginError): S.login_demo()  # bukan admin: ditolak, tidak diam-diam dijadikan admin
    u = S.login("taken@malibu.local", "passwordasli1")
    assert u and u["role"] == "member"  # password dan peran utuh

def test_demo_not_provisioned_when_disabled():
    with demo_env(DEMO_LOGIN_ENABLED="false", DEMO_LOGIN_EMAIL="off@malibu.local", DEMO_LOGIN_PASSWORD="passdemo-123"):
        db.init(); assert _count("off@malibu.local") == 0

def test_demo_prefill_email():
    with demo_env(DEMO_LOGIN_ENABLED="true"): assert db.demo_config()["email"] == "pa.andi@malibu.local"
    with demo_env(DEMO_LOGIN_EMAIL="x@y.zz"): assert db.demo_config()["email"] == "x@y.zz"
    with demo_env(): assert db.demo_config()["email"] == ""

# ---------- proteksi service ----------
def test_admin_only_operations_blocked_for_member():
    m = S.get_user(S.register("Bukan Admin", "ba@x.com", "password123"))
    calls = [lambda: S.admin_pending_orders(m["id"]), lambda: S.admin_confirm_payment(m["id"], 1),
             lambda: S.admin_scan(m["id"], "x"), lambda: S.admin_alerts(m["id"]), lambda: S.admin_gate_log(m["id"]),
             lambda: S.admin_recent_paid(m["id"]), lambda: S.admin_notify(m["id"], [m["id"]], "hai"),
             lambda: seed.seed_as_admin(m["id"], 20), lambda: S.require_admin(m["id"]), lambda: S.require_admin(None)]
    for c in calls:
        with pytest.raises(PermissionError): c()

def test_cashier_flow_via_admin_wrappers():
    a = _admin(); uid = S.register("Kasir Uji", "ku@x.com", "password123")
    tx = S.create_order(uid, 2, "Tunai")
    o = [x for x in S.admin_pending_orders(a["id"]) if x["id"] == tx][0]
    assert o["email"] == "ku@x.com" and o["days"] == 30
    S.admin_confirm_payment(a["id"], tx)
    end = S.get_user(uid)["active_until"]; assert end and S.get_user(uid)["qr_token"]
    with pytest.raises(ValueError): S.admin_confirm_payment(a["id"], tx)  # hanya sekali
    assert any(p["id"] == tx for p in S.admin_recent_paid(a["id"]))

def test_projected_end_matches_confirmation():
    a = _admin(); uid = S.register("Proj", "proj@x.com", "password123"); tx = S.create_order(uid, 2, "QRIS")
    o = [x for x in S.admin_pending_orders(a["id"]) if x["id"] == tx][0]
    exp = S.parse(S.projected_end(o)); real = S.parse(S.admin_confirm_payment(a["id"], tx))
    assert abs((real - exp).total_seconds()) < 5

def test_admin_scan_and_gate_log():
    a = _admin(); uid = S.register("Gate Uji", "gu@x.com", "password123")
    S.confirm_payment(S.create_order(uid, 1, "Tunai")); tok = S.get_user(uid)["qr_token"]
    assert S.admin_scan(a["id"], tok)[0]
    ok, msg = S.admin_scan(a["id"], tok); assert not ok and "ganda" in msg
    assert not S.admin_scan(a["id"], "palsu")[0]
    log = S.admin_gate_log(a["id"]); assert log and {"ts", "nama", "result", "reason"} <= set(log[0])
    assert S.admin_alerts(a["id"])

def test_seed_validation_and_notify():
    a = _admin()
    with pytest.raises(ValueError): seed.seed_as_admin(a["id"], 5)
    assert seed.seed_as_admin(a["id"], 30) == 30
    assert A.data_scope()["synthetic"] >= 30
    uid = S.register("Notif", "nt@x.com", "password123")
    assert S.admin_notify(a["id"], [uid], "Halo") == 1 and S.notifications(uid)[0]["message"] == "Halo"

# ---------- analitik ----------
def test_churn_readiness_messages_and_helpers():
    import pandas as pd
    empty = pd.DataFrame(columns=["id", "name", *A.FEATS, "churn"])
    ok, why = A.churn_readiness(empty); assert not ok and "30" in why
    assert A.churn_model(empty) == (None, None)
    assert A.peak_summary(None) is None
    seed.seed(60); df = A.features(); cl, _ = A.clusters(df)
    s = A.cluster_summary(cl); assert s["jumlah"].sum() == len(cl) and abs(s["persen"].sum() - 100) < 1
    pk = A.peak_summary(A.busiest()); assert 0 <= pk["hour"] <= 23 and pk["day"] in A.DAYS

# ---------- navigasi & panduan ----------
def test_every_page_has_guide_with_content():
    assert set(GUIDES) == {"Login"} | set(nav.ALL_PAGES)
    for k, g in GUIDES.items():
        assert g["purpose"] and len(g["steps"]) >= 3, k

def test_simulation_notes_present():
    txt = lambda k: " ".join(GUIDES[k]["notes"]).lower()
    assert "simulasi" in txt("Smart Access Gate") and "simulasi" in txt("Kasir")
    assert "whatsapp" in txt("Data & Notifikasi") and "sintetis" in txt("Data & Notifikasi")
    assert "whatsapp" in txt("Notifikasi")

def test_navigation_role_access():
    assert [p.key for p in nav.allowed("member")] == ["Paket & Pembayaran", "QR Saya", "Notifikasi"]
    assert len(nav.allowed("admin")) == 9
    assert nav.resolve("member", "Dashboard") == "Paket & Pembayaran"  # member tidak bisa membuka halaman admin
    assert nav.resolve("admin", "Kasir") == "Kasir" and nav.resolve("admin", None) == "Dashboard"
