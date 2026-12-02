import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["ADMIN_EMAIL"] = "admin@test.local"
os.environ["ADMIN_PASSWORD"] = "adminpass123"
for _k in ("DEMO_LOGIN_ENABLED", "DEMO_LOGIN_NAME", "DEMO_LOGIN_EMAIL", "DEMO_LOGIN_PASSWORD"):
    os.environ.pop(_k, None)  # tes hermetik: tidak terpengaruh .env pengembang
