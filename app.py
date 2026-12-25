"""
OMAR IT Cyber Academy (Kurdish Badini)
Full-Stack Production-Ready WSGI Application (Werkzeug + Jinja2 + SQLite3).
Includes: Auth/RBAC, Curriculum, Interactive Cyber Labs, Quizzes, Projects,
Pricing/Announcements, Image Uploads, OMAR IT AI Backend Engine, and Full Admin Dashboard.
"""
import json
import os
import re
import secrets
from datetime import datetime, timezone
from jinja2 import Environment, FileSystemLoader, select_autoescape
from werkzeug.exceptions import HTTPException, NotFound
from werkzeug.middleware.shared_data import SharedDataMiddleware
from werkzeug.routing import Map, Rule
from werkzeug.serving import run_simple
from werkzeug.utils import redirect, secure_filename
from werkzeug.wrappers import Request, Response

from ai_service import ask_omar_it_ai, get_ai_settings
from auth import (
    compute_rank,
    create_session,
    destroy_session,
    get_user_by_session,
    hash_password,
    verify_password,
)
from config import Config
from database import get_connection, hash_flag, init_db
from lab_engine import (
    execute_terminal_command,
    get_soc_logs,
    run_security_tool,
    run_sqli_sandbox,
    verify_soc_investigation,
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}


