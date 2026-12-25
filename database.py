"""
OMAR IT Cyber Academy - Full Relational SQLite3 Database Schema & Curriculum Seeder.
All queries strictly use parameterized statements to prevent SQL Injection.
"""
import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from config import Config
from auth import hash_password
from ai_service import DEFAULT_SYSTEM_PROMPT


def hash_flag(flag: str) -> str:
    return hashlib.sha256(flag.strip().encode("utf-8")).hexdigest()


def get_connection(db_path: str = None) -> sqlite3.Connection:
    path = db_path or Config.DATABASE_PATH
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('student', 'admin')),
    xp INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    level TEXT NOT NULL,
    track TEXT NOT NULL CHECK(track IN ('foundations', 'defensive', 'offensive', 'professional')),
    image_url TEXT NOT NULL,
    price_iqd INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    content_html TEXT NOT NULL,
    commands_text TEXT NOT NULL DEFAULT '',
    diagram_url TEXT NOT NULL DEFAULT '',
    duration_min INTEGER NOT NULL DEFAULT 15,
    xp_reward INTEGER NOT NULL DEFAULT 30,
    sort_order INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_progress (
    user_id INTEGER NOT NULL,
    lesson_id INTEGER NOT NULL,
    completed_at TEXT NOT NULL,
    PRIMARY KEY (user_id, lesson_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    lesson_id INTEGER,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS labs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('offensive', 'defensive', 'linux', 'crypto', 'network')),
    difficulty TEXT NOT NULL CHECK(difficulty IN ('beginner', 'intermediate', 'advanced')),
    lab_type TEXT NOT NULL CHECK(lab_type IN ('terminal', 'sqli', 'logs', 'crypto', 'network')),
    scenario TEXT NOT NULL,
    hints TEXT NOT NULL,
    flag_hash TEXT NOT NULL,
    xp_reward INTEGER NOT NULL DEFAULT 60,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lab_submissions (
    user_id INTEGER NOT NULL,
    lab_id INTEGER NOT NULL,
    solved_at TEXT NOT NULL,
    PRIMARY KEY (user_id, lab_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (lab_id) REFERENCES labs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_option TEXT NOT NULL CHECK(correct_option IN ('a', 'b', 'c', 'd')),
    explanation TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    percentage INTEGER NOT NULL,
    attempted_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK(difficulty IN ('beginner', 'intermediate', 'advanced')),
    track TEXT NOT NULL CHECK(track IN ('foundations', 'defensive', 'offensive', 'professional')),
    description TEXT NOT NULL,
    steps_text TEXT NOT NULL,
    deliverable TEXT NOT NULL,
    xp_reward INTEGER NOT NULL DEFAULT 100,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS project_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    project_id INTEGER NOT NULL,
    submission_url TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'submitted' CHECK(status IN ('submitted', 'approved', 'needs_revision')),
    submitted_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS pricing_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price_iqd INTEGER NOT NULL DEFAULT 0,
    billing_cycle TEXT NOT NULL DEFAULT 'هەیڤانە',
    badge TEXT NOT NULL DEFAULT '',
    features_text TEXT NOT NULL,
    is_featured INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    link_url TEXT NOT NULL DEFAULT '/courses',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS site_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_chat_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    lesson_id INTEGER,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    mode TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS contact_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    subject TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new', 'read', 'resolved')),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_lessons_course ON lessons(course_id);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_notes_user ON user_notes(user_id);
CREATE INDEX IF NOT EXISTS idx_quiz_course ON quiz_questions(course_id);
CREATE INDEX IF NOT EXISTS idx_ai_logs_user ON ai_chat_logs(user_id);
"""


SEED_COURSES = [
    (
        "below-zero-networking-linux",
        "قۆناغا بن سفرێ: بناغێن کۆمپیوتەر، تۆڕ (Networking) و لینوکس",
        "بۆ وان کەسێن ژ بن سفرێ دەستپێدکەن: کا چاوا کۆمپیوتەر، IP و Port، پروتۆکۆلێن TCP/UDP و سیستەمێ Linux/Kali کار دکەن.",
        "ئاستێ ٠ — ژ بن سفرێ",
        "foundations",
        "/static/images/track-foundations.svg",
        0,
        1,
    ),
    (
        "security-foundations-crypto",
        "قۆناغا ١: بناغێن سایبەر سکیوریتی، کریپتۆگرافی و وێب (HTTP)",
        "تێگەهشتن ژ بنەمایێ CIA Triad، شفرەکرن (AES/RSA/Hashing)، پروتۆکۆلێ HTTP/HTTPS و چاوا Cookies و Sessions کار دکەن.",
        "ئاستێ ١ — دەستپێک",
        "foundations",
        "/static/images/diagram-cia-triad.svg",
        0,
        2,
    ),
    (
        "defensive-security-blue-team",
        "قۆناغا ٢: سایبەر سکیوریتیا بەرگریکار (Blue Team & SOC)",
        "فێرببە چاوا سیستەمێن خۆ بپارێزی: Firewall، شڕۆڤەکرنا Logـان، دیارکرنا هێرشان (SIEM/IDS) و بهێزکرنا Windows 11 و Linux.",
        "ئاستێ ٢ — ناڤەند (بەرگری)",
        "defensive",
        "/static/images/track-defensive.svg",
        25000,
        3,
    ),
    (
        "offensive-security-red-team",
        "قۆناغا ٣: سایبەر سکیوریتیا هێرشبەری ڕێپێدای (Ethical Hacking)",
        "تاقیکرنا پاراستنێ ب شێوەیەکێ یاسایی و د ناڤا تاقیگەهێن ڕێپێدای دا: Recon، Nmap، OWASP Top 10 (SQLi, XSS, IDOR) و نڤیسینا ڕاپۆرتان.",
        "ئاستێ ٣ — پێشکەفتی (هێرشبەری ڕێپێدای)",
        "offensive",
        "/static/images/track-offensive.svg",
        35000,
        4,
    ),
    (
        "professional-ad-cloud-career",
        "قۆناغا ٤: ئاستێ پرۆفێشناڵ — Active Directory، کلاود و ڕێبازا کار",
        "پاراستنا تۆڕێن کۆمپانیان (Active Directory)، کلاود و Docker، و پلانا وەرگرتنا باوەرنامێن نێودەولەتی (Security+, CCNA, eJPT, OSCP).",
        "ئاستێ ٤ — پرۆفێشناڵ",
        "professional",
        "/static/images/hero-cyber-network.svg",
        50000,
        5,
    ),
]


SEED_LESSONS = [
    (
        "below-zero-networking-linux",
        "how-computers-and-os-work",
        "١. کۆمپیوتەر و سیستەمێن کارپێکرنێ (OS) چاوا کار دکەن؟",
        "ناسینا CPU، RAM، Disk، Kernel و جوداهیا د ناڤبەرا Windows و Linux دا.",
        """<h3>بۆچی پێدڤییە ژ بن سفرێ دەستپێبکەین؟</h3>
<p>بەرێ تو فێری هاکینگا ئەخلاقی یان بەرگریێ ببی، پێدڤییە بزانی کۆمپیوتەر ب خۆ چاوا کار دکەت. هەر بەرنامەیەکێ تو ڤەدکەی د ناڤا <strong>RAM</strong> دا وەک <strong>Process</strong> دهێتە کارپێکرن و <strong>CPU</strong> فەرمانێن وێ جێبەجێ دکەت.</p>
<h3>پێکهاتێن سەرەکی یێن سیستەمی</h3>
<ul>
<li><strong>Kernel:</strong> دلێ سیستەمێ کارپێکرنێ یە کو پەیوەندیێ د ناڤبەرا هاردوێر و بەرنامان دا چێدکەت.</li>
<li><strong>File System:</strong> د Windows دا ب شێوێ <code>C:\\</code> یە، لێ د Linux دا هەمی تشت ژ ڕەگێ <code>/</code> دەستپێدکەت (وەک <code>/etc</code>، <code>/var/log</code>، <code>/home</code>).</li>
<li><strong>Permissions (دەستهەلات):</strong> د لینوکس دا هەر فایلەکێ خۆدان دەستهەلاتا خوێندن (<code>r=4</code>)، نڤیسین (<code>w=2</code>) و کارپێکرن (<code>x=1</code>) هەیە.</li>
</ul>
<h3>ئەرکێ پراکتیکی</h3>
<p>پشتی خوێندنا ڤێ وانێ، بچە بەشێ <strong>تاقیگەهێ (Cyber Lab)</strong> و فەرمانێن <code>whoami</code>، <code>uname -a</code> و <code>ls -la</code> تاقی بکە، یان پرسیارێ ژ <strong>OMAR IT AI</strong> بکە.</p>""",
        "whoami\nuname -a\nid\nls -la /etc\nps aux",
        "/static/images/track-foundations.svg",
        15, 30, 1,
    ),
    (
        "below-zero-networking-linux",
        "networking-ip-ports-dns",
        "٢. بناغێن تۆڕان: IP، MAC، Subnet، TCP/UDP و پۆرتێن سەرەکی",
        "چاوا داتا د ناڤبەرا ئامێران دا دهێتە هنارتن و پۆرتێن هەری گرنگ د سایبەر سکیوریتیێ دا.",
        """<h3>تۆڕ (Networking) زمانێ ئینتەرنێتێ یە</h3>
<p>هەر ئامێرەکێ ل سەر تۆڕێ دوو ناڤونیشانێن سەرەکی هەنە: <strong>MAC Address</strong> (ناڤونیشانێ فیزیکی یێ کارتێ تۆڕێ) و <strong>IP Address</strong> (ناڤونیشانێ لۆژیکی وەک <code>192.168.1.10</code>).</p>
<h3>مۆدێلێ TCP/IP و 3-Way Handshake</h3>
<p>دەمێ کۆمپیوتەرێ تە گرێدانا TCP دگەل سێرڤەرەکی دکەت، ٣ گاڤ دهاڤێژیت: <strong>SYN ← SYN-ACK ← ACK</strong>. ئەڤە بناغێ گەلەک پشکنینێن تۆڕێ وەک Nmap یە.</p>
<h3>پۆرتێن گرنگ یێن پێدڤییە ژبەر بکەی</h3>
<ul>
<li><strong>Port 22 (SSH):</strong> گرێدانا شفرەکری ب سێرڤەرێ لینوکس ڤە.</li>
<li><strong>Port 53 (DNS):</strong> وەرگێڕانا ناڤێ مالپەڕی بۆ IP.</li>
<li><strong>Port 80 (HTTP) &amp; 443 (HTTPS):</strong> ترافیکا مالپەڕان (٤٤٣ ب TLS شفرەکریە).</li>
<li><strong>Port 445 (SMB):</strong> هاوبەشکرنا فایلان د Windows دا.</li>
</ul>""",
        "ip addr show\nping -c 4 127.0.0.1\nss -tulnp\ndig example.com",
        "/static/images/diagram-tcp-handshake.svg",
        20, 35, 2,
    ),
    (
        "below-zero-networking-linux",
        "linux-kali-essentials",
        "٣. فەرمانێن بنەڕەتی یێن Linux و Kali Linux بۆ سایبەر سکیوریتی",
        "چاوا تێرمیناڵا لینوکس بکاربینی بۆ لێگەڕیان، پشکنینا فایلان و گوهۆڕینا دەستهەلاتان.",
        """<h3>بۆچی شارەزایێن سایبەر سکیوریتی لینوکس بکاردهینن؟</h3>
<p>پتریا سێرڤەرێن جیهانێ ل سەر Linux کار دکەن، و سیستەمێن وەک <strong>Kali Linux</strong> و <strong>Ubuntu Server</strong> کۆنترۆڵا تەمام ب ڕێکا Terminal ددەنە تە.</p>
<h3>فەرمانێن هەری گرنگ یێن ڕۆژانە</h3>
<ul>
<li><code>pwd</code> و <code>cd</code> و <code>ls -la</code>: زانینا جهێ خۆ، چوونە ناڤ فۆلدەران و دیتنا فایلێن ڤەشارتی.</li>
<li><code>cat</code>، <code>head</code>، <code>tail -f</code>: خوێندنا ناڤەرۆکا فایلان و چاڤدێریا Logـان ب شێوێ ڕاستەوخۆ.</li>
<li><code>grep -i "Failed" /var/log/auth.log</code>: لێگەڕیانا پەیڤان د ناڤ هزاران ڕێزێن لۆگ دا.</li>
<li><code>chmod 600 secret.key</code>: پاراستنا فایلێن نهێنی دا بتنێ خۆدانێ وان بشێت بخوینیت.</li>
</ul>""",
        "pwd\nls -la\ngrep -rn \"error\" /var/log/\nchmod 600 private.key\nfind /home -name \"*.txt\"",
        "/static/images/track-foundations.svg",
        20, 40, 3,
    ),
    (
        "security-foundations-crypto",
        "cia-triad-and-risk",
        "١. سێگۆشەیا پاراستنێ (CIA Triad) و شڕۆڤەکرنا مەترسیان",
        "نهێنیبوون (Confidentiality)، دروستی (Integrity) و بەردەستبوون (Availability).",
        """<h3>سێ ستونێن سەرەکی یێن سایبەر سکیوریتی</h3>
<p>هەر سیاسەتەکا پاراستنێ یان هێرشەکا ئەلیکترۆنی ل سەر ڤان ٣ خالێن سەرەکی دهێتە هەڵسەنگاندن:</p>
<ul>
<li><strong>Confidentiality (نهێنیبوون):</strong> بتنێ کەسێن ڕێپێدای بشێن داتایێن هەستیار ببینن.</li>
<li><strong>Integrity (دروستی و نەگوهۆڕین):</strong> دڵنیابوون کو داتا د ڕێکێ دا یان د داتابەیسێ دا نەهاتییە دەستکاریکرن (ب ڕێکا Hash و Digital Signatures).</li>
<li><strong>Availability (بەردەستبوون):</strong> سیستەم و مالپەڕ هەمیشە د کاری دا بن بۆ بکارهێنەران (پاراستن ژ DDoS و هەبوونا Backup).</li>
</ul>""",
        "sha256sum document.pdf",
        "/static/images/diagram-cia-triad.svg",
        15, 35, 1,
    ),
    (
        "security-foundations-crypto",
        "cryptography-hashing-tls",
        "٢. کریپتۆگرافی: جوداهیا Encoding، Hashing و Encryption",
        "بۆچی Base64 شفرەکرن نینە، چاوا SHA-256 و PBKDF2 پاسۆردان دپارێزن، و AES/RSA چنە.",
        """<h3>شاشییا هەری بەربەڵاڤ د ناڤ دەستپێکان دا</h3>
<p>گەلەک کەس هزر دکەن <strong>Base64</strong> شفرەکرنە — نەخێر! Base64 بتنێ <strong>Encoding</strong>ـە و هەر کەسەک دشێت ب بێ کلیل ڤەبکەت.</p>
<ul>
<li><strong>Encoding (Base64, Hex, URL):</strong> بۆ گوهۆڕینا شێوازێ داتایێ یە، نە بۆ پاراستنێ.</li>
<li><strong>Hashing (SHA-256, PBKDF2, bcrypt, Argon2):</strong> ئێک-ئاراستە یە (One-Way). پاسۆرد د داتابەیسێ دا ب شێوێ <code>PBKDF2 + Salt</code> دهێنە هەڵگرتن.</li>
<li><strong>Encryption:</strong> Symmetric (AES-256) ب ئێک کلیل، و Asymmetric (RSA/ECC) ب دوو کلیل (Public و Private).</li>
</ul>""",
        "echo -n 'OMAR_IT' | base64\necho -n 'OMAR_IT' | sha256sum\nopenssl s_client -connect example.com:443",
        "/static/images/diagram-cia-triad.svg",
        25, 45, 2,
    ),
    (
        "security-foundations-crypto",
        "web-http-sessions-security",
        "٣. مالپەڕ چاوا کار دکەن؟ HTTP، Headers، Cookies و Sessions",
        "تێگەهشتن ژ Request/Response و هێدەرێن پاراستنێ (CSP, HSTS, HttpOnly).",
        """<h3>سووڕا کارکرنا هەر مالپەڕەکی</h3>
<p>براوزەر <strong>HTTP Request</strong> دهنێریتە سێرڤەری، و سێرڤەر <strong>HTTP Response</strong> دگەل کۆدێ ڕەوشێ (<code>200</code>، <code>401</code>، <code>403</code>، <code>404</code>) دزڤڕینیت.</p>
<h3>پاراستنا Session Cookies</h3>
<ul>
<li><code>HttpOnly</code>: ناهێلیت JavaScript دەست بگەهینیتە کوکیێ.</li>
<li><code>Secure</code>: بتنێ د سەر HTTPS دا دهێتە هنارتن.</li>
<li><code>SameSite=Lax/Strict</code>: ڕێگری ل هێرشێن CSRF دکەت.</li>
</ul>""",
        "curl -I https://example.com",
        "/static/images/diagram-tcp-handshake.svg",
        20, 40, 3,
    ),
    (
        "defensive-security-blue-team",
        "firewalls-and-network-defense",
        "١. فایرووڵ (Firewall)، IDS/IPS و دابەشکرنا تۆڕێ",
        "چاوا ترافیکا زیانبەخش بگرین و تۆڕێ ب یاسایێن UFW / iptables بپارێزین.",
        """<h3>ئەرکێ تیما بەرگریێ (Blue Team)</h3>
<p>یاسایا زێڕین یا فایرووڵی: <em>Default Deny Incoming</em> — هەمی پۆرتێن هاتنێ بگرە و بتنێ پۆرتێن پێدڤی (وەک 443 و 22 ب مەرج) ڤەکە.</p>
<ul>
<li><strong>Firewall (UFW / pfSense):</strong> ترافیکێ ل سەر بنەمایێ IP و Port کۆنترۆڵ دکەت.</li>
<li><strong>IDS (Suricata/Snort):</strong> چاڤدێریا پاکێتان دکەت و Alert دهنێریت.</li>
<li><strong>IPS:</strong> ب شێوێ خۆکار ترافیکا هێرشبەری ڕادوەستینیت.</li>
</ul>""",
        "sudo ufw default deny incoming\nsudo ufw default allow outgoing\nsudo ufw allow 22/tcp\nsudo ufw allow 443/tcp\nsudo ufw enable",
        "/static/images/track-defensive.svg",
        20, 45, 1,
    ),
    (
        "defensive-security-blue-team",
        "soc-log-analysis-and-siem",
        "٢. شڕۆڤەکرنا لۆگان (Log Analysis) و کارێ SOC Analyst",
        "چاوا د ناڤ لۆگێن SSH و وێب سێرڤەری دا هێرشێن Brute-Force و SQL Injection بگری.",
        """<h3>لۆگ (Logs) شاهیدێن ڕاستەقینە یێن هەر هێرشەکێ نە</h3>
<p>شڕۆڤەکارێن <strong>SOC</strong> ب هاریکاریا <strong>SIEM</strong> (وەک Wazuh، Splunk، ELK) لۆگان کۆم دکەن بۆ دیتنا هێرشێن بەرچاڤ.</p>
<ul>
<li><strong>SSH Brute Force:</strong> سەدان هەولێن <code>Failed password</code> د چەند چرکەیان دا ژ ئێک IP.</li>
<li><strong>Web SQLi / Path Traversal:</strong> نیشانێن <code>UNION SELECT</code> یان <code>../../etc/passwd</code> د لۆگا وێبی دا.</li>
</ul>
<p><strong>تاقیکرن:</strong> بچە تاقیگەها <strong>Blue Team SOC</strong> د ناڤ مالپەڕی دا دا لۆگان بشڕۆڤە بکەی و IPـێ هێرشبەری ئاشکرا بکەی!</p>""",
        "grep \"Failed password\" /var/log/auth.log | awk '{print $(NF-3)}' | sort | uniq -c | sort -nr | head",
        "/static/images/track-defensive.svg",
        25, 50, 2,
    ),
    (
        "defensive-security-blue-team",
        "windows-linux-hardening",
        "٣. بهێزکرنا سیستەمێن Windows 11 Pro و سێرڤەرێن Linux (Hardening)",
        "پێنگاڤێن پراکتیکی بۆ کێمکرنا ڕووبەرێ هێرشێ (Attack Surface) ل سەر کۆمپیوتەر و سێرڤەران.",
        """<h3>لیستا پاراستنا Windows 11 Pro</h3>
<ul>
<li>کاراکرنا <strong>BitLocker</strong> بۆ شفرەکرنا هارد دیسکی.</li>
<li>کاراکرنا <strong>Windows Defender &amp; Controlled Folder Access</strong> دژی Ransomware.</li>
<li>بنەمایێ <strong>Least Privilege</strong>: نەکارئینانا Administrator بۆ کارێن ڕۆژانە.</li>
</ul>
<h3>لیستا پاراستنا Linux Server</h3>
<ul>
<li>گرتنا <code>PermitRootLogin no</code> و <code>PasswordAuthentication no</code> د <code>/etc/ssh/sshd_config</code> دا.</li>
<li>کاراکرنا <code>fail2ban</code> و نویکرنا خۆکار یا ئاسایشێ.</li>
</ul>""",
        "Get-NetTCPConnection -State Listen\nGet-MpComputerStatus | Select AntivirusEnabled,RealTimeProtectionEnabled",
        "/static/images/track-defensive.svg",
        25, 50, 3,
    ),
    (
        "offensive-security-red-team",
        "ethical-recon-and-nmap",
        "١. کۆمکرنا زانیاریان (Reconnaissance) و پشکنین ب Nmap (ب شێوێ یاسایی)",
        "بنەمایێ یاسایی یێ پێنتێستینگێ و چاوا پشکنینا خزمەتگوزاریان د تاقیگەها خۆ دا بکەی.",
        """<h3>یاسایا ئێکێ یا هاکینگا ئەخلاقی</h3>
<p><strong>هەرگیز</strong> ب بێ دەستووردانا نڤیسکی یا خۆدانێ سیستەمی پشکنینێ ل سەر مالپەڕێن دەرڤە نەکە! بتنێ د تاقیگەها خۆ یا ڕێپێدای دا کار بکە.</p>
<ol>
<li><strong>Reconnaissance:</strong> زانینا DNS و تەکنەلۆژیایا بکارهاتی.</li>
<li><strong>Scanning &amp; Enumeration:</strong> پشکنینا پۆرت و خزمەتگوزاریان ب <code>nmap</code>.</li>
<li><strong>Vulnerability Assessment &amp; Reporting:</strong> دیارکرنا کێماسیان و نڤیسینا چارەسەریێ.</li>
</ol>""",
        "nmap -sV -sC -p 22,80,443 127.0.0.1\nnmap -sn 192.168.56.0/24",
        "/static/images/track-offensive.svg",
        25, 55, 1,
    ),
    (
        "offensive-security-red-team",
        "owasp-sqli-and-defense",
        "٢. OWASP Top 10: تێگەهشتن ژ SQL Injection و چاوا بنبڕ بکەین",
        "چاوا کۆدێ لاواز دێبیتە ئەگەرێ SQLi، تاقیکرن د تاقیگەها مە یا جودا دا، و چارەسەریا ب Parameterized Queries.",
        """<h3>SQL Injection (SQLi) چییە و چاوا چارەسەر دبیت؟</h3>
<p>دەمێ داتایا بکارهێنەری ڕاستەوخۆ تێکەلی فەرمانا SQL دبیت، هێرشبەر دشێت لۆژیکا فەرمانێ بگوهۆڕیت (نموونە: <code>admin' --</code>).</p>
<h3>چارەسەریا ١٠٠٪ (Defense)</h3>
<pre><code>cursor.execute("SELECT * FROM users WHERE username = ?", (username,))</code></pre>
<p>بچە بەشێ <strong>تاقیگەها SQLi</strong> د ناڤ مالپەڕی دا دا جوداهیا د ناڤبەرا دۆخێ لاواز و پاراستی دا ببینی!</p>""",
        "# تاقیکرن د تاقیگەها SQLi Sandbox دا د ناڤ بەشێ Cyber Lab",
        "/static/images/diagram-sqli-defense.svg",
        30, 60, 2,
    ),
    (
        "offensive-security-red-team",
        "owasp-xss-csrf-idor",
        "٣. کێماسیێن XSS، CSRF و Broken Access Control (IDOR)",
        "چاوا هێرشێن لایێ بکارهێنەری و دەستهەلاتێ کار دکەن و چاوا ب کۆدێ ساخڵەم ڕێگریێ لێ بکەین.",
        """<h3>سێ کێماسیێن سەرەکی د وێب ئەپان دا</h3>
<ul>
<li><strong>XSS (Cross-Site Scripting):</strong> نیشاندانا تێکستا بکارهێنەری ب بێ HTML Escaping. چارەسەری: Auto-escaping + <code>Content-Security-Policy</code>.</li>
<li><strong>IDOR / Broken Access Control:</strong> گوهۆڕینا ID د API دا بۆ دیتنا داتایا کەسەکێ دی. چارەسەری: پشکنینا خۆدانیێ د سێرڤەری دا (<code>WHERE id = ? AND user_id = ?</code>).</li>
<li><strong>CSRF:</strong> چارەسەری ب <code>SameSite</code> Cookies.</li>
</ul>""",
        "SELECT * FROM user_notes WHERE id = ? AND user_id = ?;",
        "/static/images/track-offensive.svg",
        25, 55, 3,
    ),
    (
        "professional-ad-cloud-career",
        "active-directory-security",
        "١. پاراستنا Active Directory د کۆمپانیان دا",
        "تێگەهشتن ژ Domain Controller، Kerberos، Group Policy و چاڤدێریا Event IDs.",
        """<h3>پاراستنا تۆڕێن کۆمپانیان (Active Directory)</h3>
<ul>
<li><strong>Kerberoasting Defense:</strong> بکارئینانا gMSA و پاسۆردێن ٢٥+ پیتی بۆ ئەکاونتێن خزمەتگوزاریێ.</li>
<li><strong>Tiering Model:</strong> نەچوونا Domain Admin ل سەر ئامێرێن ئاسایی یێن کارمەندان.</li>
<li><strong>Windows Event IDs:</strong> چاڤدێریا <code>4625</code> (Failed Logon)، <code>4720</code> (New Account) و <code>4769</code>.</li>
</ul>""",
        "Get-WinEvent -FilterHashtable @{LogName='Security'; ID=4625} -MaxEvents 10",
        "/static/images/hero-cyber-network.svg",
        30, 65, 1,
    ),
    (
        "professional-ad-cloud-career",
        "cloud-docker-devsecops",
        "٢. پاراستنا کلاود، Docker و DevSecOps",
        "چاوا کۆنتێنەرێن Docker بپارێزی و کلیلێن API و داتابەیسێ ب Environment Variables دوور ژ GitHub هەڵبگری.",
        """<h3>بنەمایێن DevSecOps بۆ پرۆژێن ڕاستەقینە</h3>
<ul>
<li><strong>Environment Variables:</strong> هەرگیز <code>SECRET_KEY</code> یان کلیلێن AI د ناڤ Frontend یان GitHub دا نەهێلە — بتنێ د <code>.env</code> یێ سێرڤەری دا.</li>
<li><strong>Non-Root Docker:</strong> کارپێکرنا کۆنتێنەری ب بکارهێنەرەکێ نە-root.</li>
<li><strong>TLS / HTTPS:</strong> شفرەکرنا هەمی ترافیکێ ب Nginx + Let's Encrypt یان Render SSL.</li>
</ul>""",
        "docker build -t omar-it-academy .\ndocker run -p 8000:8000 --env-file .env omar-it-academy",
        "/static/images/lab-architecture.svg",
        25, 65, 2,
    ),
    (
        "professional-ad-cloud-career",
        "cybersecurity-career-certifications",
        "٣. نەخشەڕێکا کار و باوەرنامێن نێودەولەتی (Roadmap)",
        "پێنگاڤ ب پێنگاڤ کا چاوا ژ دهۆکێ و کوردستانێ خۆ ئامادە بکەی بۆ بازارێ کارێ جیهانی.",
        """<h3>نەخشەڕێکا باوەرنامان</h3>
<ul>
<li><strong>بناغە:</strong> <strong>Cisco CCNA (200-301)</strong> + <strong>CompTIA Security+ (SY0-701)</strong>.</li>
<li><strong>Blue Team / SOC:</strong> <strong>BTL1</strong>، <strong>Microsoft SC-200 / AZ-104</strong>، و کارکرن ل سەر SIEM (Wazuh).</li>
<li><strong>Red Team / Pentest:</strong> <strong>eJPT</strong> ← <strong>PNPT</strong> ← <strong>OSCP</strong>.</li>
</ul>""",
        "# Home Lab: VirtualBox + Kali Linux + Ubuntu Server + Wazuh SIEM",
        "/static/images/hero-cyber-network.svg",
        20, 70, 3,
    ),
]


SEED_LABS = [
    (
        "linux-hidden-file-recon",
        "تاقیگەها ١: گەڕیان د ناڤ سێرڤەرێ لینوکس دا (Linux Forensics)",
        "linux", "beginner", "terminal",
        "فەرمانێن لینوکس (ls -la, cd, cat, find) د تێرمیناڵا تاقیگەهێ دا بکاربینە دا فایلێ ڤەشارتی د ناڤ `/var/backups` دا ببینی و Flagـی بدەستڤە بینی.",
        "فەرمانا `ls -la /var/backups` پاشی `cat /var/backups/.secret_flag.txt` بکاربینە.",
        hash_flag("OMARIT{l1nux_f0r3ns1cs_m4st3r}"), 60,
    ),
    (
        "sqli-auth-bypass-sandbox",
        "تاقیگەها ٢: تاقیکرنا SQL Injection و چارەسەری ب Parameterized Query",
        "offensive", "intermediate", "sqli",
        "د داتابەیسا جوداکری (In-Memory Sandbox) دا دۆخێ لاواز تاقی بکە بۆ دیتنا Flagـێ ئەکاونتێ `admin`، پاشی دۆخێ پاراستی کارا بکە دا ببینی چاوا SQLi دهێتە گرتن!",
        "دۆخێ لاواز هەڵبژێرە و د خانەیا Username دا بنڤیسە: `admin' --`.",
        hash_flag("OMARIT{sql_1nj3ct10n_p4r4m3t3r1z3d_f1x}"), 80,
    ),
    (
        "soc-log-investigation",
        "تاقیگەها ٣: لێکۆڵینا SOC Blue Team — ئاشکراکرنا هێرشبەری د لۆگان دا",
        "defensive", "intermediate", "logs",
        "لۆگێن سێرڤەری ب فلتەران پشکنین بکە دا IPـێ هێرشبەری و جۆرێ هێرشێ (Brute-Force / SQL Injection) ئاشکرا بکەی و د فورما ڕاپۆرتا SOC دا بنڤیسی.",
        "فلتەرا ALERT یان CRITICAL کارا بکە و IPـێ دووبارەبووی بنڤیسە دگەل `Brute-Force`.",
        hash_flag("OMARIT{blu3_t34m_s0c_d3t3ct1v3}"), 85,
    ),
    (
        "crypto-layered-decode",
        "تاقیگەها ٤: شڕۆڤەکرنا کۆد و کریپتۆگرافی (Base64 Decoder)",
        "crypto", "beginner", "crypto",
        "ئەڤ پەیاما Base64 ب ئامرازێ ناڤ تاقیگەهێ ڤەکە بۆ دیتنا Flagـی: `T01BUklUe2M0cmVmdWxfYjRzZTY0X24wdF9lbmNyeXB0aW9ufQ==`",
        "بچە بەشێ ئامرازان ← Base64 Decode ← تێکستێ لێ دانێ و جێبەجێ بکە.",
        hash_flag("OMARIT{c4reful_b4se64_n0t_encryption}"), 55,
    ),
    (
        "network-subnet-and-nmap",
        "تاقیگەها ٥: پشکنینا تۆڕێ ب Nmap و دیتنا پۆرتا مەترسیدار",
        "network", "intermediate", "terminal",
        "د تێرمیناڵا تاقیگەهێ دا ب `nmap -sV 10.10.20.5` پشکنینا خزمەتگوزاریان بکە و پاشی ب `curl http://10.10.20.5:8080/status` پۆرتا نەپاراستی بخوینە.",
        "فەرمانا `nmap -sV 10.10.20.5` پاشی `curl http://10.10.20.5:8080/status`.",
        hash_flag("OMARIT{nm4p_p0rt_d1sc0v3ry_pr0}"), 75,
    ),
    (
        "linux-suid-hardening-audit",
        "تاقیگەها ٦: پشکنینا دەستهەلاتێن لینوکس (Pro Hardening Audit)",
        "defensive", "advanced", "terminal",
        "فایلەکێ کۆنفیگورەیشنی ب دەستهەلاتا شاش (666) د ناڤ `/etc/omar-app/` دا هاتییە هێلان. پشکنین بکە و Flagـێ ئاستێ پێشکەفتی بخوینە.",
        "فەرمانا `ls -la /etc/omar-app` پاشی `cat /etc/omar-app/audit.conf`.",
        hash_flag("OMARIT{l34st_pr1v1l3g3_h4rd3n1ng}"), 95,
    ),
]


SEED_QUIZZES = [
    ("below-zero-networking-linux", "پۆرتێ ستاندارد یێ پروتۆکۆلێ SSH کیژە؟", "21", "22", "80", "445", "b", "SSH ب شێوێ ستاندارد ل سەر پۆرتێ 22 کار دکەت."),
    ("below-zero-networking-linux", "د لینوکس دا فەرمانا `chmod 600 secret.key` چ دکەت؟", "فایلی ژێدبەت", "بتنێ خۆدانێ فایلی دشێت بخوینیت و بنڤیسیت", "هەمی کەس دشێن فایلی کارپێبکەن", "فایلی شفرە دکەت", "b", "ژمارە 6 ئانکو Read+Write بۆ خۆدانی و 00 بۆ کەسێن دی."),
    ("below-zero-networking-linux", "سێ گاڤێن گرێدانا TCP (3-Way Handshake) ب ڕێزبەندی کیژن؟", "ACK -> SYN -> FIN", "SYN -> SYN-ACK -> ACK", "GET -> POST -> OK", "DNS -> HTTP -> TLS", "b", "TCP ب SYN دەستپێدکەت، سێرڤەر ب SYN-ACK بەرسڤ ددەت، و کڵاینت ب ACK تەمام دکەت."),
    ("security-foundations-crypto", "کیژ ژ ڤان بتنێ Encodingـە و بۆ پاراستنا نهێنیان نابیت؟", "AES-256", "RSA-2048", "Base64", "PBKDF2-SHA256", "c", "Base64 بتنێ کۆدکرنا تێکستێ یە و ب بێ کلیل ڤەدبیت."),
    ("security-foundations-crypto", "د سێگۆشەیا CIA Triad دا، `Integrity` ئانکو چ؟", "سیستەم هەمیشە ڤەکری بیت", "داتا نەهاتبیتە دەستکاریکرن و گوهۆڕین", "داتا خۆڕایی بیت", "ئینتەرنێت بلەز بیت", "b", "Integrity گەرەنتیا دروستی و نەگوهۆڕینا داتایان دکەت."),
    ("security-foundations-crypto", "کیژ تایبەتمەندیا Cookie ڕێگری ل JavaScript دکەت کو کوکییا سێشنێ بخوینیت؟", "HttpOnly", "Max-Age", "Path", "Domain", "a", "HttpOnly ناهێلیت کۆدێ JavaScript دەست بگەهینیتە کوکیێ."),
    ("defensive-security-blue-team", "یاسایا هەری باش بۆ ڕێکخستنا Firewallـێ سێرڤەری چییە؟", "هەمی پۆرتان ڤەکە", "Default Deny Incoming و ڤەکرنا بتنێ پۆرتێن پێدڤی", "گرتنا پۆرتێ 443", "لادانا هەمی لۆگان", "b", "بنەمایێ Default Deny ڕووبەرێ هێرشێ کێم دکەت."),
    ("defensive-security-blue-team", "هەبوونا سەدان ڕێزێن `Failed password` ژ ئێک IP د `/var/log/auth.log` دا نیشانا چییە؟", "نویژەنکرنا سیستەمی", "هێرشا Brute-Force ل سەر SSH", "باکئەپکرنا داتابەیسێ", "گوهۆڕینا DNS", "b", "هەولێن زۆر ژ ئێک IP نیشانا هێرشا تەخمینکرنا پاسۆردانە."),
    ("defensive-security-blue-team", "بۆ پاراستنا SSH ژ Brute-Force کیژ پێنگاڤ هەری بهێزە؟", "دانانا پاسۆردێ سادە", "کاراکرنا SSH Keys و گرتنا PasswordAuthentication + Root Login", "ڤەکرنا Telnet", "گرتنا Firewall", "b", "SSH Keys و گرتنا پاسۆردی هێرشا Brute-Force بێمفا دکەت."),
    ("offensive-security-red-team", "باشترین ڕێکا چارەسەرکرنا کێماسیا SQL Injection د Backend دا چییە؟", "ڤەشارتنا لینکێ مالپەڕی", "بکارئینانا Parameterized Queries (Prepared Statements)", "گوهۆڕینا ڕەنگێ مالپەڕی", "کۆدکرنا داتایێ ب Base64", "b", "Parameterized Queries داتایێ ژ فەرمانا SQL جودا دکەت."),
    ("offensive-security-red-team", "کێماسیا IDOR دکەڤیتە بن کیژ پۆلێنا OWASP Top 10؟", "Broken Access Control", "Cryptographic Failures", "SSRF", "Logging Failures", "a", "IDOR ڕووددەت دەمێ سێرڤەر پشکنینا خۆدانیێ ناکەت."),
    ("offensive-security-red-team", "بەرێ ئەنجامدانا هەر پشکنینەکا ئاسایشێ (Pentest) مەرجێ ئێکێ چییە؟", "دەستووردانا نڤیسکی و یاسایی ژ خۆدانێ سیستەمی", "تاقیکرن ب شەڤێ", "گوهۆڕینا ناڤێ کۆمپیوتەری", "بکارئینانا براوزەرێ نوی", "a", "پێنتێستینگا ئەخلاقی ب بێ مۆڵەتا نڤیسکی یاسایی نینە."),
    ("professional-ad-cloud-career", "د Windows Security Logs دا Event ID 4625 نیشانا چییە؟", "دروستکرنا فایلەکی", "هەولەکا سەرنەکەفتی یا چوونەژوورێ (Failed Logon)", "ڤەمراندنا کۆمپیوتەری", "دامەزراندنا پرینتەرێ", "b", "Event ID 4625 هەولێن سەرنەکەفتی یێن چوونەژوورێ تۆمار دکەت."),
    ("professional-ad-cloud-career", "بۆچی نابیت کلیلێن نهێنی (API Keys / SECRET_KEY) د ناڤ Frontend یان GitHub دا بن؟", "چونکی فایل مەزن دبیت", "چونکی دێ دزە کەن و هێرشبەر دشێن بکاربینن", "چونکی Python کار ناکەت", "چونکی HTML ڕەد دکەت", "b", "هەمیشە کلیلێن نهێنی د Environment Variables یێن سێرڤەری دا بپارێزە."),
    ("professional-ad-cloud-career", "کیژ باوەرنامە وەک بناغەیا جیهانی یا گشتی بۆ دەستپێکرنا سایبەر سکیوریتی دهێتە ناسین؟", "CompTIA Security+", "Photoshop Basic", "Typing Certificate", "HTML 101", "a", "CompTIA Security+ بناغەیەکا نێودەولەتی یا سەرەکییە."),
]


SEED_PROJECTS = [
    (
        "home-cyber-lab-virtualbox",
        "پرۆژێ ١: ئاڤاکرنا تاقیگەها خۆ یا سایبەر سکیوریتی ل سەر کۆمپیوتەری (Home Lab)",
        "beginner", "foundations",
        "دروستکرنا تۆڕەکا ناڤخۆیی یا جوداکری (Host-Only Network) د ناڤ VirtualBox دا کو ژ Kali Linux و Ubuntu Server پێکدهێت بۆ ڕاهێنانا ڕۆژانە ب شێوێ ١٠٠٪ یاسایی.",
        "١. Oracle VirtualBox دابەزینە.\n٢. Kali Linux و Ubuntu Server دابمەزرینە.\n٣. هەر دووان ب تۆڕا Internal/Host-Only گرێبدە.\n٤. پشکنینا Ping و Nmap د ناڤبەرا وان دا بکە و ڕاپۆرتەکێ بنڤیسە.",
        "ڕاپۆرتەکا کورت یان لینکێ GitHub دگەل IP و ئەنجامێن `nmap -sV` د ناڤ تاقیگەها خۆ دا.",
        100,
    ),
    (
        "windows11-hardening-script",
        "پرۆژێ ٢: سکریپتا PowerShell بۆ بهێزکرنا Windows 11 Pro (Blue Team)",
        "intermediate", "defensive",
        "نڤیسینا سکریپتەکا PowerShell کو ڕەوشا Firewall، BitLocker، پۆرتێن ڤەکری و Windows Defender دپشکنیت و ڕاپۆرتا ئاسایشێ دروست دکەت.",
        "١. فەرمانێن Get-NetFirewallProfile و Get-NetTCPConnection تێکەل بکە.\n٢. پشکنینا Defender RealTimeProtection زێدە بکە.\n٣. ئەنجامان ب فایلا CSV یان HTML خەزن بکە.",
        "لینکێ سکریپتێ یان کورتەیا کۆدی دگەل ئەنجامێن پشکنینێ.",
        120,
    ),
    (
        "python-soc-log-analyzer",
        "پرۆژێ ٣: دروستکرنا ئامرازەکێ Python بۆ ئاشکراکرنا هێرشێن SSH Brute-Force",
        "intermediate", "defensive",
        "نڤیسینا بەرنامەکێ Python کو فایلێن auth.log دخوینیت، هەر IPـەکێ پتر ژ ٥ هەولێن شاش د دەقیقەکێ دا کرن دیار دکەت و لیستا بلۆککرنێ بۆ UFW دروست دکەت.",
        "١. Regex بنڤیسە بۆ دەرئینانا IP ژ ڕێزێن Failed password.\n٢. ژمارا هەولێن هەر IP ب Dictionary بژمێرە.\n٣. هەر IPـەکێ ژ سنوری دەرباز بوو فەرمانا `sudo ufw deny from <IP>` نیشان بدە.",
        "لینکێ پرۆژەی ل سەر GitHub یان کورتەیا کۆد و ئەنجامان.",
        140,
    ),
    (
        "owasp-security-audit-report",
        "پرۆژێ ٤: نڤیسینا ڕاپۆرتا پشکنینا ئاسایشا وێب ئەپەکی (Professional Pentest Report)",
        "advanced", "offensive",
        "ل سەر بناغێ ئەنجامێن تاقیگەها SQLi و Hardening د مالپەڕێ مە دا، ڕاپۆرتەکا پرۆفێشناڵ بنڤیسە کو تێدا Executive Summary، مەترسی (CVSS)، سەلماندن (PoC) و چارەسەریا کۆدی هەبیت.",
        "١. هەر کێماسیەکێ ب ناڤێ OWASP پۆلێن بکە.\n٢. نموونەیا کۆدێ لاواز و کۆدێ پاراستی بەراورد بکە.\n٣. پێشنیارێن پێشخستنا پاراستنێ ب ڕێزبەندی بنڤیسە.",
        "ڕاپۆرتا تەمام یان لینکێ PDF/Markdown.",
        160,
    ),
]


SEED_PRICING = [
    (
        "پلانا دەستپێک (خۆڕایی)",
        0,
        "هەتا هەتایێ",
        "باشترین بۆ دەستپێکێ",
        "کۆرسێن قۆناغا بن سفرێ و بناغێن سایبەر سکیوریتی\nتاقیگەها لینوکس و ئامرازێن Hash/Subnet\nئەزموونێن بناغەیی و تۆمارکرنا XP\nدەستگەهشتن ب OMAR IT AI",
        0, 1, 1,
    ),
    (
        "پلانا OMAR IT PRO",
        35000,
        "هەیڤانە (دینارێ عێراقی)",
        "پڕفرۆشترین",
        "هەمی کۆرسێن Blue Team، Red Team و پرۆفێشناڵ\nهەمی تاقیگەهێن SQLi، SOC Forensics و CTF\nپرۆژێن پراکتیکی دگەل پێداچوونێ\nOMAR IT AI ب سنورێ زێدەتر و پشتگیریا ڕاستەوخۆ",
        1, 1, 2,
    ),
    (
        "پلانا کۆمپانی و تیمان",
        120000,
        "هەیڤانە (بۆ ٥ ئەندامان)",
        "بۆ تیمان",
        "ڕاهێنانا تەمام یا کارمەندێن IT و SOC\nتاقیگەهێن تایبەت ب کۆمپانیێ ڤە\nڕاپۆرتێن پێشکەفتنا تیمێ\nڕاوێژکاریا ئاسایشا تۆڕ و سێرڤەران ژ لایێ OMAR IT",
        0, 1, 3,
    ),
]


SEED_ANNOUNCEMENTS = [
    (
        "ب خێر هاتی بۆ ئەکادیمیا OMAR IT Cyber Academy!",
        "تاقیگەها سایبەر سکیوریتی، پرۆژێن پراکتیکی و یاریدەدەرێ زیرەک OMAR IT AI نوکە ب تەمامی کارانە. ژ قۆناغا بن سفرێ دەستپێبکە!",
        "/courses",
        1,
    ),
]


SEED_SETTINGS = {
    "site_title": "OMAR IT Cyber Academy",
    "site_tagline": "ئەکادیمیا فێربوونا سایبەر سکیوریتی ژ بن سفرێ تا پرۆفێشناڵ — ب کوردی بەهدینی",
    "contact_location": "دهۆک — هەرێما کوردستانا عێراقێ",
    "contact_email": "contact@omarit.local",
    "ai_enabled": "true",
    "ai_model": Config.DEFAULT_AI_MODEL,
    "ai_system_prompt": DEFAULT_SYSTEM_PROMPT,
    "ai_daily_limit": "40",
}


def init_db(db_path: str = None):
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        now = datetime.now(timezone.utc).isoformat()

        # Bootstrap admin if none exists
        if not conn.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1").fetchone():
            conn.execute(
                """
                INSERT INTO users (username, full_name, email, password_hash, role, xp, is_active, created_at)
                VALUES (?, ?, ?, ?, 'admin', 0, 1, ?)
                """,
                (
                    Config.ADMIN_USERNAME,
                    Config.ADMIN_FULL_NAME,
                    Config.ADMIN_EMAIL.lower(),
                    hash_password(Config.ADMIN_PASSWORD),
                    now,
                ),
            )

        # Seed site settings
        for k, v in SEED_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO site_settings (key, value, updated_at) VALUES (?, ?, ?)",
                (k, v, now),
            )

        # Seed courses
        if conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
            for slug, title, desc, level, track, img, price_iqd, order in SEED_COURSES:
                conn.execute(
                    """
                    INSERT INTO courses (slug, title, description, level, track, image_url, price_iqd, sort_order, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, title, desc, level, track, img, price_iqd, order, now),
                )

        course_map = {r["slug"]: r["id"] for r in conn.execute("SELECT id, slug FROM courses").fetchall()}

        # Seed lessons
        if conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] == 0:
            for c_slug, slug, title, summary, html, cmds, diag, dur, xp, order in SEED_LESSONS:
                cid = course_map.get(c_slug)
                if cid:
                    conn.execute(
                        """
                        INSERT INTO lessons
                        (course_id, slug, title, summary, content_html, commands_text, diagram_url, duration_min, xp_reward, sort_order, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (cid, slug, title, summary, html, cmds, diag, dur, xp, order, now),
                    )

        # Seed labs
        if conn.execute("SELECT COUNT(*) FROM labs").fetchone()[0] == 0:
            for slug, title, cat, diff, ltype, scen, hints, fhash, xp in SEED_LABS:
                conn.execute(
                    """
                    INSERT INTO labs
                    (slug, title, category, difficulty, lab_type, scenario, hints, flag_hash, xp_reward, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, title, cat, diff, ltype, scen, hints, fhash, xp, now),
                )

        # Seed quizzes
        if conn.execute("SELECT COUNT(*) FROM quiz_questions").fetchone()[0] == 0:
            for c_slug, q, a, b, c, d, corr, exp in SEED_QUIZZES:
                cid = course_map.get(c_slug)
                if cid:
                    conn.execute(
                        """
                        INSERT INTO quiz_questions
                        (course_id, question, option_a, option_b, option_c, option_d, correct_option, explanation)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (cid, q, a, b, c, d, corr, exp),
                    )

        # Seed projects
        if conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0:
            for slug, title, diff, track, desc, steps, deliv, xp in SEED_PROJECTS:
                conn.execute(
                    """
                    INSERT INTO projects (slug, title, difficulty, track, description, steps_text, deliverable, xp_reward, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, title, diff, track, desc, steps, deliv, xp, now),
                )

        # Seed pricing plans
        if conn.execute("SELECT COUNT(*) FROM pricing_plans").fetchone()[0] == 0:
            for name, price, cycle, badge, feats, feat_flag, act, order in SEED_PRICING:
                conn.execute(
                    """
                    INSERT INTO pricing_plans (name, price_iqd, billing_cycle, badge, features_text, is_featured, is_active, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (name, price, cycle, badge, feats, feat_flag, act, order),
                )

        # Seed announcements
        if conn.execute("SELECT COUNT(*) FROM announcements").fetchone()[0] == 0:
            for title, body, link, act in SEED_ANNOUNCEMENTS:
                conn.execute(
                    "INSERT INTO announcements (title, body, link_url, is_active, created_at) VALUES (?, ?, ?, ?, ?)",
                    (title, body, link, act, now),
                )

        conn.commit()
    finally:
        conn.close()
