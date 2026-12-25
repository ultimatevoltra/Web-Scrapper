# Advanced Web Scraper Bot — v7.0

Telegram bot যেটা যেকোনো website scrape করে ZIP/HTML আকারে দেয়,
সাথে backend detection + vulnerability scan + dev tools সহ।

---

## 🚀 Features

### Core Scraping
- ✅ Website → **ZIP** (সব asset সহ: HTML, CSS, JS, images, fonts, media)
- ✅ Website → **Single HTML** (শুধু main page)
- ✅ Automatic **backend technology detection** (PHP, Laravel, Django, Flask, Node.js, WordPress, Joomla, Drupal, ASP.NET, Express, Ruby)
- ✅ **Vulnerability scanning** (SQLi, XSS, hardcoded credentials, debug mode, file inclusion, command injection, phpinfo, directory listing)
- ✅ **Backend endpoint discovery** (`/admin/`, `/.env`, `/wp-admin/`, `/phpinfo.php`, ইত্যাদি ২৮টা endpoint)
- ✅ **API endpoint extraction** (JS `fetch()`, `axios`, `/api/`, `/v1/` ইত্যাদি থেকে)
- ✅ **Asset extraction** — HTML tags + inline CSS + external CSS `@import`/`url()`
- ✅ Auto **folder organization** (ext অনুযায়ী: `backend/php_files`, `assets/images`, `stylesheets`, `data/json` …)

### Telegram Size Bypass
- ✅ **49 MB পর্যন্ত direct upload** — Telegram Bot API-এর ৫০ MB `sendDocument` limit ব্যবহার করে, **split ছাড়াই**
- ✅ ৪৯ MB-এর বেশি হলে **auto-split** → ১৮ MB করে `.part001`, `.part002` … + merge instructions (`cat` / `copy /b`)

### Dev Browser (12 Analyzers)
`/devtools` বা reply keyboard-এর `🛠️ Dev Tools` বাটন থেকে:

| Tool | কী দেখায় |
|---|---|
| 🔗 Extract All Links | সব `<a href>` + label |
| 🖼️ Extract All Images | সব `<img>` + alt + URL |
| 📜 Extract All Scripts | external + inline script |
| 🏷️ Meta Tags & Title | title + সব meta tag |
| 📋 Response Headers | HTTP status + সব header |
| 🛠️ Technology Stack | detected backend tech |
| 📝 Analyze Forms | form action, method, field |
| 📧 Emails & Phones | page-এ থাকা email/phone |
| 🤖 robots.txt | robots.txt content |
| 🗺️ sitemap.xml | সব `<loc>` URL |
| 🔌 API Endpoints | সম্ভাব্য API URL |
| 📄 Page Source | প্রথম 4000 char |

আউটপুট ৩৫০০+ character হলে `.txt` ফাইল হিসেবে পাঠায়।

### UI / UX
- ✅ **Reply keyboard** (persistent bottom): `🚀 Scrape Website`, `📄 Single HTML`, `🛠️ Dev Tools`, `📊 My Stats`, `📜 History`, `⭐ Rate`, `❓ Help`, `🏠 Menu`
- ✅ **Inline menu** (`/menu`) — inline button দিয়ে সব action
- ✅ **Progress bar** — `[████░░░░░░] 60%` style-এ live update
- ✅ **Channel membership check** — নির্দিষ্ট channel join না করলে scrape হবে না
- ✅ **Bare domain auto-prefix** — `site.com/path` → `https://site.com/path`
- ✅ **Non-blocking scraping** — daemon thread-এ চলে, bot আটকে যায় না

### Admin & Management
- ✅ `/admin` (owner only) — Live Stats, User List, Broadcast, Clean Temp, Refresh
- ✅ `/stats` — নিজের statistics
- ✅ `/history` — scrape history (paginated, ৫ per page)
- ✅ `/rate` — ১–৫ ⭐ rating + average
- ✅ `/mode` — Full ZIP / Single HTML mode switch
- ✅ **Owner notification** — প্রতি scrape-এ owner-কে report
- ✅ **SQLite database** — users, scraping_sessions, assets, backend_files table

---

## 🛠️ Commands

| Command | কাজ |
|---|---|
| `/start` | Bot শুরু + reply keyboard |
| `/menu` | Inline main menu |
| `/mode` | Full ZIP vs Single HTML mode |
| `/devtools` | Dev Browser analyzer menu |
| `/help` | Help guide |
| `/about` | Bot info |
| `/stats` | নিজের statistics |
| `/history` | Scrape history |
| `/rate` | Bot rate করুন |
| `/admin` | Admin panel (owner only) |

---

## ⚙️ Configuration

`web_scrape.py`-এর উপরের দিকে এগুলো fill করুন:

```python
# ── Bot ─────────────────────────────────────
BOT_TOKEN       = ""          # BotFather থেকে
OWNER_ID        = ""          # আপনার Telegram user ID (int)
OWNER_USERNAME  = "@YourUsername"

# ── Required Channels ───────────────────────
CHANNEL1_LINK   = "https://t.me/YourChannel1"
CHANNEL2_LINK   = "https://t.me/YourChannel2"
CHANNEL1_ID     = "@YourChannel1"   # @username form; bot MUST be admin
CHANNEL2_ID     = "@YourChannel2"   # @username form; bot MUST be admin
WELCOME_IMAGE_URL = "https://..."   # optional