"""
OMAR IT Cyber Academy - Real Backend Cybersecurity Lab Engine.
Executes isolated virtual filesystem commands, ephemeral in-memory SQLi sandbox,
Blue Team SOC log investigation, and live security utilities (Hash, Codec, Entropy, Subnet).
"""
import base64
import hashlib
import ipaddress
import math
import shlex
import sqlite3
import urllib.parse

VIRTUAL_FS = {
    "/home/student/readme.txt": (
        "ب خێر هاتی بۆ تاقیگەها لینوکس یا OMAR IT!\n"
        "فەرمانێن وەک ls -la, cd, cat, find, grep, nmap, curl بکاربینە.\n"
        "فایلێن تاقیگەهێ د ناڤ /var/backups و /etc/omar-app دا نە."
    ),
    "/home/student/notes.txt": (
        "Lab Checklist:\n"
        "1. Check hidden files in /var/backups\n"
        "2. Scan lab host 10.10.20.5 with nmap\n"
        "3. Audit permissions in /etc/omar-app"
    ),
    "/var/backups/.secret_flag.txt": (
        "CONGRATULATIONS! تە فایلێ ڤەشارتی د لینوکس دا دیت!\n"
        "FLAG: OMARIT{l1nux_f0r3ns1cs_m4st3r}"
    ),
    "/var/log/auth.log": (
        "Dec 24 08:11:02 omar-srv sshd[1402]: Accepted publickey for student from 10.10.20.2 port 51204 ssh2\n"
        "Dec 24 08:14:10 omar-srv sshd[1499]: Failed password for root from 185.220.101.44 port 44102 ssh2\n"
        "Dec 24 08:14:11 omar-srv sshd[1501]: Failed password for root from 185.220.101.44 port 44105 ssh2\n"
        "Dec 24 08:14:12 omar-srv sshd[1503]: Failed password for admin from 185.220.101.44 port 44109 ssh2\n"
        "Dec 24 08:15:00 omar-srv fail2ban[992]: [sshd] Ban 185.220.101.44"
    ),
    "/etc/omar-app/audit.conf": (
        "# OMAR IT Lab Hardening Audit File\n"
        "# WARNING: Insecure permission detected (-rw-rw-rw- 666)!\n"
        "# Fix: chmod 600 /etc/omar-app/audit.conf\n"
        "APP_ENV=lab_staging\n"
        "ADMIN_AUDIT_FLAG=OMARIT{l34st_pr1v1l3g3_h4rd3n1ng}"
    ),
    "/etc/passwd": (
        "root:x:0:0:root:/root:/bin/bash\n"
        "student:x:1000:1000:OMAR IT Student:/home/student:/bin/bash\n"
        "www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin"
    ),
}

VIRTUAL_DIRS = {"/", "/home", "/home/student", "/var", "/var/backups", "/var/log", "/etc", "/etc/omar-app"}


def _norm_path(cwd: str, target: str) -> str:
    if not target or target == "~":
        return "/home/student"
    raw = target if target.startswith("/") else cwd.rstrip("/") + "/" + target
    parts = []
    for p in raw.split("/"):
        if not p or p == ".":
            continue
        if p == "..":
            if parts:
                parts.pop()
        else:
            parts.append(p)
    return "/" + "/".join(parts)


