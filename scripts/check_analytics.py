import requests
import json

BASE = "http://127.0.0.1:5000"
ADMIN_EMAIL = "edutechlmsofficial@gmail.com"
ADMIN_PW = "edutechlms123"

sess = requests.Session()
try:
    r = sess.post(
        f"{BASE}/api/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PW},
        timeout=10,
    )
    print("LOGIN_STATUS", r.status_code)
    print("LOGIN_BODY", r.json())
    token = r.json().get("token")
    headers = {"Authorization": f"Bearer {token}"}

    ra = sess.get(
        f"{BASE}/api/admin/analytics/daily_active?days=7", headers=headers, timeout=10
    )
    print("\nDAILY_ACTIVE_STATUS", ra.status_code)
    print(json.dumps(ra.json(), indent=2))

    rc = sess.get(
        f"{BASE}/api/admin/analytics/daily_completions?days=7",
        headers=headers,
        timeout=10,
    )
    print("\nDAILY_COMPLETIONS_STATUS", rc.status_code)
    print(json.dumps(rc.json(), indent=2))
except Exception as e:
    print("ERROR", str(e))
