"""
Authentication, PBKDF2-SHA256 Password Hashing, and Server-Side SQLite Sessions.
"""
import secrets
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password_hash: str, password: str) -> bool:
    if not password_hash or not password:
        return False
    return check_password_hash(password_hash, password)


def create_session(conn, user_id: int):
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=Config.SESSION_LIFETIME_DAYS)
    conn.execute(
        "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (token, user_id, expires.isoformat(), now.isoformat()),
    )
    conn.commit()
    return token, expires.isoformat()


def get_user_by_session(conn, token: str):
    if not token:
        return None
    row = conn.execute(
        """
        SELECT u.id, u.username, u.full_name, u.email, u.role, u.xp, u.is_active,
               u.created_at, s.expires_at
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    if not row:
        return None
    try:
        exp = datetime.fromisoformat(row["expires_at"])
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
    except ValueError:
        return None
    if not row["is_active"]:
        return None
    return dict(row)


def destroy_session(conn, token: str):
    if not token:
        return
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()


def compute_rank(xp: int) -> dict:
    if xp >= 1200:
        return {"title": "پرۆفێشناڵ (Pro Security Engineer)", "level": 5, "next_xp": 2000}
    if xp >= 700:
        return {"title": "پێنتێستەر (Junior Pentester)", "level": 4, "next_xp": 1200}
    if xp >= 350:
        return {"title": "شڕۆڤەکار (SOC Analyst)", "level": 3, "next_xp": 700}
    if xp >= 120:
        return {"title": "دەستپێک (Cyber Apprentice)", "level": 2, "next_xp": 350}
    return {"title": "ژ بن سفرێ (Zero Starter)", "level": 1, "next_xp": 120}
