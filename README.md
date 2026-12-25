# OMAR IT Cyber Academy — ئەکادیمیا سایبەر سکیوریتی ب کوردی بەهدینی

پلاتفۆرمەکا تەمام یا Full-Stack بۆ فێرکرنا سایبەر سکیوریتی (ژ بن سفرێ تا پرۆفێشناڵ) ب ناسنامەیا ١٠٠٪ تایبەت ب **OMAR IT**، دگەل تاقیگەها سایبەر، پرۆژە، ئەزموون، پانێلا ئەدمینی یا تەمام، و یاریدەدەرێ زیرەک **OMAR IT AI**.

## تایبەتمەندیێن سەرەکی
- **Frontend + Backend + SQLite3 Database (١٧ خشتە)** ب کوردی بەهدینی و دیزاینا Responsive RTL.
- **OMAR IT AI (Backend Gemini REST API)**: کار دکەت ب ڕێکا `GEMINI_API_KEY` د فایلێ `.env` یێ سێرڤەری دا (هەرگیز د براوزەری دا دیار نابیت)، ب وانە و تاقیگەهێن مالپەڕی ڤە گرێداییە، و ژ پانێلا ئەدمینی دهێتە کۆنترۆڵکرن (کاراکرن/ڕاگرتن، مۆدێل، System Prompt، سنورێ ڕۆژانە).
- **تاقیگەها سایبەر (Cyber Lab)**: تێرمیناڵا لینوکس و Nmap، تاقیگەها SQL Injection (In-Memory Sandbox ب دۆخێ لاواز و پاراستی)، لێکۆڵینا لۆگێن SOC Blue Team، و ئامرازێن Hash / Base64 / Password Entropy / Subnet.
- **پانێلا ئەدمینی یا تەمام (`/admin`)**: ڕێڤەبرنا کۆرس، وانە، بارکرنا وێنەیان (Image Upload)، تاقیگەهـ، پرسیارێن ئەزموونێ، پرۆژە، بها و پلان، ڕاگەهاندن، ڕێکخستنێن OMAR IT AI، قوتابی و پەیامان.

## کارپێکرن ل سەر Windows 11 Pro (PowerShell)
```powershell
cd omar-it-cybersecurity-academy
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# فایلێ .env ڤەکە و GEMINI_API_KEY و ADMIN_PASSWORD بگوهۆڕە
waitress-serve --listen=0.0.0.0:8000 wsgi:application
```
یان ڕاستەوخۆ دبل-کلیک ل سەر `start_windows.bat` بکە و براوزەری ڤەکە ل سەر: `http://127.0.0.1:8000`

## ڕێڤەبرنا تاقیکرنێن ئۆتۆماتیکی (Automated Tests)
```powershell
python -m unittest discover -s tests -v
```

## نەشرکرن ل سەر ئینتەرنێتێ و گرێدانا Domain
### بژاردەیا ١: Render.com (بلەزترین ڕێک دگەل SSL یا خۆڕایی)
1. پرۆژەی بار بکە سەر GitHub (فایلێ `.env` د `.gitignore` دایە و بار نابیت).
2. ل Render.com کلیک ل سەر **New → Blueprint** بکە و فایلێ `render.yaml` هەڵبژێرە.
3. د بەشێ **Environment** دا ئەڤ کلیلان دابنێ: `GEMINI_API_KEY` و `ADMIN_PASSWORD`.
4. بۆ گرێدانا Domainـێ خۆ (نموونە `omarit.com`): ل Render ← **Settings → Custom Domains** ناڤێ Domainـی زێدە بکە و تۆمارێن DNS (`CNAME` / `A`) د کۆمپانیا Domainـی دا دابنێ (HTTPS ب شێوێ خۆکار کارا دبیت).

### بژاردەیا ٢: Ubuntu VPS + Docker + Nginx + SSL
```bash
cp .env.example .env
nano .env   # SECRET_KEY، ADMIN_PASSWORD، GEMINI_API_KEY، COOKIE_SECURE=true دابنێ
docker build -t omar-it-academy .
docker run -d --name omar-it --restart unless-stopped -p 127.0.0.1:8000:8000 --env-file .env -v $(pwd)/data:/app/data -v $(pwd)/static/uploads:/app/static/uploads omar-it-academy
```
پاشی Nginx وەک Reverse Proxy بۆ پۆرتێ `8000` ڕێکبێخە و ب `sudo certbot --nginx -d yourdomain.com` شەهادەیا SSL کارا بکە.