def execute_terminal_command(command: str, cwd: str = "/home/student") -> dict:
    cmd_str = (command or "").strip()
    if cwd not in VIRTUAL_DIRS:
        cwd = "/home/student"
    if not cmd_str:
        return {"output": "", "cwd": cwd}
    try:
        tokens = shlex.split(cmd_str)
    except ValueError as e:
        return {"output": f"Syntax error: {e}", "cwd": cwd}

    cmd = tokens[0].lower()
    args = tokens[1:]

    if cmd == "help":
        return {
            "output": (
                "فەرمانێن بەردەست د تاقیگەها OMAR IT:\n"
                "  whoami | id | uname -a | pwd\n"
                "  ls [-la] [path] | cd [dir] | cat <file>\n"
                "  find <dir> -name <pattern> | grep <word> <file>\n"
                "  nmap -sV 10.10.20.5 | curl http://10.10.20.5:8080/status\n"
                "  ss -tulnp | ufw status | ps aux | clear"
            ),
            "cwd": cwd,
        }
    if cmd == "clear":
        return {"output": "__CLEAR__", "cwd": cwd}
    if cmd == "whoami":
        return {"output": "student", "cwd": cwd}
    if cmd == "id":
        return {"output": "uid=1000(student) gid=1000(student) groups=1000(student),27(cyberlab)", "cwd": cwd}
    if cmd == "uname":
        return {"output": "Linux omar-cyberlab 6.6.0-kali-amd64 #1 SMP x86_64 GNU/Linux", "cwd": cwd}
    if cmd == "pwd":
        return {"output": cwd, "cwd": cwd}
    if cmd == "cd":
        dest = _norm_path(cwd, args[0] if args else "~")
        if dest in VIRTUAL_DIRS:
            return {"output": "", "cwd": dest}
        return {"output": f"bash: cd: {args[0] if args else '~'}: No such file or directory", "cwd": cwd}
    if cmd == "ls":
        show_all = any("a" in a for a in args if a.startswith("-"))
        long_fmt = any("l" in a for a in args if a.startswith("-"))
        path_args = [a for a in args if not a.startswith("-")]
        target = _norm_path(cwd, path_args[0]) if path_args else cwd
        if target in VIRTUAL_FS:
            name = target.split("/")[-1]
            perm = "-rw-rw-rw-" if "audit.conf" in target else "-rw-r--r--"
            return {"output": f"{perm} 1 student cyberlab {len(VIRTUAL_FS[target])} Dec 24 {name}" if long_fmt else name, "cwd": cwd}
        if target not in VIRTUAL_DIRS:
            return {"output": f"ls: cannot access '{target}': No such file or directory", "cwd": cwd}
        prefix = target.rstrip("/") + "/"
        entries = set()
        for d in VIRTUAL_DIRS:
            if d != target and d.startswith(prefix):
                entries.add((d[len(prefix):].split("/")[0], True))
        for fpath in VIRTUAL_FS:
            if fpath.startswith(prefix) and "/" not in fpath[len(prefix):]:
                entries.add((fpath[len(prefix):], False))
        lines = []
        for name, is_dir in sorted(entries):
            if name.startswith(".") and not show_all:
                continue
            if long_fmt:
                if is_dir:
                    lines.append(f"drwxr-xr-x 2 root root      4096 Dec 24 08:00 {name}/")
                else:
                    full = prefix + name
                    perm = "-rw-rw-rw-" if "audit.conf" in full else "-rw-r--r--"
                    lines.append(f"{perm} 1 student cyberlab {len(VIRTUAL_FS.get(full, '')):5d} Dec 24 08:00 {name}")
            else:
                lines.append(name + ("/" if is_dir else ""))
        return {"output": "\n".join(lines) if lines else "(empty directory)", "cwd": cwd}
    if cmd in ("cat", "head", "tail"):
        path_args = [a for a in args if not a.startswith("-")]
        if not path_args:
            return {"output": f"{cmd}: missing file operand", "cwd": cwd}
        target = _norm_path(cwd, path_args[0])
        if target not in VIRTUAL_FS:
            return {"output": f"{cmd}: {path_args[0]}: No such file or directory", "cwd": cwd}
        content = VIRTUAL_FS[target]
        if cmd == "head":
            content = "\n".join(content.splitlines()[:5])
        elif cmd == "tail":
            content = "\n".join(content.splitlines()[-5:])
        return {"output": content, "cwd": cwd}
    if cmd == "grep":
        clean_args = [a for a in args if not a.startswith("-")]
        if len(clean_args) < 2:
            return {"output": "Usage: grep <pattern> <file>", "cwd": cwd}
        pat = clean_args[0].lower()
        target = _norm_path(cwd, clean_args[1])
        if target not in VIRTUAL_FS:
            return {"output": f"grep: {clean_args[1]}: No such file or directory", "cwd": cwd}
        matches = [ln for ln in VIRTUAL_FS[target].splitlines() if pat in ln.lower()]
        return {"output": "\n".join(matches) if matches else "(no matches found)", "cwd": cwd}
    if cmd == "find":
        root = _norm_path(cwd, args[0]) if args and not args[0].startswith("-") else cwd
        pat = ""
        if "-name" in args:
            idx = args.index("-name")
            if idx + 1 < len(args):
                pat = args[idx + 1].replace("*", "").lower()
        found = [
            fp for fp in sorted(VIRTUAL_FS.keys())
            if (root == "/" or fp.startswith(root.rstrip("/") + "/")) and (not pat or pat in fp.split("/")[-1].lower())
        ]
        return {"output": "\n".join(found) if found else "(no files found)", "cwd": cwd}
    if cmd == "nmap":
        target = args[-1] if args else ""
        if target in ("10.10.20.5", "127.0.0.1", "localhost"):
            return {
                "output": (
                    f"Starting Nmap 7.95 [OMAR IT Authorized Lab]\n"
                    f"Nmap scan report for {target}\n"
                    f"Host is up (0.0012s latency).\n"
                    f"PORT     STATE SERVICE VERSION\n"
                    f"22/tcp   open  ssh     OpenSSH 9.6p1 Ubuntu\n"
                    f"443/tcp  open  https   nginx 1.24.0 (TLS 1.3)\n"
                    f"8080/tcp open  http    OMAR-Lab-Status-Server (exposed endpoint: /status)"
                ),
                "cwd": cwd,
            }
        return {"output": "بتنێ ئایپیێن ناڤخۆیی یێن تاقیگەهێ ڕێپێداینە: nmap -sV 10.10.20.5", "cwd": cwd}
    if cmd == "curl":
        url = args[-1] if args else ""
        if "10.10.20.5:8080/status" in url:
            return {
                "output": (
                    "HTTP/1.1 200 OK\nContent-Type: application/json\n\n"
                    '{"service":"internal-monitor","exposed":true,"fix":"Bind to 127.0.0.1 & UFW deny 8080","flag":"OMARIT{nm4p_p0rt_d1sc0v3ry_pr0}"}'
                ),
                "cwd": cwd,
            }
        return {"output": "بۆ تاقیگەهێ فەرمانا `curl http://10.10.20.5:8080/status` تاقی بکە.", "cwd": cwd}
    if cmd in ("ss", "netstat"):
        return {
            "output": "Netid State  Local Address:Port  Process\ntcp   LISTEN 0.0.0.0:22          sshd\ntcp   LISTEN 0.0.0.0:443         nginx\ntcp   LISTEN 0.0.0.0:8080        python3 (internal-status)",
            "cwd": cwd,
        }
    if cmd == "ufw":
        return {"output": "Status: active\n22/tcp LIMIT Anywhere\n443/tcp ALLOW Anywhere\n8080/tcp ALLOW Anywhere # Exposed!", "cwd": cwd}
    if cmd == "ps":
        return {"output": "USER PID COMMAND\nroot 1 /sbin/init\nroot 412 /usr/sbin/sshd -D\nwww-data 720 nginx\nstudent 1105 /bin/bash", "cwd": cwd}
    return {"output": f"bash: {cmd}: command not found (بنڤیسە 'help')", "cwd": cwd}


