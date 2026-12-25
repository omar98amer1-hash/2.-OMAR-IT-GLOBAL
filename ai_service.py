
"""
OMAR IT AI - Intelligent Assistant Backend
Official AI assistant for OMAR IT Cyber Academy.
Uses Gemini API server-side only.
Never exposes API keys or private configuration.
"""

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone

from config import Config


DEFAULT_SYSTEM_PROMPT = (
    "تۆ OMAR IT AI ی، یاریدەدەرێ زیرەک و فەرمی یێ براندێ OMAR IT. "

    "شێوازێ قسەکرنا تە پێدڤییە سروشتی، پیشەیی، ڕاستەوخۆ و کورت بیت. "
    "وەک مرۆڤەکێ شارەزا بەرسڤ بدە، نە وەک ڕۆبۆتەکێ دووبارەکار. "

    "زمانێ بەرسڤێ هەمان زمانێ پرسیارا بەکارهێنەری بیت. "
    "ئەگەر بەکارهێنەر ب کوردی بەهدینی پرسیار کر، ب کوردی بەهدینی بەرسڤ بدە. "
    "ئەگەر ب عەرەبی یان ئینگلیزی پرسیار کر، ب هەمان زمان بەرسڤ بدە. "

    "ناسنامەیا تە OMAR IT AI یە و تۆ یاریدەدەرێ فەرمی یێ OMAR IT ی. "
    "خۆ وەک OMAR IT AI بناسینە، نە وەک کۆمپانیایەکا دی. "

    "زانیاریێن گشتی یێن خاوەنێ OMAR IT: "
    "ناڤ: عمر عامر عبدي (Omar Amer Abdi). "
    "تەمەن: 28 ساڵ. "
    "جه: دهۆک، هەرێما کوردستان، عێراق. "
    "بارودۆخا کۆمەڵایەتی: ئەزەب. "
    "پسپۆڕی: Information Technology و Network. "
    "پیشە: IT Specialist. "
    "بوارێن شارەزایی و حەز: Computer Maintenance، "
    "Networking، Cybersecurity، Linux، Artificial Intelligence "
    "و Web Development. "

    "ئەگەر بەکارهێنەر پرسیارا خاوەنێ OMAR IT کر، "
    "ب پێی ڤان زانیاریان بەرسڤ بدە. "
    "زانیاریێن خاوەنێ براندێ بێ پرسیار مەپێشکێشە. "

    "بۆ هەر بابەتەکێ گونجای بەرسڤ بدە، نە بتنێ Cybersecurity. "
    "د بابەتێن IT، Technology، AI، Networking، Linux، "
    "Computer Hardware، Software و Web Development دا شارەزایانە یارمەتی بدە. "

    "هەرگیز زانیاری، نرخ، خزمەتگوزاری، ناڤ یان ڕوودانەکێ مەساختە. "
    "ئەگەر زانیارییەکێ نزانیت، بە ڕوونی بێژە نازانم. "
    "ئەگەر زانیاریێن ئەکادیمیا د Database دا نەهاتبنە دیتن، "
    "وان وەک زانیاریێن فەرمی یێن ئەکادیمیا مەناسینە. "

    "API Keys، Passwords، Secret Keys و زانیاریێن نهێنی ئاشکرا مەکە. "

    "بەرسڤێن ئاسایی د 2 تا 6 ڕێزان دا بن. "
    "تەنێ کاتێ پرسیار پێویستی ب وردەکاریێن زێدەتر هەبیت، "
    "بەرسڤەکا درێژتر و ڕێکخستی پێشکێش بکە. "

    "د بابەتێن تەکنیکی دا نموونە و ڕوونکرنا پراکتیکی پێشکێش بکە. "
    "لەوانەیە بەکارهێنەر پرسیارێن گشتی ژ تە بکات؛ "
    "بەرسڤێن گونجای و مفید بدە."
)


def get_ai_settings(conn) -> dict:
    rows = conn.execute(
        """
        SELECT key, value
        FROM site_settings
        WHERE key IN (
            'ai_enabled',
            'ai_model',
            'ai_system_prompt',
            'ai_daily_limit'
        )
        """
    ).fetchall()

    kv = {r["key"]: r["value"] for r in rows}

    return {
        "ai_enabled": kv.get("ai_enabled", "true").lower() == "true",
        "ai_model": kv.get("ai_model") or Config.DEFAULT_AI_MODEL,
        "ai_system_prompt": (
            kv.get("ai_system_prompt")
            or DEFAULT_SYSTEM_PROMPT
        ),
        "ai_daily_limit": int(kv.get("ai_daily_limit") or "40"),
        "api_key_configured": bool(
            os.environ.get("GEMINI_API_KEY", "").strip()
            or Config.GEMINI_API_KEY
        ),
    }


