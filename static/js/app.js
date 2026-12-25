/* OMAR IT Cyber Academy - Full-Stack Frontend Controller (Zero External Dependencies) */
(function () {
  "use strict";

  function showToast(msg, type = "info") {
    const c = document.getElementById("toast-container");
    if (!c) return;
    const el = document.createElement("div");
    el.className = "toast " + (type === "error" ? "error" : type === "success" ? "success" : "");
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function esc(str) {
    return String(str ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
  }

  async function api(url, opts = {}) {
    const isForm = opts.body instanceof FormData;
    const headers = isForm ? {} : { "Content-Type": "application/json" };
    const res = await fetch(url, { credentials: "same-origin", ...opts, headers: { ...headers, ...(opts.headers || {}) } });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "شاشیەک ڕویدا (" + res.status + ")");
    return data;
  }

  // Mobile Menu
  const menuBtn = document.getElementById("menuToggle");
  const navLinks = document.getElementById("navLinks");
  if (menuBtn && navLinks) menuBtn.addEventListener("click", () => navLinks.classList.toggle("open"));

  // Tabs
  document.querySelectorAll(".tabs").forEach((bar) => {
    const btns = bar.querySelectorAll(".tab-btn");
    btns.forEach((btn) => {
      btn.addEventListener("click", () => {
        btns.forEach((b) => {
          b.classList.remove("active");
          const p = document.getElementById(b.dataset.tab);
          if (p) p.classList.remove("active");
        });
        btn.classList.add("active");
        const activePanel = document.getElementById(btn.dataset.tab);
        if (activePanel) activePanel.classList.add("active");
      });
    });
  });

  // Logout
  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      try { await api("/api/auth/logout", { method: "POST" }); window.location.href = "/"; }
      catch (e) { showToast(e.message, "error"); }
    });
  }

  // Auth Forms
  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(loginForm);
      try {
        const res = await api("/api/auth/login", { method: "POST", body: JSON.stringify({ identifier: fd.get("identifier"), password: fd.get("password") }) });
        showToast(res.message, "success");
        window.location.href = loginForm.dataset.next || "/dashboard";
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(registerForm);
      try {
        const res = await api("/api/auth/register", { method: "POST", body: JSON.stringify({ full_name: fd.get("full_name"), username: fd.get("username"), email: fd.get("email"), password: fd.get("password") }) });
        showToast(res.message, "success");
        window.location.href = registerForm.dataset.next || "/dashboard";
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Lesson Complete Toggle
  const toggleBtn = document.getElementById("toggleCompleteBtn");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", async () => {
      try {
        const res = await api(`/api/lessons/${toggleBtn.dataset.lessonId}/toggle-complete`, { method: "POST" });
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 650);
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Inline Lesson OMAR IT AI Form
  const inlineAiForm = document.getElementById("inlineAiForm");
  if (inlineAiForm) {
    inlineAiForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(inlineAiForm);
      const ansBox = document.getElementById("inlineAiAnswer");
      ansBox.textContent = "OMAR IT AI یێ هزر دکەت...";
      try {
        const res = await api("/api/ai/chat", { method: "POST", body: JSON.stringify({ question: fd.get("question"), lesson_id: Number(inlineAiForm.dataset.lessonId) }) });
        ansBox.textContent = res.answer;
        inlineAiForm.reset();
      } catch (err) {
        ansBox.textContent = "";
        showToast(err.message, "error");
      }
    });
  }

  // Full OMAR IT AI Tutor Page
  const aiChatForm = document.getElementById("aiChatForm");
  if (aiChatForm) {
    const chatBox = document.getElementById("aiChatBox");
    const qInput = document.getElementById("aiQuestionInput");
    const lessonSel = document.getElementById("aiLessonContext");
    const sendBtn = document.getElementById("aiSendBtn");

    document.querySelectorAll(".ai-quick-q").forEach((b) => {
      b.addEventListener("click", () => { if (qInput) { qInput.value = b.dataset.q; qInput.focus(); } });
    });

    aiChatForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = qInput.value.trim();
      if (!q) return;
      const uDiv = document.createElement("div");
      uDiv.className = "chat-msg user";
      uDiv.innerHTML = "<strong>تۆ</strong>" + esc(q);
      chatBox.appendChild(uDiv);
      chatBox.scrollTop = chatBox.scrollHeight;
      qInput.value = "";
      sendBtn.disabled = true;

      const waitDiv = document.createElement("div");
      waitDiv.className = "chat-msg ai";
      waitDiv.innerHTML = "<strong>OMAR IT AI</strong>چاڤەڕێ بە...";
      chatBox.appendChild(waitDiv);
      chatBox.scrollTop = chatBox.scrollHeight;

      try {
        const res = await api("/api/ai/chat", { method: "POST", body: JSON.stringify({ question: q, lesson_id: lessonSel && lessonSel.value ? Number(lessonSel.value) : null }) });
        let refHtml = "";
        if (res.references && res.references.length) {
          refHtml = '<div style="margin-top:8px;padding-top:6px;border-top:1px solid var(--border);font-size:0.82rem;">وانێن پەیوەندیدار: ' +
            res.references.map((r) => `<a href="${esc(r.url)}">${esc(r.title)}</a>`).join(" • ") + "</div>";
        }
        waitDiv.innerHTML = "<strong>OMAR IT AI</strong>" + esc(res.answer) + refHtml;
      } catch (err) {
        waitDiv.remove();
        showToast(err.message, "error");
      } finally {
        sendBtn.disabled = false;
        chatBox.scrollTop = chatBox.scrollHeight;
      }
    });
  }

  // Notes CRUD (Lesson & Dashboard)
  function bindNoteForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return;
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      const payload = { title: fd.get("title"), body: fd.get("body") };
      if (form.dataset.lessonId) payload.lesson_id = Number(form.dataset.lessonId);
      try {
        const res = await api("/api/notes", { method: "POST", body: JSON.stringify(payload) });
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 500);
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  bindNoteForm("lessonNoteForm");
  bindNoteForm("dashNoteForm");

  document.addEventListener("click", async (e) => {
    const delBtn = e.target.closest(".delete-note-btn");
    if (delBtn) {
      if (!confirm("ئەرێ تۆ دڵنیای ژ ژێبرنا ڤێ تێبینیێ؟")) return;
      try {
        const res = await api(`/api/notes/${delBtn.dataset.id}`, { method: "DELETE" });
        showToast(res.message, "success");
        const card = document.querySelector(`[data-note-card="${delBtn.dataset.id}"]`);
        if (card) card.remove();
      } catch (err) { showToast(err.message, "error"); }
    }
    const editBtn = e.target.closest(".edit-note-btn");
    if (editBtn) {
      const newTitle = prompt("سەردێڕێ نوی:", editBtn.dataset.title);
      if (newTitle === null) return;
      const newBody = prompt("ناڤەرۆکا نوی:", editBtn.dataset.body);
      if (newBody === null) return;
      try {
        const res = await api(`/api/notes/${editBtn.dataset.id}`, { method: "PUT", body: JSON.stringify({ title: newTitle, body: newBody }) });
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 500);
      } catch (err) { showToast(err.message, "error"); }
    }
  });

  // Profile Update
  const profileForm = document.getElementById("profileForm");
  if (profileForm) {
    profileForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(profileForm);
      try {
        const res = await api("/api/auth/profile", { method: "PUT", body: JSON.stringify({ full_name: fd.get("full_name"), current_password: fd.get("current_password"), new_password: fd.get("new_password") }) });
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 700);
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Projects Submission
  document.querySelectorAll(".project-submit-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      try {
        const res = await api(`/api/projects/${form.dataset.projectId}/submit`, { method: "POST", body: JSON.stringify({ submission_url: fd.get("submission_url"), notes: fd.get("notes") }) });
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 700);
      } catch (err) { showToast(err.message, "error"); }
    });
  });

  // Cyber Lab: Terminal
  const termForm = document.getElementById("terminalForm");
  if (termForm) {
    let cwd = "/home/student";
    const out = document.getElementById("terminalOutput");
    const inp = document.getElementById("terminalInput");
    const cwdLbl = document.getElementById("termCwd");
    const promptLbl = document.getElementById("termPrompt");
    termForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const cmd = inp.value.trim();
      if (!cmd) return;
      inp.value = "";
      try {
        const res = await api("/api/labs/terminal", { method: "POST", body: JSON.stringify({ command: cmd, cwd }) });
        cwd = res.cwd || cwd;
        cwdLbl.textContent = cwd;
        promptLbl.textContent = `student@omar-lab:${cwd === "/home/student" ? "~" : cwd}$`;
        if (res.output === "__CLEAR__") { out.textContent = ""; return; }
        out.textContent += `\n$ ${cmd}\n${res.output}`;
        out.scrollTop = out.scrollHeight;
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Cyber Lab: SQLi Sandbox
  const sqliForm = document.getElementById("sqliForm");
  if (sqliForm) {
    sqliForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(sqliForm);
      try {
        const res = await api("/api/labs/sqli", { method: "POST", body: JSON.stringify({ mode: fd.get("mode"), username: fd.get("username"), password: fd.get("password") }) });
        const box = document.getElementById("sqliResult");
        box.innerHTML = `<div style="margin-bottom:10px;font-weight:700;color:${res.success ? "#34d399" : "#fb7185"};">${esc(res.message)}</div>` +
          `<pre><code>${esc(res.executed_sql)}</code></pre>` +
          (res.user ? `<div class="card" style="background:var(--surface-2);padding:12px;margin-top:10px;"><strong>User:</strong> ${esc(res.user.username)} (${esc(res.user.role)})<br><strong>Secret:</strong> <code>${esc(res.user.secret_note)}</code></div>` : "");
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Cyber Lab: SOC Logs & Verify
  const socFilterForm = document.getElementById("socFilterForm");
  if (socFilterForm) {
    socFilterForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = encodeURIComponent(document.getElementById("socQuery").value);
      const lvl = encodeURIComponent(document.getElementById("socLevel").value);
      try {
        const res = await api(`/api/labs/soc-logs?q=${q}&level=${lvl}`);
        document.getElementById("socLogsBody").innerHTML = res.logs.map((lg) =>
          `<tr><td style="direction:ltr;">${esc(lg.ts)}</td><td><code>${esc(lg.service)}</code></td><td><span class="badge ${["ALERT","CRITICAL"].includes(lg.level) ? "badge-offensive" : lg.level === "WARN" ? "badge-professional" : "badge-foundations"}">${esc(lg.level)}</span></td><td style="direction:ltr;"><code>${esc(lg.ip)}</code></td><td style="direction:ltr;text-align:left;font-family:monospace;font-size:0.84rem;">${esc(lg.msg)}</td></tr>`
        ).join("") || '<tr><td colspan="5">چو لۆگ نەهاتنە دیتن.</td></tr>';
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  const socVerifyForm = document.getElementById("socVerifyForm");
  if (socVerifyForm) {
    socVerifyForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(socVerifyForm);
      try {
        const res = await api("/api/labs/soc-verify", { method: "POST", body: JSON.stringify({ attacker_ip: fd.get("attacker_ip"), attack_type: fd.get("attack_type") }) });
        document.getElementById("socVerifyResult").innerHTML = res.verified
          ? `<div style="color:#34d399;font-weight:700;">${esc(res.message)}<br>FLAG: <code>${esc(res.flag)}</code></div>`
          : `<div style="color:#fb7185;">${esc(res.message)}</div>`;
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Cyber Lab: Security Tools
  const hashToolForm = document.getElementById("hashToolForm");
  if (hashToolForm) {
    hashToolForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(hashToolForm);
      try {
        const res = await api("/api/labs/tools", { method: "POST", body: JSON.stringify({ tool: "hash", text: fd.get("text") }) });
        const o = document.getElementById("hashToolOut"); o.style.display = "block";
        o.textContent = `MD5:    ${res.md5}\nSHA1:   ${res.sha1}\nSHA256: ${res.sha256}\nSHA512: ${res.sha512}\n\n${res.note}`;
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  const codecToolForm = document.getElementById("codecToolForm");
  if (codecToolForm) {
    codecToolForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(codecToolForm);
      try {
        const res = await api("/api/labs/tools", { method: "POST", body: JSON.stringify({ tool: "codec", action: fd.get("action"), text: fd.get("text") }) });
        const o = document.getElementById("codecToolOut"); o.style.display = "block"; o.textContent = res.result;
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  const pwToolForm = document.getElementById("pwToolForm");
  if (pwToolForm) {
    pwToolForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(pwToolForm);
      try {
        const res = await api("/api/labs/tools", { method: "POST", body: JSON.stringify({ tool: "password", password: fd.get("password") }) });
        document.getElementById("pwToolOut").innerHTML = `<strong>هەڵسەنگاندن:</strong> ${esc(res.rating)} (${res.entropy_bits} bits)<ul style="padding-right:18px;margin-top:6px;">${res.tips.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>`;
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  const subnetToolForm = document.getElementById("subnetToolForm");
  if (subnetToolForm) {
    subnetToolForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(subnetToolForm);
      try {
        const res = await api("/api/labs/tools", { method: "POST", body: JSON.stringify({ tool: "subnet", cidr: fd.get("cidr") }) });
        const o = document.getElementById("subnetToolOut"); o.style.display = "block";
        o.textContent = `CIDR:      ${res.cidr}\nNetwork:   ${res.network_address}\nBroadcast: ${res.broadcast_address}\nNetmask:   ${res.netmask}\nUsable:    ${res.usable_hosts}\nPrivate:   ${res.is_private}`;
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // CTF Flag Submit
  document.querySelectorAll(".flag-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(form);
      try {
        const res = await api(`/api/labs/${form.dataset.labId}/submit-flag`, { method: "POST", body: JSON.stringify({ flag: fd.get("flag") }) });
        showToast(res.message, "success");
        setTimeout(() => window.location.reload(), 800);
      } catch (err) { showToast(err.message, "error"); }
    });
  });

  // Quizzes
  const quizContainer = document.getElementById("quizContainer");
  async function loadQuiz(courseId) {
    if (!quizContainer) return;
    try {
      const data = await api(`/api/quizzes/${courseId}`);
      quizContainer.innerHTML = `<h2 style="margin-bottom:14px;">${esc(data.course.title)}</h2><form id="activeQuizForm">` +
        data.questions.map((q, i) =>
          `<div class="card" style="background:var(--surface-2);margin-bottom:12px;padding:14px;"><p style="font-weight:700;margin-bottom:8px;">${i + 1}. ${esc(q.question)}</p>` +
          ["a","b","c","d"].map((opt) =>
            `<label style="display:flex;gap:8px;align-items:center;margin-bottom:5px;cursor:pointer;"><input type="radio" name="q_${q.id}" value="${opt}" required style="width:auto;"><span>${opt.toUpperCase()}) ${esc(q["option_" + opt])}</span></label>`
          ).join("") + `<div id="qexp_${q.id}" style="margin-top:8px;font-size:0.86rem;"></div></div>`
        ).join("") + `<button type="submit" class="btn btn-primary">تەصحیحکرنا ئەزموونێ</button></form><div id="quizSummary" style="margin-top:16px;"></div>`;

      document.getElementById("activeQuizForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const answers = {};
        data.questions.forEach((q) => { const el = document.querySelector(`input[name="q_${q.id}"]:checked`); if (el) answers[String(q.id)] = el.value; });
        try {
          const res = await api(`/api/quizzes/${courseId}/submit`, { method: "POST", body: JSON.stringify({ answers }) });
          document.getElementById("quizSummary").innerHTML = `<div class="card" style="border-color:${res.passed ? "#10b981" : "#e11d48"};"><h3>ئەنجام: ${res.score} / ${res.total} (${res.percentage}%)</h3><p>${res.passed ? "پیرۆزە! تۆ د ئەزموونێ دا دەرچووی." : "دیسان وانان بخوینە و هەولبدە."}</p></div>`;
          res.details.forEach((d) => {
            const box = document.getElementById(`qexp_${d.id}`);
            if (box) box.innerHTML = `<span style="color:${d.is_correct ? "#34d399" : "#fb7185"};font-weight:700;">${d.is_correct ? "✓ دروستە" : "✗ شاشە (دروست: " + d.correct.toUpperCase() + ")"}</span> — ${esc(d.explanation)}`;
          });
        } catch (err) { showToast(err.message, "error"); }
      });
    } catch (err) { showToast(err.message, "error"); }
  }
  document.querySelectorAll(".load-quiz-btn").forEach((b) => b.addEventListener("click", () => loadQuiz(b.dataset.courseId)));
  if (quizContainer) {
    const cid = new URLSearchParams(window.location.search).get("course_id");
    if (cid) loadQuiz(cid);
  }

  // Contact Form
  const contactForm = document.getElementById("contactForm");
  if (contactForm) {
    contactForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(contactForm);
      try {
        const res = await api("/api/contact", { method: "POST", body: JSON.stringify({ name: fd.get("name"), email: fd.get("email"), subject: fd.get("subject"), message: fd.get("message") }) });
        showToast(res.message, "success");
        contactForm.reset();
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  // Admin Full Control Dashboard
  const adminStats = document.getElementById("adminStats");
  if (adminStats) {
    async function loadAdmin() {
      try {
        const d = await api("/api/admin/overview");
        adminStats.innerHTML = [
          [d.stats.users, "بکارهێنەر"], [d.stats.courses, "کۆرس"], [d.stats.lessons, "وانە"],
          [d.stats.labs, "تاقیگەهـ"], [d.stats.projects, "پرۆژە"], [d.stats.ai_chats, "پرسیارێن OMAR IT AI"],
          [d.stats.messages_new, "پەیامێن نوی"], [d.ai_settings.ai_enabled ? "ON" : "OFF", "ڕەوشا OMAR IT AI"]
        ].map(([n, l]) => `<div class="card stat-box"><div class="num">${esc(n)}</div><div class="lbl">${esc(l)}</div></div>`).join("");

        const opts = d.courses.map((c) => `<option value="${c.id}">${esc(c.title)}</option>`).join("");
        document.getElementById("admLessonCourseSelect").innerHTML = opts;
        document.getElementById("admQuizCourseSelect").innerHTML = opts;

        document.getElementById("admCoursesBody").innerHTML = d.courses.map((c) =>
          `<tr><td>${c.id}</td><td>${esc(c.title)}</td><td>${c.price_iqd} IQD</td><td><button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/courses/${c.id}">ژێبرن</button></td></tr>`
        ).join("");
        document.getElementById("admLessonsBody").innerHTML = d.lessons.map((l) =>
          `<tr><td>${l.id}</td><td><a href="/lesson/${esc(l.slug)}">${esc(l.title)}</a></td><td>${esc(l.course_title)}</td><td><button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/lessons/${l.id}">ژێبرن</button></td></tr>`
        ).join("");
        document.getElementById("admMediaGrid").innerHTML = d.media.map((m) =>
          `<div class="card" style="background:var(--surface-2);padding:10px;"><img src="${esc(m.url)}" style="height:90px;object-fit:contain;margin:0 auto 8px;"><input value="${esc(m.url)}" readonly style="font-size:0.78rem;direction:ltr;margin-bottom:6px;"><button class="btn btn-danger btn-sm adm-del" style="width:100%;" data-url="/api/admin/media/${encodeURIComponent(m.filename)}">ژێبرن</button></div>`
        ).join("") || '<p style="color:var(--muted);">هێشتا چو وێنە نەهاتینە بارکرن.</p>';
        document.getElementById("admLabsBody").innerHTML = d.labs.map((lb) =>
          `<tr><td>${lb.id}</td><td>${esc(lb.title)}</td><td>${esc(lb.category)}</td><td><button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/labs/${lb.id}">ژێبرن</button></td></tr>`
        ).join("");
        document.getElementById("admQuizzesBody").innerHTML = d.quizzes.map((q) =>
          `<tr><td>${q.id}</td><td>${esc(q.question)}</td><td>${esc(q.course_title)}</td><td><button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/quizzes/${q.id}">ژێبرن</button></td></tr>`
        ).join("");
        document.getElementById("admProjectsBody").innerHTML = d.projects.map((p) =>
          `<tr><td>${p.id}</td><td>${esc(p.title)}</td><td>${esc(p.difficulty)}</td><td><button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/projects/${p.id}">ژێبرن</button></td></tr>`
        ).join("");
        document.getElementById("admPricingBody").innerHTML = d.pricing.map((p) =>
          `<tr><td>${esc(p.name)}</td><td>${p.price_iqd} IQD</td><td><button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/pricing/${p.id}">ژێبرن</button></td></tr>`
        ).join("");
        document.getElementById("admAnnounceBody").innerHTML = d.announcements.map((a) =>
          `<tr><td><strong>${esc(a.title)}</strong></td><td>${a.is_active ? "کارا" : "ڕاگرتی"}</td><td><button class="btn btn-outline btn-sm adm-toggle-ann" data-id="${a.id}" data-active="${a.is_active ? 0 : 1}">${a.is_active ? "ڕاگرتن" : "کاراکرن"}</button> <button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/announcements/${a.id}">ژێبرن</button></td></tr>`
        ).join("");

        document.getElementById("aiKeyStatusBox").innerHTML = d.ai_settings.api_key_configured
          ? '<span class="badge badge-solved">✓ Backend AI API Key د فایلێ .env دا کارایە</span>'
          : '<span class="badge badge-professional">! کلیلێ Backend AI د .env دا نەهاتییە دانان — نوکە دۆخێ بنکەیێ زانیاریا پرۆگرامی کار دکەت</span>';
        document.getElementById("setSiteTitle").value = d.site_settings.site_title || "";
        document.getElementById("setSiteTagline").value = d.site_settings.site_tagline || "";
        document.getElementById("setAiEnabled").value = d.ai_settings.ai_enabled ? "true" : "false";
        document.getElementById("setAiModel").value = d.ai_settings.ai_model || "";
        document.getElementById("setAiLimit").value = d.ai_settings.ai_daily_limit || 40;
        document.getElementById("setAiPrompt").value = d.ai_settings.ai_system_prompt || "";

        document.getElementById("admAiLogsBody").innerHTML = d.ai_logs.map((l) =>
          `<tr><td>@${esc(l.username)}</td><td>${esc(l.question)}</td><td><code>${esc(l.mode)}</code></td></tr>`
        ).join("") || '<tr><td colspan="3">هێشتا چو پرسیار نەهاتینە تۆمارکرن.</td></tr>';

        document.getElementById("admUsersBody").innerHTML = d.users.map((u) =>
          `<tr><td>${u.id}</td><td>${esc(u.full_name)} (@${esc(u.username)})</td><td style="direction:ltr;">${esc(u.email)}</td><td>${esc(u.role)}</td><td>${u.xp}</td><td>${u.is_active ? "چالاک" : "ڕاگرتی"}</td><td>${u.role !== "admin" ? `<button class="btn btn-outline btn-sm adm-toggle-user" data-id="${u.id}" data-active="${u.is_active ? 0 : 1}">${u.is_active ? "ڕاگرتن" : "چالاککرن"}</button> <button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/users/${u.id}">ژێبرن</button>` : "—"}</td></tr>`
        ).join("");
        document.getElementById("admMessagesBody").innerHTML = d.messages.map((m) =>
          `<tr><td>${m.id}</td><td>${esc(m.name)}<br><small>${esc(m.email)}</small></td><td><strong>${esc(m.subject)}</strong><br>${esc(m.message)}</td><td>${esc(m.status)}</td><td><button class="btn btn-green btn-sm adm-msg-status" data-id="${m.id}">چارەسەر</button> <button class="btn btn-danger btn-sm adm-del" data-url="/api/admin/messages/${m.id}">ژێبرن</button></td></tr>`
        ).join("") || '<tr><td colspan="5">چو پەیام نینن.</td></tr>';
      } catch (err) { showToast(err.message, "error"); }
    }

    function bindAdminForm(formId, url, method = "POST") {
      const f = document.getElementById(formId);
      if (!f) return;
      f.addEventListener("submit", async (e) => {
        e.preventDefault();
        const obj = Object.fromEntries(new FormData(f).entries());
        try {
          const res = await api(url, { method, body: JSON.stringify(obj) });
          showToast(res.message, "success");
          if (method === "POST") f.reset();
          loadAdmin();
        } catch (err) { showToast(err.message, "error"); }
      });
    }
    bindAdminForm("adminCourseForm", "/api/admin/courses");
    bindAdminForm("adminLessonForm", "/api/admin/lessons");
    bindAdminForm("adminLabForm", "/api/admin/labs");
    bindAdminForm("adminQuizForm", "/api/admin/quizzes");
    bindAdminForm("adminProjectForm", "/api/admin/projects");
    bindAdminForm("adminPricingForm", "/api/admin/pricing");
    bindAdminForm("adminAnnounceForm", "/api/admin/announcements");
    bindAdminForm("adminSettingsForm", "/api/admin/settings", "PUT");

    const mediaForm = document.getElementById("adminMediaForm");
    if (mediaForm) {
      mediaForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await api("/api/admin/media", { method: "POST", body: new FormData(mediaForm) });
          showToast(res.message, "success");
          mediaForm.reset();
          loadAdmin();
        } catch (err) { showToast(err.message, "error"); }
      });
    }

    document.addEventListener("click", async (e) => {
      const del = e.target.closest(".adm-del");
      if (del && confirm("ئەرێ تۆ دڵنیای ژ ژێبرنێ؟")) {
        try { const r = await api(del.dataset.url, { method: "DELETE" }); showToast(r.message, "success"); loadAdmin(); }
        catch (err) { showToast(err.message, "error"); }
      }
      const tu = e.target.closest(".adm-toggle-user");
      if (tu) {
        try { const r = await api(`/api/admin/users/${tu.dataset.id}`, { method: "PUT", body: JSON.stringify({ is_active: tu.dataset.active === "1" }) }); showToast(r.message, "success"); loadAdmin(); }
        catch (err) { showToast(err.message, "error"); }
      }
      const ta = e.target.closest(".adm-toggle-ann");
      if (ta) {
        try { const r = await api(`/api/admin/announcements/${ta.dataset.id}`, { method: "PUT", body: JSON.stringify({ is_active: ta.dataset.active === "1" }) }); showToast(r.message, "success"); loadAdmin(); }
        catch (err) { showToast(err.message, "error"); }
      }
      const ms = e.target.closest(".adm-msg-status");
      if (ms) {
        try { const r = await api(`/api/admin/messages/${ms.dataset.id}`, { method: "PUT", body: JSON.stringify({ status: "resolved" }) }); showToast(r.message, "success"); loadAdmin(); }
        catch (err) { showToast(err.message, "error"); }
      }
    });

    document.getElementById("refreshAdminBtn").addEventListener("click", loadAdmin);
    loadAdmin();
  }
})();