def run_sqli_sandbox(username: str, password: str, mode: str = "vulnerable") -> dict:
    mem = sqlite3.connect(":memory:")
    mem.row_factory = sqlite3.Row
    try:
        mem.execute("CREATE TABLE sandbox_users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT, secret_note TEXT)")
        mem.executemany(
            "INSERT INTO sandbox_users (username, password, role, secret_note) VALUES (?, ?, ?, ?)",
            [
                ("admin", "Sup3r$ecret#LabPass99!", "admin", "FLAG: OMARIT{sql_1nj3ct10n_p4r4m3t3r1z3d_f1x}"),
                ("ahmad", "student123", "student", "ئەکاونتێ قوتابیێ تاقیگەهێ."),
                ("sara", "blueTeam2026", "analyst", "هەمیشە Parameterized Query بکاربینە."),
            ],
        )
        if mode == "secure":
            sql = "SELECT id, username, role, secret_note FROM sandbox_users WHERE username = ? AND password = ?"
            row = mem.execute(sql, (username, password)).fetchone()
            return {
                "mode": "secure",
                "success": bool(row),
                "executed_sql": f"{sql} -- Params: ({username!r}, '***')",
                "user": dict(row) if row else None,
                "message": "چوونەژوور ب سەرکەفتی (پاراستی)." if row else "دۆخێ پاراستی: هێرشا SQL Injection ب تەمامی هاتە بلۆککرن!",
            }
        sql = f"SELECT id, username, role, secret_note FROM sandbox_users WHERE username = '{username}' AND password = '{password}'"
        try:
            row = mem.execute(sql).fetchone()
        except sqlite3.Error as err:
            return {"mode": "vulnerable", "success": False, "executed_sql": sql, "user": None, "message": f"SQLite Syntax Error (نیشانا SQLi): {err}"}
        return {
            "mode": "vulnerable",
            "success": bool(row),
            "executed_sql": sql,
            "user": dict(row) if row else None,
            "message": "تە چوونەژوور تێپەڕاند د دۆخێ لاواز دا! نوکە دۆخێ پاراستی تاقی بکە." if row else "چوونەژوور سەرنەکەفت. پەیلۆدا `admin' --` تاقی بکە.",
        }
    finally:
        mem.close()


