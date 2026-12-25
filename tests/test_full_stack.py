"""
OMAR IT Cyber Academy - Comprehensive Full-Stack Automated Test Suite.
Tests every page, static asset, branding rule (zero Gemini/Google in public UI),
authentication, RBAC, CRUD, IDOR defense, Cyber Labs, Quizzes, Projects,
OMAR IT AI tutor & admin toggle, media uploads, pricing/announcements, and live HTTP server.
"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.serving import make_server
from werkzeug.test import Client
from app import create_app
from config import Config


class FullStackOmarITTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="omarit_test_")
        self.db_path = os.path.join(self.tmpdir, "test.db")
        self.upload_dir = os.path.join(self.tmpdir, "uploads")
        os.makedirs(self.upload_dir, exist_ok=True)
        self.app = create_app(db_path=self.db_path, upload_folder=self.upload_dir)
        self.client = Client(self.app)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _login_admin(self, client):
        r = client.post(
            "/api/auth/login",
            data=json.dumps({"identifier": Config.ADMIN_EMAIL, "password": Config.ADMIN_PASSWORD}),
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        return r

    def test_01_all_public_pages_assets_and_brand_purity(self):
        pages = ["/", "/courses", "/lesson/how-computers-and-os-work", "/labs", "/quizzes", "/projects", "/ai-tutor", "/pricing", "/contact", "/auth"]
        asset_urls = set()
        for p in pages:
            resp = self.client.get(p)
            self.assertEqual(resp.status_code, 200, f"Page failed: {p}")
            html = resp.get_data(as_text=True)
            self.assertIn("OMAR IT", html)
            # Brand purity: ZERO mention of Gemini or Google on student/public UI
            self.assertNotIn("gemini", html.lower(), f"Forbidden brand leak 'gemini' found on {p}")
            self.assertNotIn("google", html.lower(), f"Forbidden brand leak 'google' found on {p}")
            # Collect all /static/ assets referenced in HTML
            for m in re.findall(r'(?:src|href)="(/static/[^"]+)"', html):
                asset_urls.add(m)

        self.assertTrue(len(asset_urls) >= 5)
        for url in asset_urls:
            ar = self.client.get(url)
            self.assertEqual(ar.status_code, 200, f"Broken static asset: {url}")

        # Health check
        h = self.client.get("/api/health")
        self.assertEqual(h.status_code, 200)
        self.assertEqual(json.loads(h.get_data(as_text=True))["status"], "ok")

    def test_02_auth_register_login_profile_logout_and_idor_notes(self):
        # Register student 1
        r = self.client.post("/api/auth/register", data=json.dumps({
            "username": "student1", "full_name": "ئەحمەد دهۆکی", "email": "s1@omarit.test", "password": "StrongPass123!"
        }), content_type="application/json")
        self.assertEqual(r.status_code, 201)

        # Dashboard accessible when logged in
        self.assertEqual(self.client.get("/dashboard").status_code, 200)

        # Toggle lesson complete (+XP)
        t1 = self.client.post("/api/lessons/1/toggle-complete")
        self.assertEqual(t1.status_code, 200)
        d1 = json.loads(t1.get_data(as_text=True))
        self.assertTrue(d1["completed"])
        self.assertGreater(d1["xp"], 0)

        # Notes CRUD (Create, Read, Update)
        cn = self.client.post("/api/notes", data=json.dumps({"title": "تێبینیا ١", "body": "chmod 600 test"}), content_type="application/json")
        self.assertEqual(cn.status_code, 201)
        note_id = json.loads(cn.get_data(as_text=True))["id"]

        un = self.client.put(f"/api/notes/{note_id}", data=json.dumps({"title": "تێبینیا نویکری", "body": "updated body"}), content_type="application/json")
        self.assertEqual(un.status_code, 200)

        # IDOR protection: Student 2 must NOT edit or delete Student 1's note
        c2 = Client(self.app)
        self.assertEqual(c2.post("/api/auth/register", data=json.dumps({
            "username": "student2", "full_name": "سارا زاخۆیی", "email": "s2@omarit.test", "password": "StrongPass123!"
        }), content_type="application/json").status_code, 201)
        self.assertEqual(c2.delete(f"/api/notes/{note_id}").status_code, 404)
        self.assertEqual(c2.put(f"/api/notes/{note_id}", data=json.dumps({"title": "hacked", "body": "hacked"}), content_type="application/json").status_code, 404)

        # Student 1 deletes own note
        self.assertEqual(self.client.delete(f"/api/notes/{note_id}").status_code, 200)

        # Profile update + password change + re-login
        pu = self.client.put("/api/auth/profile", data=json.dumps({
            "full_name": "ئەحمەد دهۆکی پرۆ", "current_password": "StrongPass123!", "new_password": "NewStrongPass99!"
        }), content_type="application/json")
        self.assertEqual(pu.status_code, 200)

        # Logout invalidates session
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

        # Re-login with new password
        self.assertEqual(self.client.post("/api/auth/login", data=json.dumps({
            "identifier": "s1@omarit.test", "password": "NewStrongPass99!"
        }), content_type="application/json").status_code, 200)

    def test_03_cyber_labs_tools_flags_quizzes_and_projects(self):
        # Register student
        self.client.post("/api/auth/register", data=json.dumps({
            "username": "lab_hero", "full_name": "قوتابیێ تاقیگەهێ", "email": "lab@omarit.test", "password": "LabPassword123!"
        }), content_type="application/json")

        # 1. Terminal lab
        tr = self.client.post("/api/labs/terminal", data=json.dumps({"command": "cat /var/backups/.secret_flag.txt", "cwd": "/home/student"}), content_type="application/json")
        self.assertEqual(tr.status_code, 200)
        self.assertIn("OMARIT{l1nux_f0r3ns1cs_m4st3r}", json.loads(tr.get_data(as_text=True))["output"])

        # Nmap + curl lab
        nm = self.client.post("/api/labs/terminal", data=json.dumps({"command": "nmap -sV 10.10.20.5"}), content_type="application/json")
        self.assertIn("8080/tcp", json.loads(nm.get_data(as_text=True))["output"])
        cu = self.client.post("/api/labs/terminal", data=json.dumps({"command": "curl http://10.10.20.5:8080/status"}), content_type="application/json")
        self.assertIn("OMARIT{nm4p_p0rt_d1sc0v3ry_pr0}", json.loads(cu.get_data(as_text=True))["output"])

        # 2. SQLi sandbox (Vulnerable succeeds, Secure blocks)
        sv = self.client.post("/api/labs/sqli", data=json.dumps({"mode": "vulnerable", "username": "admin' --", "password": "x"}), content_type="application/json")
        svd = json.loads(sv.get_data(as_text=True))
        self.assertTrue(svd["success"])
        self.assertIn("OMARIT{sql_1nj3ct10n_p4r4m3t3r1z3d_f1x}", svd["user"]["secret_note"])

        ss = self.client.post("/api/labs/sqli", data=json.dumps({"mode": "secure", "username": "admin' --", "password": "x"}), content_type="application/json")
        self.assertFalse(json.loads(ss.get_data(as_text=True))["success"])

        # 3. SOC logs & verification
        lg = self.client.get("/api/labs/soc-logs?level=CRITICAL")
        self.assertGreaterEqual(len(json.loads(lg.get_data(as_text=True))["logs"]), 1)
        socv = self.client.post("/api/labs/soc-verify", data=json.dumps({"attacker_ip": "185.220.101.44", "attack_type": "Brute-Force"}), content_type="application/json")
        self.assertTrue(json.loads(socv.get_data(as_text=True))["verified"])

        # 4. Security tools
        ht = self.client.post("/api/labs/tools", data=json.dumps({"tool": "hash", "text": "OMARIT"}), content_type="application/json")
        self.assertEqual(len(json.loads(ht.get_data(as_text=True))["sha256"]), 64)
        ct = self.client.post("/api/labs/tools", data=json.dumps({"tool": "codec", "action": "b64_decode", "text": "T01BUklUe2M0cmVmdWxfYjRzZTY0X24wdF9lbmNyeXB0aW9ufQ=="}), content_type="application/json")
        self.assertEqual(json.loads(ct.get_data(as_text=True))["result"], "OMARIT{c4reful_b4se64_n0t_encryption}")
        st = self.client.post("/api/labs/tools", data=json.dumps({"tool": "subnet", "cidr": "192.168.10.0/24"}), content_type="application/json")
        self.assertEqual(json.loads(st.get_data(as_text=True))["usable_hosts"], 254)

        # 5. Flag submission (wrong rejected, correct awards XP once)
        wf = self.client.post("/api/labs/1/submit-flag", data=json.dumps({"flag": "OMARIT{wrong}"}), content_type="application/json")
        self.assertEqual(wf.status_code, 400)
        rf = self.client.post("/api/labs/1/submit-flag", data=json.dumps({"flag": "OMARIT{l1nux_f0r3ns1cs_m4st3r}"}), content_type="application/json")
        self.assertEqual(rf.status_code, 200)
        self.assertTrue(json.loads(rf.get_data(as_text=True))["correct"])

        # 6. Quiz get + submit
        qg = self.client.get("/api/quizzes/1")
        qdata = json.loads(qg.get_data(as_text=True))
        self.assertGreaterEqual(len(qdata["questions"]), 3)
        ans = {str(q["id"]): "b" for q in qdata["questions"]}
        qs = self.client.post("/api/quizzes/1/submit", data=json.dumps({"answers": ans}), content_type="application/json")
        qres = json.loads(qs.get_data(as_text=True))
        self.assertEqual(qres["percentage"], 100)
        self.assertTrue(qres["passed"])

        # 7. Project submission
        ps = self.client.post("/api/projects/1/submit", data=json.dumps({"submission_url": "https://github.com/omar/lab", "notes": "Completed Kali + Ubuntu Host-Only lab with Nmap scan."}), content_type="application/json")
        self.assertEqual(ps.status_code, 201)

    def test_04_omar_it_ai_tutor_and_admin_controls(self):
        # Student cannot access admin
        self.client.post("/api/auth/register", data=json.dumps({
            "username": "ai_student", "full_name": "قوتابیێ AI", "email": "ai@omarit.test", "password": "AiPassword123!"
        }), content_type="application/json")
        self.assertEqual(self.client.get("/api/admin/overview").status_code, 403)

        # Ask OMAR IT AI grounded in lesson
        ai_res = self.client.post("/api/ai/chat", data=json.dumps({"question": "SQL Injection چییە و چاوا چارەسەر دبیت؟", "lesson_id": 11}), content_type="application/json")
        self.assertEqual(ai_res.status_code, 200)
        ad = json.loads(ai_res.get_data(as_text=True))
        self.assertEqual(ad["assistant"], "OMAR IT AI")
        self.assertIn("OMAR IT AI", ad["answer"])
        self.assertNotIn("gemini", ad["answer"].lower())
        self.assertNotIn("google", ad["answer"].lower())

        # Admin logs in and exercises FULL CRUD + AI toggle + Media Upload
        admin = Client(self.app)
        self._login_admin(admin)

        ov = admin.get("/api/admin/overview")
        self.assertEqual(ov.status_code, 200)
        ovd = json.loads(ov.get_data(as_text=True))
        self.assertGreaterEqual(ovd["stats"]["courses"], 5)
        self.assertGreaterEqual(ovd["stats"]["lessons"], 15)
        self.assertGreaterEqual(ovd["stats"]["ai_chats"], 1)

        # Admin disables OMAR IT AI -> Student gets 503
        dis = admin.put("/api/admin/settings", data=json.dumps({"ai_enabled": "false"}), content_type="application/json")
        self.assertEqual(dis.status_code, 200)
        blocked = self.client.post("/api/ai/chat", data=json.dumps({"question": "تاقیکرن"}), content_type="application/json")
        self.assertEqual(blocked.status_code, 503)

        # Admin re-enables OMAR IT AI
        self.assertEqual(admin.put("/api/admin/settings", data=json.dumps({"ai_enabled": "true", "ai_daily_limit": "50"}), content_type="application/json").status_code, 200)
        self.assertEqual(self.client.post("/api/ai/chat", data=json.dumps({"question": "فەرمانێن لینوکس چنە؟"}), content_type="application/json").status_code, 200)

        # Admin Media Upload (SVG image) + Fetch + Delete
        svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"><rect width="50" height="50" fill="#e11d48"/></svg>'
        up = admin.post("/api/admin/media", data={"file": (io.BytesIO(svg_bytes), "course_banner.svg")}, content_type="multipart/form-data")
        self.assertEqual(up.status_code, 201)
        upd = json.loads(up.get_data(as_text=True))
        self.assertEqual(admin.get(upd["url"]).status_code, 200)
        self.assertEqual(admin.delete(f"/api/admin/media/{upd['filename']}").status_code, 200)

        # Admin Course CRUD
        cc = admin.post("/api/admin/courses", data=json.dumps({"title": "کۆرسێ تاقیکرنێ", "description": "وەسف", "level": "تاقی", "track": "defensive", "price_iqd": 15000}), content_type="application/json")
        self.assertEqual(cc.status_code, 201)
        cid = json.loads(cc.get_data(as_text=True))["id"]
        self.assertEqual(admin.put(f"/api/admin/courses/{cid}", data=json.dumps({"price_iqd": 20000}), content_type="application/json").status_code, 200)

        # Admin Lesson CRUD
        cl = admin.post("/api/admin/lessons", data=json.dumps({"course_id": cid, "title": "وانەیا تاقی", "summary": "کورتە", "content_html": "<p>ناڤەرۆک</p>"}), content_type="application/json")
        self.assertEqual(cl.status_code, 201)
        lid = json.loads(cl.get_data(as_text=True))["id"]
        self.assertEqual(admin.delete(f"/api/admin/lessons/{lid}").status_code, 200)
        self.assertEqual(admin.delete(f"/api/admin/courses/{cid}").status_code, 200)

        # Admin Pricing & Announcements CRUD
        cp = admin.post("/api/admin/pricing", data=json.dumps({"name": "پلانا VIP", "price_iqd": 75000, "features_text": "هەمی تشت"}), content_type="application/json")
        self.assertEqual(cp.status_code, 201)
        pid = json.loads(cp.get_data(as_text=True))["id"]
        self.assertEqual(admin.delete(f"/api/admin/pricing/{pid}").status_code, 200)

        ca = admin.post("/api/admin/announcements", data=json.dumps({"title": "داشکاندنا زڤستانێ", "body": "داشکاندن بۆ کۆرسێن PRO"}), content_type="application/json")
        self.assertEqual(ca.status_code, 201)
        aid = json.loads(ca.get_data(as_text=True))["id"]
        self.assertEqual(admin.put(f"/api/admin/announcements/{aid}", data=json.dumps({"is_active": False}), content_type="application/json").status_code, 200)
        self.assertEqual(admin.delete(f"/api/admin/announcements/{aid}").status_code, 200)

        # Contact message -> Admin marks resolved -> deletes
        cm = self.client.post("/api/contact", data=json.dumps({"name": "عەلی", "email": "ali@test.com", "subject": "پرسیار", "message": "ئەرێ کۆرسێ لینوکس بۆ دەستپێکانە؟"}), content_type="application/json")
        self.assertEqual(cm.status_code, 201)
        mid = json.loads(cm.get_data(as_text=True))["id"]
        self.assertEqual(admin.put(f"/api/admin/messages/{mid}", data=json.dumps({"status": "resolved"}), content_type="application/json").status_code, 200)
        self.assertEqual(admin.delete(f"/api/admin/messages/{mid}").status_code, 200)

    def test_05_real_live_http_server_socket(self):
        server = make_server("127.0.0.1", 0, self.app)
        port = server.server_port
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["status"], "ok")
                self.assertEqual(data["brand"], "OMAR IT Cyber Academy")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                body = resp.read().decode("utf-8")
                self.assertIn("OMAR IT", body)
                self.assertNotIn("gemini", body.lower())
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