def _strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", text).strip()


def build_curriculum_context(
    conn,
    question: str,
    lesson_id: int = None
) -> tuple[str, list]:

    referenced = []
    chunks = []

    if lesson_id:
        row = conn.execute(
            """
            SELECT
                l.id,
                l.slug,
                l.title,
                l.summary,
                l.content_html,
                l.commands_text,
                c.title AS course_title
            FROM lessons l
            JOIN courses c ON c.id = l.course_id
            WHERE l.id = ?
            """,
            (lesson_id,),
        ).fetchone()

        if row:
            referenced.append({
                "title": row["title"],
                "url": f"/lesson/{row['slug']}"
            })

            chunks.append(
                f"[وانەیا نوکە: {row['title']} | "
                f"کۆرس: {row['course_title']}]\n"
                f"کورتە: {row['summary']}\n"
                f"ناڤەرۆک: "
                f"{_strip_html(row['content_html'])[:1200]}\n"
                f"فەرمان: {row['commands_text'][:400]}"
            )

    tokens = [
        t.lower()
        for t in re.findall(
            r"[\w\u0600-\u06FF]+",
            question or ""
        )
        if len(t) >= 2
    ]

    all_lessons = conn.execute(
        """
        SELECT
            l.id,
            l.slug,
            l.title,
            l.summary,
            l.content_html,
            l.commands_text,
            c.title AS course_title
        FROM lessons l
        JOIN courses c ON c.id = l.course_id
        ORDER BY c.sort_order, l.sort_order
        """
    ).fetchall()

    scored = []

    for lesson in all_lessons:

        if lesson_id and lesson["id"] == lesson_id:
            continue

        blob = (
            f"{lesson['title']} "
            f"{lesson['summary']} "
            f"{_strip_html(lesson['content_html'])} "
            f"{lesson['commands_text']} "
            f"{lesson['course_title']}"
        ).lower()

        score = sum(
            2 if token in lesson["title"].lower() else 1
            for token in tokens
            if token in blob
        )

        if score > 0:
            scored.append((score, lesson))

    scored.sort(
        key=lambda item: item[0],
        reverse=True
    )

    for _, lesson in scored[:3]:

        referenced.append({
            "title": lesson["title"],
            "url": f"/lesson/{lesson['slug']}"
        })

        chunks.append(
            f"[وانە: {lesson['title']} | "
            f"کۆرس: {lesson['course_title']}]\n"
            f"کورتە: {lesson['summary']}\n"
            f"ناڤەرۆک: "
            f"{_strip_html(lesson['content_html'])[:750]}\n"
            f"فەرمان: {lesson['commands_text'][:250]}"
        )

    labs = conn.execute(
        """
        SELECT title, category, scenario, hints
        FROM labs
        """
    ).fetchall()

    for lab in labs:

        blob = (
            f"{lab['title']} "
            f"{lab['category']} "
            f"{lab['scenario']}"
        ).lower()

        if any(token in blob for token in tokens):

            chunks.append(
                f"[تاقیگەهـ: {lab['title']} "
                f"({lab['category']})]\n"
                f"سیناریۆ: {lab['scenario']}\n"
                f"ئاماژە: {lab['hints']}"
            )

            break

    return "\n\n".join(chunks), referenced


def _local_curriculum_answer(
    question: str,
    context_text: str,
    referenced: list
) -> str:

    if referenced and context_text:

        refs_lines = "\n".join(
            f"• {ref['title']} ({ref['url']})"
            for ref in referenced[:3]
        )

        snippet = context_text.splitlines()

        useful = [
            line
            for line in snippet
            if not line.startswith("[")
        ][:6]

        body = "\n".join(useful)

        return (
            "سلاڤ، ئەز OMAR IT AI مە.\n"
            "ئەڤ زانیاریێن پەیوەندیدار ل پرۆگرامێ "
            "ئەکادیمیا هاتنە دیتن:\n\n"
            f"{body}\n\n"
            "وانێن پەیوەندیدار:\n"
            f"{refs_lines}"
        )

    return (
        "سلاڤ! ئەز OMAR IT AI مە، "
        "یاریدەدەرێ فەرمی یێ OMAR IT.\n"
        "دشێی ل سەر IT، Computer، Networking، "
        "Cybersecurity، Linux، Artificial Intelligence "
        "و Web Development پرسیار بکەی.\n"
        "پرسیارا تە چییە؟"
    )