SOC_LOG_ENTRIES = [
    {"ts": "2026-12-24 09:01:12", "service": "nginx", "level": "INFO", "ip": "10.0.1.15", "msg": "GET /courses HTTP/1.1 200 OK"},
    {"ts": "2026-12-24 09:02:04", "service": "nginx", "level": "INFO", "ip": "10.0.1.22", "msg": "GET /labs HTTP/1.1 200 OK"},
    {"ts": "2026-12-24 09:04:18", "service": "sshd", "level": "WARN", "ip": "185.220.101.44", "msg": "Failed password for root port 53110 ssh2"},
    {"ts": "2026-12-24 09:04:19", "service": "sshd", "level": "WARN", "ip": "185.220.101.44", "msg": "Failed password for root port 53112 ssh2"},
    {"ts": "2026-12-24 09:04:22", "service": "sshd", "level": "ALERT", "ip": "185.220.101.44", "msg": "Failed password for invalid user ubnt (Brute-Force Pattern)"},
    {"ts": "2026-12-24 09:06:11", "service": "nginx", "level": "ALERT", "ip": "185.220.101.44", "msg": "GET /api/courses?q=' UNION SELECT username,password FROM users-- HTTP/1.1 403 BLOCKED"},
    {"ts": "2026-12-24 09:06:14", "service": "nginx", "level": "ALERT", "ip": "185.220.101.44", "msg": "GET /../../etc/passwd HTTP/1.1 400 BAD REQUEST"},
    {"ts": "2026-12-24 09:06:16", "service": "waf", "level": "CRITICAL", "ip": "185.220.101.44", "msg": "Auto-blocked source IP after SQLi + Path Traversal signatures"},
]


def get_soc_logs(query: str = "", level: str = "") -> list:
    q = (query or "").strip().lower()
    lvl = (level or "").strip().upper()
    return [
        e for e in SOC_LOG_ENTRIES
        if (not lvl or e["level"] == lvl)
        and (not q or q in f"{e['ts']} {e['service']} {e['level']} {e['ip']} {e['msg']}".lower())
    ]