def slugify(text: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").lower()).strip("-")
    if not base:
        base = "item-" + secrets.token_hex(4)
    return base[:60]


class OmarITApp:
    def __init__(self, db_path: str = None, upload_folder: str = None):
        self.db_path = db_path or Config.DATABASE_PATH
        self.upload_folder = upload_folder or Config.UPLOAD_FOLDER
        os.makedirs(self.upload_folder, exist_ok=True)
        init_db(self.db_path)

        template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
        self.jinja = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(["html", "xml"]),
        )

        self.url_map = Map([
            # Web Pages
            Rule("/", endpoint="page_home", methods=["GET"]),
            Rule("/courses", endpoint="page_courses", methods=["GET"]),
            Rule("/lesson/<slug>", endpoint="page_lesson", methods=["GET"]),
            Rule("/labs", endpoint="page_labs", methods=["GET"]),
            Rule("/quizzes", endpoint="page_quizzes", methods=["GET"]),
            Rule("/projects", endpoint="page_projects", methods=["GET"]),
            Rule("/ai-tutor", endpoint="page_ai_tutor", methods=["GET"]),
            Rule("/pricing", endpoint="page_pricing", methods=["GET"]),
            Rule("/dashboard", endpoint="page_dashboard", methods=["GET"]),
            Rule("/auth", endpoint="page_auth", methods=["GET"]),
            Rule("/admin", endpoint="page_admin", methods=["GET"]),
            Rule("/contact", endpoint="page_contact", methods=["GET"]),

            # Public & Health APIs
            Rule("/api/health", endpoint="api_health", methods=["GET"]),
            Rule("/api/courses", endpoint="api_courses", methods=["GET"]),
            Rule("/api/lessons/<slug>", endpoint="api_lesson_detail", methods=["GET"]),
            Rule("/api/labs", endpoint="api_labs", methods=["GET"]),
            Rule("/api/projects", endpoint="api_projects_list", methods=["GET"]),
            Rule("/api/projects/<int:project_id>/submit", endpoint="api_project_submit", methods=["POST"]),
            Rule("/api/quizzes/<int:course_id>", endpoint="api_quiz_get", methods=["GET"]),
            Rule("/api/quizzes/<int:course_id>/submit", endpoint="api_quiz_submit", methods=["POST"]),
            Rule("/api/contact", endpoint="api_contact", methods=["POST"]),

            # OMAR IT AI APIs (Backend-only engine; API key never exposed)
            Rule("/api/ai/status", endpoint="api_ai_status", methods=["GET"]),
            Rule("/api/ai/chat", endpoint="api_ai_chat", methods=["POST"]),
            Rule("/api/ai/history", endpoint="api_ai_history", methods=["GET"]),

            # Auth APIs
            Rule("/api/auth/register", endpoint="api_register", methods=["POST"]),
            Rule("/api/auth/login", endpoint="api_login", methods=["POST"]),
            Rule("/api/auth/logout", endpoint="api_logout", methods=["POST"]),
            Rule("/api/auth/me", endpoint="api_me", methods=["GET"]),
            Rule("/api/auth/profile", endpoint="api_profile_update", methods=["PUT"]),

            # Student Progress & Notes CRUD
            Rule("/api/lessons/<int:lesson_id>/toggle-complete", endpoint="api_lesson_toggle", methods=["POST"]),
            Rule("/api/notes", endpoint="api_notes_collection", methods=["GET", "POST"]),
            Rule("/api/notes/<int:note_id>", endpoint="api_note_item", methods=["PUT", "DELETE"]),

            # Interactive Lab APIs
            Rule("/api/labs/terminal", endpoint="api_lab_terminal", methods=["POST"]),
            Rule("/api/labs/sqli", endpoint="api_lab_sqli", methods=["POST"]),
            Rule("/api/labs/soc-logs", endpoint="api_lab_soc_logs", methods=["GET"]),
            Rule("/api/labs/soc-verify", endpoint="api_lab_soc_verify", methods=["POST"]),
            Rule("/api/labs/tools", endpoint="api_lab_tools", methods=["POST"]),
            Rule("/api/labs/<int:lab_id>/submit-flag", endpoint="api_lab_flag", methods=["POST"]),

            # Admin Full Control CRUD APIs
            Rule("/api/admin/overview", endpoint="api_admin_overview", methods=["GET"]),
            Rule("/api/admin/courses", endpoint="api_admin_courses_create", methods=["POST"]),
            Rule("/api/admin/courses/<int:cid>", endpoint="api_admin_courses_item", methods=["PUT", "DELETE"]),
            Rule("/api/admin/lessons", endpoint="api_admin_lessons_create", methods=["POST"]),
            Rule("/api/admin/lessons/<int:lid>", endpoint="api_admin_lessons_item", methods=["PUT", "DELETE"]),
            Rule("/api/admin/labs", endpoint="api_admin_labs_create", methods=["POST"]),
            Rule("/api/admin/labs/<int:lab_id>", endpoint="api_admin_labs_item", methods=["PUT", "DELETE"]),
            Rule("/api/admin/quizzes", endpoint="api_admin_quizzes_create", methods=["POST"]),
            Rule("/api/admin/quizzes/<int:qid>", endpoint="api_admin_quizzes_delete", methods=["DELETE"]),
            Rule("/api/admin/projects", endpoint="api_admin_projects_create", methods=["POST"]),
            Rule("/api/admin/projects/<int:pid>", endpoint="api_admin_projects_delete", methods=["DELETE"]),
            Rule("/api/admin/pricing", endpoint="api_admin_pricing_create", methods=["POST"]),
            Rule("/api/admin/pricing/<int:plan_id>", endpoint="api_admin_pricing_item", methods=["PUT", "DELETE"]),
            Rule("/api/admin/announcements", endpoint="api_admin_announcements_create", methods=["POST"]),
            Rule("/api/admin/announcements/<int:aid>", endpoint="api_admin_announcements_item", methods=["PUT", "DELETE"]),
            Rule("/api/admin/settings", endpoint="api_admin_settings_update", methods=["PUT"]),
            Rule("/api/admin/media", endpoint="api_admin_media_collection", methods=["GET", "POST"]),
            Rule("/api/admin/media/<filename>", endpoint="api_admin_media_delete", methods=["DELETE"]),
            Rule("/api/admin/users/<int:uid>", endpoint="api_admin_users_item", methods=["PUT", "DELETE"]),
            Rule("/api/admin/messages/<int:mid>", endpoint="api_admin_messages_item", methods=["PUT", "DELETE"]),
        ])

    # ---------- Helpers ----------
    def conn(self):
        return get_connection(self.db_path)

    def current_user(self, request: Request, conn):
        token = request.cookies.get(Config.SESSION_COOKIE_NAME)
        return get_user_by_session(conn, token)

    def site_settings(self, conn) -> dict:
        rows = conn.execute("SELECT key, value FROM site_settings").fetchall()
        return {r["key"]: r["value"] for r in rows}

    def active_announcements(self, conn) -> list:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT id, title, body, link_url FROM announcements WHERE is_active = 1 ORDER BY id DESC LIMIT 2"
            ).fetchall()
        ]

    def json_resp(self, data: dict, status: int = 200) -> Response:
        return Response(
            json.dumps(data, ensure_ascii=False),
            status=status,
            content_type="application/json; charset=utf-8",
        )

    def parse_json(self, request: Request):
        try:
            raw = request.get_data(as_text=True) or "{}"
            data = json.loads(raw)
            if not isinstance(data, dict):
                return None, "فۆرماتا JSON پێدڤییە Object بیت."
            return data, None
        except Exception:
            return None, "داتایا JSON نەدروستە."

    def render(self, template_name: str, request: Request, conn, status: int = 200, **context) -> Response:
        user = self.current_user(request, conn)
        rank = compute_rank(user["xp"]) if user else None
        settings = self.site_settings(conn)
        tmpl = self.jinja.get_template(template_name)
        html = tmpl.render(
            app_name=settings.get("site_title", Config.APP_NAME),
            site_settings=settings,
            announcements=self.active_announcements(conn),
            ai_enabled=settings.get("ai_enabled", "true").lower() == "true",
            user=user,
            rank=rank,
            current_path=request.path,
            **context,
        )
        return Response(html, status=status, content_type="text/html; charset=utf-8")

    def add_security_headers(self, response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; font-src 'self' data:;",
        )
        return response

    def require_auth(self, request: Request, conn):
        user = self.current_user(request, conn)
        if not user:
            return None, self.json_resp({"error": "پێدڤییە سەرەتا بچیتە ژوورێ (Login)."}, status=401)
        return user, None

    def require_admin(self, request: Request, conn):
        user, err = self.require_auth(request, conn)
        if err:
            return None, err
        if user["role"] != "admin":
            return None, self.json_resp({"error": "تە دەستهەلاتا ئەدمین نینە (403 Forbidden)."}, status=403)
        return user, None

    # ---------- Web Pages ----------
    def page_home(self, request: Request, conn):
        stats = {
            "courses": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
            "lessons": conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0],
            "labs": conn.execute("SELECT COUNT(*) FROM labs").fetchone()[0],
            "projects": conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
            "quizzes": conn.execute("SELECT COUNT(*) FROM quiz_questions").fetchone()[0],
        }
        courses = [
            dict(r)
            for r in conn.execute(
                """
                SELECT c.*, COUNT(l.id) AS lesson_count
                FROM courses c LEFT JOIN lessons l ON l.course_id = c.id
                GROUP BY c.id ORDER BY c.sort_order ASC, c.id ASC
                """
            ).fetchall()
        ]
        plans = [
            dict(r)
            for r in conn.execute("SELECT * FROM pricing_plans WHERE is_active = 1 ORDER BY sort_order ASC").fetchall()
        ]
        return self.render("index.html", request, conn, stats=stats, courses=courses, plans=plans)

    def page_courses(self, request: Request, conn):
        track = (request.args.get("track") or "").strip()
        q = (request.args.get("q") or "").strip()
        sql = """
            SELECT c.*, COUNT(l.id) AS lesson_count
            FROM courses c LEFT JOIN lessons l ON l.course_id = c.id
            WHERE 1=1
        """
        params = []
        if track:
            sql += " AND c.track = ?"
            params.append(track)
        if q:
            sql += " AND (c.title LIKE ? OR c.description LIKE ?)"
            params.extend([f"%{q}%", f"%{q}%"])
        sql += " GROUP BY c.id ORDER BY c.sort_order ASC, c.id ASC"
        courses = [dict(r) for r in conn.execute(sql, params).fetchall()]

        user = self.current_user(request, conn)
        completed_ids = set()
        if user:
            completed_ids = {
                r["lesson_id"]
                for r in conn.execute("SELECT lesson_id FROM user_progress WHERE user_id = ?", (user["id"],)).fetchall()
            }
        for c in courses:
            lessons = [
                dict(l)
                for l in conn.execute(
                    "SELECT id, slug, title, summary, duration_min, xp_reward, sort_order FROM lessons WHERE course_id = ? ORDER BY sort_order ASC, id ASC",
                    (c["id"],),
                ).fetchall()
            ]
            for l in lessons:
                l["completed"] = l["id"] in completed_ids
            c["lessons"] = lessons
        return self.render("courses.html", request, conn, courses=courses, selected_track=track, query=q)

    def page_lesson(self, request: Request, conn, slug: str):
        lesson_row = conn.execute(
            """
            SELECT l.*, c.title AS course_title, c.slug AS course_slug, c.track AS course_track
            FROM lessons l JOIN courses c ON c.id = l.course_id
            WHERE l.slug = ?
            """,
            (slug,),
        ).fetchone()
        if not lesson_row:
            return self.render("error.html", request, conn, status=404, code=404, message="ئەڤ وانەیە نەهاتە دیتن.")
        lesson = dict(lesson_row)
        siblings = [
            dict(r)
            for r in conn.execute(
                "SELECT id, slug, title, sort_order FROM lessons WHERE course_id = ? ORDER BY sort_order ASC, id ASC",
                (lesson["course_id"],),
            ).fetchall()
        ]
        user = self.current_user(request, conn)
        completed = False
        notes = []
        if user:
            completed = (
                conn.execute(
                    "SELECT 1 FROM user_progress WHERE user_id = ? AND lesson_id = ?",
                    (user["id"], lesson["id"]),
                ).fetchone()
                is not None
            )
            notes = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, title, body, updated_at FROM user_notes WHERE user_id = ? AND lesson_id = ? ORDER BY updated_at DESC",
                    (user["id"], lesson["id"]),
                ).fetchall()
            ]
        return self.render("lesson.html", request, conn, lesson=lesson, siblings=siblings, completed=completed, notes=notes)

    def page_labs(self, request: Request, conn):
        labs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, slug, title, category, difficulty, lab_type, scenario, hints, xp_reward FROM labs ORDER BY id ASC"
            ).fetchall()
        ]
        user = self.current_user(request, conn)
        solved_ids = set()
        if user:
            solved_ids = {
                r["lab_id"]
                for r in conn.execute("SELECT lab_id FROM lab_submissions WHERE user_id = ?", (user["id"],)).fetchall()
            }
        for lb in labs:
            lb["solved"] = lb["id"] in solved_ids
        return self.render("labs.html", request, conn, labs=labs, soc_logs=get_soc_logs())

    def page_quizzes(self, request: Request, conn):
        courses = [
            dict(r)
            for r in conn.execute(
                """
                SELECT c.id, c.slug, c.title, c.level, COUNT(q.id) AS q_count
                FROM courses c JOIN quiz_questions q ON q.course_id = c.id
                GROUP BY c.id ORDER BY c.sort_order ASC
                """
            ).fetchall()
        ]
        user = self.current_user(request, conn)
        attempts = []
        if user:
            attempts = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT qa.*, c.title AS course_title
                    FROM quiz_attempts qa JOIN courses c ON c.id = qa.course_id
                    WHERE qa.user_id = ? ORDER BY qa.attempted_at DESC LIMIT 15
                    """,
                    (user["id"],),
                ).fetchall()
            ]
        return self.render("quizzes.html", request, conn, courses=courses, attempts=attempts)

    def page_projects(self, request: Request, conn):
        projects = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id ASC").fetchall()]
        user = self.current_user(request, conn)
        my_subs = {}
        if user:
            for r in conn.execute(
                "SELECT project_id, status, submission_url, submitted_at FROM project_submissions WHERE user_id = ? ORDER BY id DESC",
                (user["id"],),
            ).fetchall():
                my_subs.setdefault(r["project_id"], dict(r))
        return self.render("projects.html", request, conn, projects=projects, my_subs=my_subs)

    def page_ai_tutor(self, request: Request, conn):
        lessons = [
            dict(r)
            for r in conn.execute(
                "SELECT l.id, l.title, c.title AS course_title FROM lessons l JOIN courses c ON c.id = l.course_id ORDER BY c.sort_order, l.sort_order"
            ).fetchall()
        ]
        user = self.current_user(request, conn)
        history = []
        if user:
            history = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, question, answer, created_at FROM ai_chat_logs WHERE user_id = ? ORDER BY id DESC LIMIT 12",
                    (user["id"],),
                ).fetchall()
            ]
            history.reverse()
        return self.render("ai_tutor.html", request, conn, lessons=lessons, history=history)

    def page_pricing(self, request: Request, conn):
        plans = [
            dict(r)
            for r in conn.execute("SELECT * FROM pricing_plans WHERE is_active = 1 ORDER BY sort_order ASC, id ASC").fetchall()
        ]
        return self.render("pricing.html", request, conn, plans=plans)

    def page_dashboard(self, request: Request, conn):
        user = self.current_user(request, conn)
        if not user:
            return redirect("/auth?next=/dashboard")
        total_lessons = conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
        completed_lessons = [
            dict(r)
            for r in conn.execute(
                "SELECT l.id, l.slug, l.title, l.xp_reward, up.completed_at FROM user_progress up JOIN lessons l ON l.id = up.lesson_id WHERE up.user_id = ? ORDER BY up.completed_at DESC",
                (user["id"],),
            ).fetchall()
        ]
        total_labs = conn.execute("SELECT COUNT(*) FROM labs").fetchone()[0]
        solved_labs = [
            dict(r)
            for r in conn.execute(
                "SELECT lb.id, lb.title, lb.xp_reward, ls.solved_at FROM lab_submissions ls JOIN labs lb ON lb.id = ls.lab_id WHERE ls.user_id = ? ORDER BY ls.solved_at DESC",
                (user["id"],),
            ).fetchall()
        ]
        notes = [
            dict(r)
            for r in conn.execute(
                "SELECT n.id, n.title, n.body, n.updated_at, l.title AS lesson_title FROM user_notes n LEFT JOIN lessons l ON l.id = n.lesson_id WHERE n.user_id = ? ORDER BY n.updated_at DESC",
                (user["id"],),
            ).fetchall()
        ]
        leaderboard = [
            dict(r)
            for r in conn.execute(
                "SELECT username, full_name, xp FROM users WHERE is_active = 1 ORDER BY xp DESC, id ASC LIMIT 10"
            ).fetchall()
        ]
        pct = int((len(completed_lessons) / total_lessons) * 100) if total_lessons else 0
        return self.render(
            "dashboard.html",
            request,
            conn,
            total_lessons=total_lessons,
            completed_lessons=completed_lessons,
            total_labs=total_labs,
            solved_labs=solved_labs,
            notes=notes,
            leaderboard=leaderboard,
            progress_pct=pct,
        )

    def page_auth(self, request: Request, conn):
        if self.current_user(request, conn):
            return redirect("/dashboard")
        return self.render("auth.html", request, conn, next_url=request.args.get("next", "/dashboard"))

    def page_admin(self, request: Request, conn):
        user = self.current_user(request, conn)
        if not user:
            return redirect("/auth?next=/admin")
        if user["role"] != "admin":
            return self.render("error.html", request, conn, status=403, code=403, message="تە دەستهەلاتا ئەدمین نینە.")
        return self.render("admin.html", request, conn)

    def page_contact(self, request: Request, conn):
        return self.render("contact.html", request, conn)

    # ---------- Public, AI & Auth APIs ----------
    def api_health(self, request: Request, conn):
        db_ok = conn.execute("SELECT 1").fetchone()[0] == 1
        return self.json_resp({
            "status": "ok" if db_ok else "error",
            "brand": "OMAR IT Cyber Academy",
            "database": "connected" if db_ok else "error",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def api_ai_status(self, request: Request, conn):
        st = get_ai_settings(conn)
        # Never expose provider name, model string, or API key publicly
        return self.json_resp({
            "assistant": "OMAR IT AI",
            "enabled": st["ai_enabled"],
            "daily_limit": st["ai_daily_limit"],
        })

    def api_ai_chat(self, request: Request, conn):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        question = data.get("question") or ""
        lesson_id = data.get("lesson_id")
        try:
            lesson_id = int(lesson_id) if lesson_id not in (None, "", 0, "0") else None
        except (TypeError, ValueError):
            lesson_id = None

        res = ask_omar_it_ai(conn, user["id"], question, lesson_id=lesson_id)
        status = res.pop("status", 200)
        return self.json_resp(res, status=status)

    def api_ai_history(self, request: Request, conn):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, lesson_id, question, answer, created_at FROM ai_chat_logs WHERE user_id = ? ORDER BY id DESC LIMIT 20",
                (user["id"],),
            ).fetchall()
        ]
        return self.json_resp({"assistant": "OMAR IT AI", "history": rows})

    def api_register(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        username = (data.get("username") or "").strip()
        full_name = (data.get("full_name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        if not USERNAME_RE.match(username):
            return self.json_resp({"error": "ناڤێ بکارهێنەری پێدڤییە ٣-٣٢ پیتێن ئینگلیزی/ژمارە بیت."}, 400)
        if len(full_name) < 2 or len(full_name) > 80:
            return self.json_resp({"error": "ناڤێ تەمام پێدڤییە ژ ٢ پیتان پتر بیت."}, 400)
        if not EMAIL_RE.match(email):
            return self.json_resp({"error": "ئیمەیل نەدروستە."}, 400)
        if len(password) < 8:
            return self.json_resp({"error": "پاسۆرد پێدڤییە کێمتر نەبیت ژ ٨ پیتان."}, 400)

        dup = conn.execute(
            "SELECT id FROM users WHERE lower(username) = lower(?) OR lower(email) = lower(?)",
            (username, email),
        ).fetchone()
        if dup:
            return self.json_resp({"error": "ئەڤ ناڤێ بکارهێنەری یان ئیمەیلە بەری نوکە تۆمارکریە."}, 409)

        now = datetime.now(timezone.utc).isoformat()
        cur = conn.execute(
            "INSERT INTO users (username, full_name, email, password_hash, role, xp, is_active, created_at) VALUES (?, ?, ?, ?, 'student', 0, 1, ?)",
            (username, full_name, email, hash_password(password), now),
        )
        conn.commit()
        uid = cur.lastrowid
        token, _ = create_session(conn, uid)
        resp = self.json_resp(
            {"message": "ئەکاونتێ تە ب سەرکەفتی هاتە دروستکرن!", "user": {"id": uid, "username": username, "full_name": full_name, "email": email, "role": "student", "xp": 0}},
            201,
        )
        resp.set_cookie(Config.SESSION_COOKIE_NAME, token, httponly=True, secure=Config.COOKIE_SECURE, samesite="Lax", max_age=Config.SESSION_LIFETIME_DAYS * 86400, path="/")
        return resp

    def api_login(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        identifier = (data.get("identifier") or data.get("email") or "").strip()
        password = data.get("password") or ""
        if not identifier or not password:
            return self.json_resp({"error": "ئیمەیل/ناڤێ بکارهێنەری و پاسۆردێ بنڤیسە."}, 400)

        row = conn.execute(
            "SELECT * FROM users WHERE lower(email) = lower(?) OR lower(username) = lower(?)",
            (identifier, identifier),
        ).fetchone()
        if not row or not verify_password(row["password_hash"], password):
            return self.json_resp({"error": "ئیمەیل یان پاسۆرد نەدروستە."}, 401)
        if not row["is_active"]:
            return self.json_resp({"error": "ئەڤ ئەکاونتە هاتییە ڕاگرتن."}, 403)

        token, _ = create_session(conn, row["id"])
        resp = self.json_resp({
            "message": "ب خێر هاتی! چوونەژوور ب سەرکەفتی بوو.",
            "user": {"id": row["id"], "username": row["username"], "full_name": row["full_name"], "email": row["email"], "role": row["role"], "xp": row["xp"]},
        })
        resp.set_cookie(Config.SESSION_COOKIE_NAME, token, httponly=True, secure=Config.COOKIE_SECURE, samesite="Lax", max_age=Config.SESSION_LIFETIME_DAYS * 86400, path="/")
        return resp

    def api_logout(self, request: Request, conn):
        destroy_session(conn, request.cookies.get(Config.SESSION_COOKIE_NAME))
        resp = self.json_resp({"message": "تۆ ب سەرکەفتی دەرکەفتی."})
        resp.delete_cookie(Config.SESSION_COOKIE_NAME, path="/")
        return resp

    def api_me(self, request: Request, conn):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        return self.json_resp({"user": user, "rank": compute_rank(user["xp"])})

    def api_profile_update(self, request: Request, conn):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        full_name = (data.get("full_name") or user["full_name"]).strip()
        if len(full_name) < 2 or len(full_name) > 80:
            return self.json_resp({"error": "ناڤێ تەمام نەدروستە."}, 400)
        new_pw = data.get("new_password") or ""
        cur_pw = data.get("current_password") or ""
        if new_pw:
            if len(new_pw) < 8:
                return self.json_resp({"error": "پاسۆردێ نوی پێدڤییە کێمتر نەبیت ژ ٨ پیتان."}, 400)
            row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
            if not verify_password(row["password_hash"], cur_pw):
                return self.json_resp({"error": "پاسۆردێ نوکە نەدروستە."}, 400)
            conn.execute("UPDATE users SET full_name = ?, password_hash = ? WHERE id = ?", (full_name, hash_password(new_pw), user["id"]))
        else:
            conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (full_name, user["id"]))
        conn.commit()
        return self.json_resp({"message": "پرۆفایل ب سەرکەفتی هاتە نویکرن."})

    # ---------- Courses, Lessons, Notes, Projects ----------
    def api_courses(self, request: Request, conn):
        rows = [dict(r) for r in conn.execute("SELECT * FROM courses ORDER BY sort_order ASC, id ASC").fetchall()]
        return self.json_resp({"courses": rows})

    def api_lesson_detail(self, request: Request, conn, slug: str):
        row = conn.execute("SELECT * FROM lessons WHERE slug = ?", (slug,)).fetchone()
        if not row:
            return self.json_resp({"error": "وانە نەهاتە دیتن."}, 404)
        return self.json_resp({"lesson": dict(row)})

    def api_lesson_toggle(self, request: Request, conn, lesson_id: int):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        lesson = conn.execute("SELECT id, xp_reward FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
        if not lesson:
            return self.json_resp({"error": "وانە نەهاتە دیتن."}, 404)
        exists = conn.execute("SELECT 1 FROM user_progress WHERE user_id = ? AND lesson_id = ?", (user["id"], lesson_id)).fetchone()
        if exists:
            conn.execute("DELETE FROM user_progress WHERE user_id = ? AND lesson_id = ?", (user["id"], lesson_id))
            conn.execute("UPDATE users SET xp = MAX(0, xp - ?) WHERE id = ?", (lesson["xp_reward"], user["id"]))
            completed, msg = False, "تەمامکرنا وانێ هاتە لادان."
        else:
            conn.execute("INSERT INTO user_progress (user_id, lesson_id, completed_at) VALUES (?, ?, ?)", (user["id"], lesson_id, datetime.now(timezone.utc).isoformat()))
            conn.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (lesson["xp_reward"], user["id"]))
            completed, msg = True, f"ئافەرین! +{lesson['xp_reward']} XP وەرگرت!"
        conn.commit()
        xp = conn.execute("SELECT xp FROM users WHERE id = ?", (user["id"],)).fetchone()["xp"]
        return self.json_resp({"completed": completed, "xp": xp, "message": msg})

    def api_notes_collection(self, request: Request, conn):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        if request.method == "GET":
            rows = [dict(r) for r in conn.execute("SELECT id, lesson_id, title, body, updated_at FROM user_notes WHERE user_id = ? ORDER BY updated_at DESC", (user["id"],)).fetchall()]
            return self.json_resp({"notes": rows})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        title = (data.get("title") or "").strip()
        body = (data.get("body") or "").strip()
        lesson_id = data.get("lesson_id")
        if not title or not body:
            return self.json_resp({"error": "سەردێڕ و ناڤەرۆک پێدڤینە."}, 400)
        now = datetime.now(timezone.utc).isoformat()
        cur = conn.execute("INSERT INTO user_notes (user_id, lesson_id, title, body, updated_at) VALUES (?, ?, ?, ?, ?)", (user["id"], lesson_id, title[:150], body[:4000], now))
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "title": title, "body": body, "updated_at": now, "message": "تێبینی هاتە هەڵگرتن."}, 201)

    def api_note_item(self, request: Request, conn, note_id: int):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        note = conn.execute("SELECT * FROM user_notes WHERE id = ? AND user_id = ?", (note_id, user["id"])).fetchone()
        if not note:
            return self.json_resp({"error": "تێبینی نەهاتە دیتن یان تە دەستهەلات ل سەر نینە."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM user_notes WHERE id = ? AND user_id = ?", (note_id, user["id"]))
            conn.commit()
            return self.json_resp({"message": "تێبینی هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        title = (data.get("title") or note["title"]).strip()
        body = (data.get("body") or note["body"]).strip()
        if not title or not body:
            return self.json_resp({"error": "سەردێڕ و ناڤەرۆک نابیت ڤالا بن."}, 400)
        conn.execute("UPDATE user_notes SET title = ?, body = ?, updated_at = ? WHERE id = ? AND user_id = ?", (title[:150], body[:4000], datetime.now(timezone.utc).isoformat(), note_id, user["id"]))
        conn.commit()
        return self.json_resp({"message": "تێبینی هاتە گوهۆڕین."})

    def api_projects_list(self, request: Request, conn):
        rows = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id ASC").fetchall()]
        return self.json_resp({"projects": rows})

    def api_project_submit(self, request: Request, conn, project_id: int):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        proj = conn.execute("SELECT id, xp_reward FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not proj:
            return self.json_resp({"error": "پرۆژە نەهاتە دیتن."}, 404)
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        url = (data.get("submission_url") or "").strip()
        notes = (data.get("notes") or "").strip()
        if len(notes) < 10:
            return self.json_resp({"error": "کورتەیا ئەنجامێ پرۆژەی پێدڤییە ژ ١٠ پیتان پتر بیت."}, 400)
        already = conn.execute("SELECT 1 FROM project_submissions WHERE user_id = ? AND project_id = ?", (user["id"], project_id)).fetchone()
        now = datetime.now(timezone.utc).isoformat()
        cur = conn.execute(
            "INSERT INTO project_submissions (user_id, project_id, submission_url, notes, status, submitted_at) VALUES (?, ?, ?, ?, 'submitted', ?)",
            (user["id"], project_id, url[:300], notes[:3000], now),
        )
        if not already:
            conn.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (proj["xp_reward"], user["id"]))
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "پرۆژێ تە ب سەرکەفتی هاتە ناردن و XP هاتە تۆمارکرن!"}, 201)

    # ---------- Labs, Quizzes, Contact ----------
    def api_labs(self, request: Request, conn):
        rows = [dict(r) for r in conn.execute("SELECT id, slug, title, category, difficulty, lab_type, scenario, hints, xp_reward FROM labs ORDER BY id ASC").fetchall()]
        return self.json_resp({"labs": rows})

    def api_lab_terminal(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        return self.json_resp(execute_terminal_command(data.get("command", ""), data.get("cwd", "/home/student")))

    def api_lab_sqli(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        return self.json_resp(run_sqli_sandbox(str(data.get("username") or ""), str(data.get("password") or ""), "secure" if data.get("mode") == "secure" else "vulnerable"))

    def api_lab_soc_logs(self, request: Request, conn):
        return self.json_resp({"logs": get_soc_logs(request.args.get("q", ""), request.args.get("level", ""))})

    def api_lab_soc_verify(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        return self.json_resp(verify_soc_investigation(data.get("attacker_ip", ""), data.get("attack_type", "")))

    def api_lab_tools(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        res = run_security_tool(data.get("tool", ""), data)
        return self.json_resp(res, status=400 if "error" in res else 200)

    def api_lab_flag(self, request: Request, conn, lab_id: int):
        user, err = self.require_auth(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        flag = (data.get("flag") or "").strip()
        lab = conn.execute("SELECT id, flag_hash, xp_reward FROM labs WHERE id = ?", (lab_id,)).fetchone()
        if not lab:
            return self.json_resp({"error": "تاقیگەهـ نەهاتە دیتن."}, 404)
        if hash_flag(flag) != lab["flag_hash"]:
            return self.json_resp({"correct": False, "error": "Flag نەدروستە! دیسان تاقی بکە."}, 400)
        already = conn.execute("SELECT 1 FROM lab_submissions WHERE user_id = ? AND lab_id = ?", (user["id"], lab_id)).fetchone()
        if already:
            return self.json_resp({"correct": True, "already_solved": True, "message": "Flag دروستە (بەری نوکە چارەسەر کریە)."})
        conn.execute("INSERT INTO lab_submissions (user_id, lab_id, solved_at) VALUES (?, ?, ?)", (user["id"], lab_id, datetime.now(timezone.utc).isoformat()))
        conn.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (lab["xp_reward"], user["id"]))
        conn.commit()
        xp = conn.execute("SELECT xp FROM users WHERE id = ?", (user["id"],)).fetchone()["xp"]
        return self.json_resp({"correct": True, "already_solved": False, "xp": xp, "message": f"پیرۆزە! +{lab['xp_reward']} XP وەرگرت!"})

    def api_quiz_get(self, request: Request, conn, course_id: int):
        course = conn.execute("SELECT id, title FROM courses WHERE id = ?", (course_id,)).fetchone()
        if not course:
            return self.json_resp({"error": "کۆرس نەهاتە دیتن."}, 404)
        qs = [dict(r) for r in conn.execute("SELECT id, question, option_a, option_b, option_c, option_d FROM quiz_questions WHERE course_id = ? ORDER BY id ASC", (course_id,)).fetchall()]
        return self.json_resp({"course": dict(course), "questions": qs})

    def api_quiz_submit(self, request: Request, conn, course_id: int):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        answers = data.get("answers") or {}
        qs = conn.execute("SELECT id, correct_option, explanation FROM quiz_questions WHERE course_id = ? ORDER BY id ASC", (course_id,)).fetchall()
        if not qs:
            return self.json_resp({"error": "پرسیار نەهاتنە دیتن."}, 404)
        score, details = 0, []
        for q in qs:
            chosen = str(answers.get(str(q["id"]), "")).lower()
            ok = chosen == q["correct_option"]
            if ok:
                score += 1
            details.append({"id": q["id"], "chosen": chosen, "correct": q["correct_option"], "is_correct": ok, "explanation": q["explanation"]})
        total = len(qs)
        pct = int((score / total) * 100)
        user = self.current_user(request, conn)
        saved = False
        if user:
            conn.execute("INSERT INTO quiz_attempts (user_id, course_id, score, total, percentage, attempted_at) VALUES (?, ?, ?, ?, ?, ?)", (user["id"], course_id, score, total, pct, datetime.now(timezone.utc).isoformat()))
            if pct >= 60:
                conn.execute("UPDATE users SET xp = xp + ? WHERE id = ?", (score * 10, user["id"]))
            conn.commit()
            saved = True
        return self.json_resp({"score": score, "total": total, "percentage": pct, "passed": pct >= 60, "saved": saved, "details": details})

    def api_contact(self, request: Request, conn):
        data, err = self.parse_json(request)
        if err:
            return self.json_resp({"error": err}, 400)
        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        subject = (data.get("subject") or "").strip()
        message = (data.get("message") or "").strip()
        if len(name) < 2 or not EMAIL_RE.match(email) or len(subject) < 3 or len(message) < 10:
            return self.json_resp({"error": "تکایە هەمی خانەیان ب دروستی پڕ بکە."}, 400)
        cur = conn.execute(
            "INSERT INTO contact_messages (name, email, subject, message, status, created_at) VALUES (?, ?, ?, ?, 'new', ?)",
            (name[:100], email[:120], subject[:150], message[:3000], datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "پەیاما تە گەهشتە تیمێ OMAR IT!"}, 201)

    # ---------- Admin Full Control APIs ----------
    def api_admin_overview(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        media_files = sorted(
            f for f in os.listdir(self.upload_folder)
            if os.path.isfile(os.path.join(self.upload_folder, f))
        )
        return self.json_resp({
            "stats": {
                "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "courses": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
                "lessons": conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0],
                "labs": conn.execute("SELECT COUNT(*) FROM labs").fetchone()[0],
                "projects": conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
                "ai_chats": conn.execute("SELECT COUNT(*) FROM ai_chat_logs").fetchone()[0],
                "messages_new": conn.execute("SELECT COUNT(*) FROM contact_messages WHERE status = 'new'").fetchone()[0],
            },
            "ai_settings": get_ai_settings(conn),
            "site_settings": self.site_settings(conn),
            "courses": [dict(r) for r in conn.execute("SELECT * FROM courses ORDER BY sort_order ASC, id ASC").fetchall()],
            "lessons": [dict(r) for r in conn.execute("SELECT l.*, c.title AS course_title FROM lessons l JOIN courses c ON c.id = l.course_id ORDER BY l.course_id, l.sort_order").fetchall()],
            "labs": [dict(r) for r in conn.execute("SELECT id, slug, title, category, difficulty, lab_type, scenario, hints, xp_reward FROM labs ORDER BY id ASC").fetchall()],
            "quizzes": [dict(r) for r in conn.execute("SELECT q.*, c.title AS course_title FROM quiz_questions q JOIN courses c ON c.id = q.course_id ORDER BY q.id DESC").fetchall()],
            "projects": [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id ASC").fetchall()],
            "pricing": [dict(r) for r in conn.execute("SELECT * FROM pricing_plans ORDER BY sort_order ASC, id ASC").fetchall()],
            "announcements": [dict(r) for r in conn.execute("SELECT * FROM announcements ORDER BY id DESC").fetchall()],
            "media": [{"filename": fn, "url": f"/static/uploads/{fn}"} for fn in media_files],
            "ai_logs": [dict(r) for r in conn.execute("SELECT a.id, u.username, a.question, a.mode, a.created_at FROM ai_chat_logs a JOIN users u ON u.id = a.user_id ORDER BY a.id DESC LIMIT 20").fetchall()],
            "users": [dict(r) for r in conn.execute("SELECT id, username, full_name, email, role, xp, is_active, created_at FROM users ORDER BY id ASC").fetchall()],
            "messages": [dict(r) for r in conn.execute("SELECT * FROM contact_messages ORDER BY created_at DESC").fetchall()],
        })

    def api_admin_courses_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        title = (data.get("title") or "").strip()
        desc = (data.get("description") or "").strip()
        level = (data.get("level") or "ئاستێ نوی").strip()
        track = (data.get("track") or "foundations").strip()
        image_url = (data.get("image_url") or "/static/images/track-foundations.svg").strip()
        price_iqd = int(data.get("price_iqd") or 0)
        slug = slugify(data.get("slug") or title)
        if not title or not desc or track not in ("foundations", "defensive", "offensive", "professional"):
            return self.json_resp({"error": "زانیاریێن کۆرسی کێمن یان نەدروستن."}, 400)
        try:
            cur = conn.execute(
                "INSERT INTO courses (slug, title, description, level, track, image_url, price_iqd, sort_order, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 10, ?)",
                (slug, title, desc, level, track, image_url, price_iqd, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
        except Exception as e:
            return self.json_resp({"error": f"شاشی د زێدەکرنا کۆرسی دا: {e}"}, 409)
        return self.json_resp({"id": cur.lastrowid, "slug": slug, "message": "کۆرس هاتە زێدەکرن."}, 201)

    def api_admin_courses_item(self, request: Request, conn, cid: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        row = conn.execute("SELECT * FROM courses WHERE id = ?", (cid,)).fetchone()
        if not row:
            return self.json_resp({"error": "کۆرس نەهاتە دیتن."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM courses WHERE id = ?", (cid,))
            conn.commit()
            return self.json_resp({"message": "کۆرس هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        conn.execute(
            "UPDATE courses SET title = ?, description = ?, level = ?, track = ?, image_url = ?, price_iqd = ? WHERE id = ?",
            (
                (data.get("title") or row["title"]).strip(),
                (data.get("description") or row["description"]).strip(),
                (data.get("level") or row["level"]).strip(),
                (data.get("track") or row["track"]).strip(),
                (data.get("image_url") or row["image_url"]).strip(),
                int(data.get("price_iqd") if "price_iqd" in data else row["price_iqd"]),
                cid,
            ),
        )
        conn.commit()
        return self.json_resp({"message": "کۆرس هاتە گوهۆڕین."})

    def api_admin_lessons_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        course_id = int(data.get("course_id") or 0)
        title = (data.get("title") or "").strip()
        summary = (data.get("summary") or title).strip()
        content_html = (data.get("content_html") or "").strip()
        commands_text = (data.get("commands_text") or "").strip()
        diagram_url = (data.get("diagram_url") or "").strip()
        xp_reward = int(data.get("xp_reward") or 30)
        slug = slugify(data.get("slug") or title)
        if not course_id or not title or not content_html:
            return self.json_resp({"error": "کۆرس، ناڤونیشان و ناڤەرۆک پێدڤینە."}, 400)
        try:
            cur = conn.execute(
                "INSERT INTO lessons (course_id, slug, title, summary, content_html, commands_text, diagram_url, duration_min, xp_reward, sort_order, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 20, ?, 99, ?)",
                (course_id, slug, title, summary, content_html, commands_text, diagram_url, xp_reward, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
        except Exception as e:
            return self.json_resp({"error": f"شاشی د زێدەکرنا وانێ دا: {e}"}, 409)
        return self.json_resp({"id": cur.lastrowid, "slug": slug, "message": "وانە هاتە زێدەکرن."}, 201)

    def api_admin_lessons_item(self, request: Request, conn, lid: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lid,)).fetchone()
        if not row:
            return self.json_resp({"error": "وانە نەهاتە دیتن."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM lessons WHERE id = ?", (lid,))
            conn.commit()
            return self.json_resp({"message": "وانە هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        conn.execute(
            "UPDATE lessons SET title = ?, summary = ?, content_html = ?, commands_text = ?, diagram_url = ?, xp_reward = ? WHERE id = ?",
            (
                (data.get("title") or row["title"]).strip(),
                (data.get("summary") or row["summary"]).strip(),
                (data.get("content_html") or row["content_html"]).strip(),
                (data.get("commands_text") if "commands_text" in data else row["commands_text"]).strip(),
                (data.get("diagram_url") if "diagram_url" in data else row["diagram_url"]).strip(),
                int(data.get("xp_reward") or row["xp_reward"]),
                lid,
            ),
        )
        conn.commit()
        return self.json_resp({"message": "وانە هاتە گوهۆڕین."})

    def api_admin_labs_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        title = (data.get("title") or "").strip()
        scenario = (data.get("scenario") or "").strip()
        flag_plain = (data.get("flag") or "").strip()
        if not title or not scenario or not flag_plain:
            return self.json_resp({"error": "ناڤ، سیناریۆ و Flag پێدڤینە."}, 400)
        slug = slugify(data.get("slug") or title)
        cur = conn.execute(
            "INSERT INTO labs (slug, title, category, difficulty, lab_type, scenario, hints, flag_hash, xp_reward, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (slug, title, data.get("category", "defensive"), data.get("difficulty", "beginner"), data.get("lab_type", "terminal"), scenario, (data.get("hints") or "").strip(), hash_flag(flag_plain), int(data.get("xp_reward") or 60), datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "تاقیگەهـ هاتە زێدەکرن."}, 201)

    def api_admin_labs_item(self, request: Request, conn, lab_id: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        row = conn.execute("SELECT * FROM labs WHERE id = ?", (lab_id,)).fetchone()
        if not row:
            return self.json_resp({"error": "تاقیگەهـ نەهاتە دیتن."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM labs WHERE id = ?", (lab_id,))
            conn.commit()
            return self.json_resp({"message": "تاقیگەهـ هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        fhash = hash_flag(data["flag"]) if data.get("flag") else row["flag_hash"]
        conn.execute(
            "UPDATE labs SET title = ?, scenario = ?, hints = ?, flag_hash = ?, xp_reward = ? WHERE id = ?",
            ((data.get("title") or row["title"]).strip(), (data.get("scenario") or row["scenario"]).strip(), (data.get("hints") or row["hints"]).strip(), fhash, int(data.get("xp_reward") or row["xp_reward"]), lab_id),
        )
        conn.commit()
        return self.json_resp({"message": "تاقیگەهـ هاتە گوهۆڕین."})

    def api_admin_quizzes_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        corr = (data.get("correct_option") or "").strip().lower()
        if corr not in ("a", "b", "c", "d") or not data.get("question"):
            return self.json_resp({"error": "پرسیار و بەرسڤا دروست پێدڤینە."}, 400)
        cur = conn.execute(
            "INSERT INTO quiz_questions (course_id, question, option_a, option_b, option_c, option_d, correct_option, explanation) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (int(data["course_id"]), data["question"].strip(), data["option_a"].strip(), data["option_b"].strip(), data["option_c"].strip(), data["option_d"].strip(), corr, (data.get("explanation") or "").strip()),
        )
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "پرسیار هاتە زێدەکرن."}, 201)

    def api_admin_quizzes_delete(self, request: Request, conn, qid: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        conn.execute("DELETE FROM quiz_questions WHERE id = ?", (qid,))
        conn.commit()
        return self.json_resp({"message": "پرسیار هاتە ژێبرن."})

    def api_admin_projects_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        title = (data.get("title") or "").strip()
        desc = (data.get("description") or "").strip()
        if not title or not desc:
            return self.json_resp({"error": "ناڤ و وەسفا پرۆژەی پێدڤینە."}, 400)
        cur = conn.execute(
            "INSERT INTO projects (slug, title, difficulty, track, description, steps_text, deliverable, xp_reward, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (slugify(title), title, data.get("difficulty", "beginner"), data.get("track", "foundations"), desc, (data.get("steps_text") or "").strip(), (data.get("deliverable") or "").strip(), int(data.get("xp_reward") or 100), datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "پرۆژە هاتە زێدەکرن."}, 201)

    def api_admin_projects_delete(self, request: Request, conn, pid: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        conn.execute("DELETE FROM projects WHERE id = ?", (pid,))
        conn.commit()
        return self.json_resp({"message": "پرۆژە هاتە ژێبرن."})

    def api_admin_pricing_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        name = (data.get("name") or "").strip()
        if not name:
            return self.json_resp({"error": "ناڤێ پلانێ پێدڤییە."}, 400)
        cur = conn.execute(
            "INSERT INTO pricing_plans (name, price_iqd, billing_cycle, badge, features_text, is_featured, is_active, sort_order) VALUES (?, ?, ?, ?, ?, ?, 1, 10)",
            (name, int(data.get("price_iqd") or 0), (data.get("billing_cycle") or "هەیڤانە").strip(), (data.get("badge") or "").strip(), (data.get("features_text") or "").strip(), 1 if data.get("is_featured") else 0),
        )
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "پلانا بهایی هاتە زێدەکرن."}, 201)

    def api_admin_pricing_item(self, request: Request, conn, plan_id: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        row = conn.execute("SELECT * FROM pricing_plans WHERE id = ?", (plan_id,)).fetchone()
        if not row:
            return self.json_resp({"error": "پلان نەهاتە دیتن."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM pricing_plans WHERE id = ?", (plan_id,))
            conn.commit()
            return self.json_resp({"message": "پلان هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        conn.execute(
            "UPDATE pricing_plans SET name = ?, price_iqd = ?, billing_cycle = ?, features_text = ?, is_active = ? WHERE id = ?",
            (
                (data.get("name") or row["name"]).strip(),
                int(data.get("price_iqd") if "price_iqd" in data else row["price_iqd"]),
                (data.get("billing_cycle") or row["billing_cycle"]).strip(),
                (data.get("features_text") if "features_text" in data else row["features_text"]).strip(),
                1 if data.get("is_active", bool(row["is_active"])) else 0,
                plan_id,
            ),
        )
        conn.commit()
        return self.json_resp({"message": "پلان هاتە گوهۆڕین."})

    def api_admin_announcements_create(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        title = (data.get("title") or "").strip()
        body = (data.get("body") or "").strip()
        if not title or not body:
            return self.json_resp({"error": "سەردێڕ و ناڤەرۆکا ڕاگەهاندنێ پێدڤینە."}, 400)
        cur = conn.execute(
            "INSERT INTO announcements (title, body, link_url, is_active, created_at) VALUES (?, ?, ?, 1, ?)",
            (title, body, (data.get("link_url") or "/courses").strip(), datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return self.json_resp({"id": cur.lastrowid, "message": "ڕاگەهاندن هاتە زێدەکرن."}, 201)

    def api_admin_announcements_item(self, request: Request, conn, aid: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (aid,)).fetchone()
        if not row:
            return self.json_resp({"error": "ڕاگەهاندن نەهاتە دیتن."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM announcements WHERE id = ?", (aid,))
            conn.commit()
            return self.json_resp({"message": "ڕاگەهاندن هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        conn.execute("UPDATE announcements SET is_active = ? WHERE id = ?", (1 if data.get("is_active") else 0, aid))
        conn.commit()
        return self.json_resp({"message": "ڕەوشا ڕاگەهاندنێ هاتە گوهۆڕین."})

    def api_admin_settings_update(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        allowed_keys = {
            "site_title", "site_tagline", "contact_location", "contact_email",
            "ai_enabled", "ai_model", "ai_system_prompt", "ai_daily_limit",
        }
        now = datetime.now(timezone.utc).isoformat()
        for k, v in data.items():
            if k not in allowed_keys:
                continue
            val_str = "true" if (k == "ai_enabled" and str(v).lower() in ("true", "1", "yes")) else ("false" if k == "ai_enabled" else str(v).strip())
            conn.execute(
                "INSERT INTO site_settings (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (k, val_str, now),
            )
        conn.commit()
        return self.json_resp({"message": "ڕێکخستنێن مالپەڕی و OMAR IT AI هاتنە هەڵگرتن."})

    def api_admin_media_collection(self, request: Request, conn):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        if request.method == "GET":
            files = sorted(f for f in os.listdir(self.upload_folder) if os.path.isfile(os.path.join(self.upload_folder, f)))
            return self.json_resp({"media": [{"filename": fn, "url": f"/static/uploads/{fn}"} for fn in files]})

        upload = request.files.get("file")
        if not upload or not upload.filename:
            return self.json_resp({"error": "چو فایل نەهاتییە هەڵبژارتن."}, 400)
        safe = secure_filename(upload.filename)
        ext = os.path.splitext(safe)[1].lower()
        if ext not in ALLOWED_IMAGE_EXTS:
            return self.json_resp({"error": "بتنێ وێنێن PNG, JPG, WEBP, GIF, SVG ڕێپێداینە."}, 400)
        raw = upload.read(Config.MAX_UPLOAD_BYTES + 1)
        if len(raw) > Config.MAX_UPLOAD_BYTES:
            return self.json_resp({"error": "قەبارێ وێنەی ژ ٥ مێگابایت پترە."}, 400)
        final_name = f"{secrets.token_hex(4)}_{safe}"
        with open(os.path.join(self.upload_folder, final_name), "wb") as out:
            out.write(raw)
        return self.json_resp({"filename": final_name, "url": f"/static/uploads/{final_name}", "message": "وێنە ب سەرکەفتی هاتە بارکرن!"}, 201)

    def api_admin_media_delete(self, request: Request, conn, filename: str):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        safe = os.path.basename(filename)
        target = os.path.join(self.upload_folder, safe)
        if not os.path.isfile(target):
            return self.json_resp({"error": "وێنە نەهاتە دیتن."}, 404)
        os.remove(target)
        return self.json_resp({"message": "وێنە هاتە ژێبرن."})

    def api_admin_users_item(self, request: Request, conn, uid: int):
        admin_user, err = self.require_admin(request, conn)
        if err:
            return err
        if uid == admin_user["id"]:
            return self.json_resp({"error": "نەشێی ئەکاونتێ خۆ یێ ئەدمین ڕابگری یان ژێببەی."}, 400)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        if not row:
            return self.json_resp({"error": "بکارهێنەر نەهاتە دیتن."}, 404)
        if request.method == "DELETE":
            conn.execute("DELETE FROM users WHERE id = ?", (uid,))
            conn.commit()
            return self.json_resp({"message": "بکارهێنەر هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        role = data.get("role", row["role"])
        is_active = 1 if data.get("is_active", bool(row["is_active"])) else 0
        if role not in ("student", "admin"):
            return self.json_resp({"error": "ڕۆڵ نەدروستە."}, 400)
        conn.execute("UPDATE users SET role = ?, is_active = ? WHERE id = ?", (role, is_active, uid))
        conn.commit()
        return self.json_resp({"message": "زانیاریێن بکارهێنەری هاتنە گوهۆڕین."})

    def api_admin_messages_item(self, request: Request, conn, mid: int):
        _, err = self.require_admin(request, conn)
        if err:
            return err
        if request.method == "DELETE":
            conn.execute("DELETE FROM contact_messages WHERE id = ?", (mid,))
            conn.commit()
            return self.json_resp({"message": "پەیام هاتە ژێبرن."})
        data, perr = self.parse_json(request)
        if perr:
            return self.json_resp({"error": perr}, 400)
        status = data.get("status", "read")
        if status not in ("new", "read", "resolved"):
            return self.json_resp({"error": "ڕەوش نەدروستە."}, 400)
        conn.execute("UPDATE contact_messages SET status = ? WHERE id = ?", (status, mid))
        conn.commit()
        return self.json_resp({"message": "ڕەوشا پەیامێ هاتە گوهۆڕین."})

    # ---------- WSGI Dispatcher ----------
    def dispatch(self, request: Request) -> Response:
        conn = self.conn()
        try:
            adapter = self.url_map.bind_to_environ(request.environ)
            try:
                endpoint, values = adapter.match()
                resp = getattr(self, endpoint)(request, conn, **values)
            except NotFound:
                if request.path.startswith("/api/"):
                    resp = self.json_resp({"error": "Endpoint نەهاتە دیتن (404)."}, 404)
                else:
                    resp = self.render("error.html", request, conn, status=404, code=404, message="ئەڤ پەڕە نەهاتە دیتن (404).")
            except HTTPException as exc:
                if request.path.startswith("/api/"):
                    resp = self.json_resp({"error": exc.description}, exc.code or 400)
                else:
                    resp = self.render("error.html", request, conn, status=exc.code or 400, code=exc.code or 400, message=exc.description)
            except Exception as exc:
                if request.path.startswith("/api/"):
                    resp = self.json_resp({"error": f"شاشییەکا ناڤخۆیی: {exc}"}, 500)
                else:
                    resp = self.render("error.html", request, conn, status=500, code=500, message="شاشییەکا ناڤخۆیی د سێرڤەری دا ڕویدا.")
            return self.add_security_headers(resp)
        finally:
            conn.close()

    def __call__(self, environ, start_response):
        response = self.dispatch(Request(environ))
        return response(environ, start_response)


def create_app(db_path: str = None, upload_folder: str = None):
    core = OmarITApp(db_path=db_path, upload_folder=upload_folder)
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    mounts = {"/static": static_dir}
    if upload_folder:
        mounts["/static/uploads"] = upload_folder
    return SharedDataMiddleware(core, mounts)


if __name__ == "__main__":
    application = create_app()
    print(f"OMAR IT Cyber Academy running at http://{Config.HOST}:{Config.PORT}")
    run_simple(Config.HOST, Config.PORT, application, use_debugger=Config.DEBUG, use_reloader=Config.DEBUG)