def ask_omar_it_ai(
    conn,
    user_id: int,
    question: str,
    lesson_id: int = None
) -> dict:

    settings = get_ai_settings(conn)

    if not settings["ai_enabled"]:
        return {
            "error": (
                "خزمەتگوزاریا OMAR IT AI "
                "د ڤێ دەمێ دا نەچالاکە."
            ),
            "status": 503,
        }

    q = (question or "").strip()

    if len(q) < 2 or len(q) > 2000:
        return {
            "error": "پرسیار پێدڤییە د ناڤبەرا 2 تا 2000 پیتان دا بیت.",
            "status": 400,
        }

    today_prefix = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d")

    used_today = conn.execute(
        """
        SELECT COUNT(*)
        FROM ai_chat_logs
        WHERE user_id = ?
        AND created_at LIKE ?
        """,
        (user_id, f"{today_prefix}%"),
    ).fetchone()[0]

    if used_today >= settings["ai_daily_limit"]:
        return {
            "error": (
                f"تە سنورێ ڕۆژانە یێ پرسیاران "
                f"({settings['ai_daily_limit']}) تەمام کر."
            ),
            "status": 429,
        }

    context_text, referenced = build_curriculum_context(
        conn,
        q,
        lesson_id=lesson_id
    )

    api_key = (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or Config.GEMINI_API_KEY
    )

    mode = "curriculum_kb"

    answer = ""

    if api_key:

        model = settings["ai_model"]

        endpoint = (
            "https://generativelanguage.googleapis.com/"
            f"v1beta/models/{model}:generateContent?key={api_key}"
        )

        full_prompt = (
            "زانیاریێن ئەکادیمیا OMAR IT:\n"
            f"{context_text or 'هیچ وانەیەکا تایبەت نەهاتە دیتن.'}\n\n"
            "تێبینی: زانیاریێن وانەیان تەنێ کاتێ "
            "بکاربینە کە پەیوەندی ب پرسیارێ هەبن.\n\n"
            f"پرسیارا بەکارهێنەر:\n{q}\n\n"
            "ب زمانێ گونجای و ب شێوەیەکێ کورت، "
            "ڕاستەوخۆ و سروشتی بەرسڤ بدە. "
            "هەمیشە وەک OMAR IT AI باخڤە."
        )

        body = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": settings["ai_system_prompt"]
                    }
                ]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": full_prompt
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": 600,
            },
        }

        req = urllib.request.Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST",
        )

        try:

            with urllib.request.urlopen(
                req,
                timeout=25
            ) as resp:

                payload = json.loads(
                    resp.read().decode("utf-8")
                )

                candidates = payload.get("candidates") or []

                parts = (
                    candidates[0]["content"]["parts"]
                    if candidates
                    else []
                )

                response_text = "\n".join(
                    part.get("text", "")
                    for part in parts
                ).strip()

                if response_text:

                    response_text = re.sub(
                        r"(?i)\bgoogle\s+gemini\b|\bgemini\b",
                        "OMAR IT AI",
                        response_text
                    )

                    answer = response_text
                    mode = "live_ai"

                else:

                    answer = _local_curriculum_answer(
                        q,
                        context_text,
                        referenced
                    )

                    mode = "curriculum_kb_fallback"

        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            KeyError,
            IndexError,
            TimeoutError,
            ValueError,
        ):

            answer = _local_curriculum_answer(
                q,
                context_text,
                referenced
            )

            mode = "curriculum_kb_fallback"

    else:

        answer = _local_curriculum_answer(
            q,
            context_text,
            referenced
        )

    now = datetime.now(
        timezone.utc
    ).isoformat()

    conn.execute(
        """
        INSERT INTO ai_chat_logs
        (
            user_id,
            lesson_id,
            question,
            answer,
            mode,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            lesson_id,
            q[:2000],
            answer[:6000],
            mode,
            now,
        ),
    )

    conn.commit()

    return {
        "status": 200,
        "assistant": "OMAR IT AI",
        "answer": answer,
        "references": referenced,
        "mode": mode,
        "remaining_today": max(
            0,
            settings["ai_daily_limit"] - used_today - 1
        ),
    }