def verify_soc_investigation(attacker_ip: str, attack_type: str) -> dict:
    ip_clean = (attacker_ip or "").strip()
    atk_clean = (attack_type or "").strip().lower()
    if ip_clean == "185.220.101.44" and any(v in atk_clean for v in ("brute-force", "brute force", "sqli", "sql injection", "path traversal")):
        return {"verified": True, "flag": "OMARIT{blu3_t34m_s0c_d3t3ct1v3}", "message": "ئافەرین شڕۆڤەکارێ Blue Team! IP و جۆرێ هێرشێ دروستن."}
    return {"verified": False, "flag": None, "message": "زانیاری نەدروستن. لۆگێن ALERT و CRITICAL ب هوربینی بخوینە."}


def run_security_tool(tool_name: str, payload: dict) -> dict:
    tool = (tool_name or "").strip().lower()
    if tool == "hash":
        text = payload.get("text", "")
        if not text:
            return {"error": "تێکستەکێ بنڤیسە."}
        b = text.encode("utf-8")
        return {
            "md5": hashlib.md5(b).hexdigest(),
            "sha1": hashlib.sha1(b).hexdigest(),
            "sha256": hashlib.sha256(b).hexdigest(),
            "sha512": hashlib.sha512(b).hexdigest(),
            "note": "بۆ پاسۆردان هەمیشە PBKDF2/bcrypt/Argon2 بکاربینە نەک MD5.",
        }
    if tool == "codec":
        action = (payload.get("action") or "b64_decode").lower()
        text = payload.get("text", "")
        if not text:
            return {"error": "تێکستەکێ بنڤیسە."}
        try:
            if action == "b64_encode":
                res = base64.b64encode(text.encode("utf-8")).decode("ascii")
            elif action == "b64_decode":
                res = base64.b64decode(text.strip()).decode("utf-8", errors="replace")
            elif action == "hex_encode":
                res = text.encode("utf-8").hex()
            elif action == "hex_decode":
                res = bytes.fromhex(text.strip()).decode("utf-8", errors="replace")
            elif action == "url_encode":
                res = urllib.parse.quote(text, safe="")
            elif action == "url_decode":
                res = urllib.parse.unquote(text)
            else:
                return {"error": "کردار نەدروستە."}
            return {"result": res, "action": action}
        except Exception as e:
            return {"error": f"شاشی: {e}"}
    if tool == "password":
        pw = payload.get("password", "")
        if not pw:
            return {"error": "پاسۆردەکێ تاقیکرنێ بنڤیسە."}
        pool = (26 if any(c.islower() for c in pw) else 0) + (26 if any(c.isupper() for c in pw) else 0) + (10 if any(c.isdigit() for c in pw) else 0) + (33 if any(not c.isalnum() for c in pw) else 0)
        entropy = round(len(pw) * math.log2(max(pool, 1)), 2)
        rating = "گەلەک لاواز" if entropy < 36 else ("ناڤەند" if entropy < 55 else ("بهێز" if entropy < 75 else "گەلەک بهێز"))
        tips = []
        if len(pw) < 12:
            tips.append("کێمتر نەبیت ژ ١٢ پیتان.")
        if not any(c.isupper() for c in pw):
            tips.append("پیتێن مەزن زێدە بکە.")
        if not any(c.isdigit() for c in pw):
            tips.append("ژماران زێدە بکە.")
        if not any(not c.isalnum() for c in pw):
            tips.append("هێمایێن تایبەت (!@#$) زێدە بکە.")
        return {"length": len(pw), "entropy_bits": entropy, "rating": rating, "tips": tips or ["پاسۆردەکێ بهێزە!"]}
    if tool == "subnet":
        cidr = (payload.get("cidr") or "").strip()
        try:
            net = ipaddress.ip_network(cidr, strict=False)
            usable = max(net.num_addresses - 2, 0) if net.version == 4 and net.prefixlen < 31 else net.num_addresses
            return {
                "cidr": str(net),
                "network_address": str(net.network_address),
                "broadcast_address": str(net.broadcast_address),
                "netmask": str(net.netmask),
                "usable_hosts": usable,
                "is_private": net.is_private,
            }
        except ValueError as e:
            return {"error": f"فۆرماتا CIDR نەدروستە: {e}"}
    return {"error": "ئامراز نەهاتە دیتن."}
