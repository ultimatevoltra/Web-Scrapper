import os, re, zipfile, asyncio, aiohttp, time, telebot, json, hashlib, logging
import shutil, threading, random, urllib3, sqlite3, base64, mimetypes
import xml.etree.ElementTree as ET
import subprocess, sys, aiofiles
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote
from telebot.types import (InlineKeyboardMarkup, InlineKeyboardButton,
    KeyboardButton, ReplyKeyboardMarkup)
from typing import Dict, List, Tuple, Optional, Set

class _FakeUA:
    _UAS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0',
        'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
    ]
    @property
    def random(self): return random.choice(self._UAS)

BOT_TOKEN = (os.environ.get("BOT_TOKEN") or os.environ.get("MAIN_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
OWNER_ID = "6097891113"
OWNER_USERNAME = "@ProRayhan"
CHANNEL1_LINK = "https://t.me/Ultra1Net"; CHANNEL2_LINK = "https://t.me/chenelbackup"; CHANNEL1_ID = "-1002932535545"; CHANNEL2_ID = "-1004322143196"; WELCOME_IMAGE_URL = ""
MAX_FILE_SIZE = 200 * 1024 * 1024
MAX_ASSETS = 500
MAX_DEPTH = 3
REQUEST_TIMEOUT = 45
CONCURRENT_DOWNLOADS = 25
CONCURRENT_REQUESTS = 20
MAX_PAGES_PER_DOMAIN = 100

# 49MB — under Telegram's 50MB sendDocument limit, no splitting up to this
TELEGRAM_MAX_UPLOAD = 49 * 1024 * 1024
TELEGRAM_SPLIT_CHUNK = 18 * 1024 * 1024

BACKEND_PATTERNS = {
    'php': ['.php', 'index.php', 'wp-content', 'wp-includes', 'wp-admin', 'config.php', 'admin.php'],
    'laravel': ['/storage/', '/app/', '/database/', '/resources/', 'artisan', '.env.example'],
    'django': ['/static/', '/media/', '/admin/', 'settings.py', 'urls.py', 'manage.py'],
    'flask': ['/static/', '/templates/', 'app.py', 'run.py'],
    'nodejs': ['package.json', 'node_modules', 'app.js', 'server.js', 'index.js'],
    'ruby': ['Gemfile', 'config.ru', '.rb', 'rails'],
    'aspnet': ['.aspx', '.ashx', '.asmx', 'web.config'],
    'wordpress': ['wp-json', 'xmlrpc.php', 'wp-login.php'],
    'joomla': ['/administrator/', 'index.php?option='],
    'drupal': ['/sites/', '/modules/', '/themes/'],
    'express': ['/routes/', '/controllers/', '/models/'],
}
SENSITIVE_FILES = ['.env', '.git/config', '.htaccess', 'web.config', 'config.php', 'wp-config.php', 'database.yml', 'settings.py', 'config.json', 'robots.txt', 'sitemap.xml', 'package.json', 'composer.json', 'admin/', 'administrator/', 'wp-admin/', 'cgi-bin/']
BACKEND_ENDPOINTS = ['/admin/index.php', '/admin/login.php', '/admin/admin.php', '/config.php', '/db.php', '/database.php', '/phpinfo.php', '/test.php', '/debug.php', '/wp-admin/', '/wp-login.php', '/wp-config.php', '/xmlrpc.php', '/wp-json/wp/v2/users', '/.env', '/storage/logs/laravel.log', '/admin/login/', '/admin/', '/static/admin/', '/cgi-bin/', '/server-status', '/phpmyadmin/', '/adminer.php', '/backup/', '/database/', '/logs/', '/error_log', '/debug/']

DB_FILE = 'scraper_database.db'
BASE_DIR = 'Advanced_Web_Scraper'
USER_DATA_FILE = 'user_data.json'
SCRAPING_SESSIONS_FILE = 'scraping_sessions.json'
RATINGS_FILE = 'ratings.json'
USER_SCRAPE_MODE: Dict[int, str] = {}
USER_DEV_TOOL: Dict[int, str] = {}

bot = telebot.TeleBot(BOT_TOKEN)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('advanced_scraper_bot.log'), logging.StreamHandler()])
logger = logging.getLogger(__name__)
ua = _FakeUA()
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---- FOLDERS (compact grouped) ----
FOLDERS = {}
for exts, folder in [
    ('.html .htm', 'html_files'), ('.php', 'backend/php_files'),
    ('.js', 'javascript'), ('.css .scss .sass .less', 'stylesheets'),
    ('.json', 'data/json'), ('.xml', 'data/xml'), ('.csv', 'data/csv'),
    ('.sql', 'backend/database'), ('.py', 'backend/python'), ('.rb', 'backend/ruby'),
    ('.java .jar .war', 'backend/java'), ('.go', 'backend/go'), ('.rs', 'backend/rust'),
    ('.c', 'backend/c'), ('.cpp', 'backend/cpp'), ('.cs', 'backend/csharp'),
    ('.swift', 'backend/swift'), ('.kt', 'backend/kotlin'), ('.dart', 'backend/dart'),
    ('.ts', 'backend/typescript'), ('.jsx .tsx', 'backend/react'), ('.vue', 'backend/vue'),
    ('.env .config .yml .yaml .toml .ini', 'backend/config'),
    ('.sh .bat .ps1', 'backend/scripts'),
    ('.md .txt', 'documentation'),
    ('.pdf .doc .docx .xls .xlsx .ppt .pptx .odt .ods .odp', 'documents'),
    ('.jpg .jpeg .png .gif .svg .webp .bmp .ico .tiff', 'assets/images'),
    ('.webm .mp4 .avi .mov .wmv .flv .mkv .mp3 .wav .ogg .m4a .aac .flac', 'assets/media'),
    ('.woff .woff2 .ttf .otf .eot', 'assets/fonts'),
    ('.zip .rar .7z .tar .gz .bz2', 'archives'),
    ('.exe .msi .dmg .apk .deb .rpm', 'executables'),
]:
    for e in exts.split(): FOLDERS[e] = folder

# ---- DB ----
def init_database():
    c = sqlite3.connect(DB_FILE)
    c.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP, last_active TIMESTAMP, total_scrapes INTEGER DEFAULT 0, total_assets_downloaded INTEGER DEFAULT 0, total_size_downloaded INTEGER DEFAULT 0, banned INTEGER DEFAULT 0)')
    c.execute('CREATE TABLE IF NOT EXISTS scraping_sessions (session_id TEXT PRIMARY KEY, user_id INTEGER, url TEXT, start_time TIMESTAMP, end_time TIMESTAMP, total_files INTEGER, total_size INTEGER, status TEXT, backend_detected TEXT, FOREIGN KEY (user_id) REFERENCES users (user_id))')
    c.execute('CREATE TABLE IF NOT EXISTS assets (asset_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, url TEXT, filename TEXT, filetype TEXT, size INTEGER, download_status TEXT, FOREIGN KEY (session_id) REFERENCES scraping_sessions (session_id))')
    c.execute('CREATE TABLE IF NOT EXISTS backend_files (file_id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, path TEXT, content_preview TEXT, vulnerability_score INTEGER, FOREIGN KEY (session_id) REFERENCES scraping_sessions (session_id))')
    c.commit(); c.close()

def update_user_in_db(uid, uname, fname):
    c = sqlite3.connect(DB_FILE)
    c.execute('INSERT OR REPLACE INTO users (user_id, username, first_name, last_active) VALUES (?, ?, ?, CURRENT_TIMESTAMP)', (uid, uname or '', fname or ''))
    c.commit(); c.close()

def increment_user_scrapes(uid):
    c = sqlite3.connect(DB_FILE)
    c.execute('UPDATE users SET total_scrapes = total_scrapes + 1, last_active = CURRENT_TIMESTAMP WHERE user_id = ?', (uid,))
    c.commit(); c.close()

def save_scraping_session(d):
    c = sqlite3.connect(DB_FILE)
    c.execute('INSERT INTO scraping_sessions (session_id, user_id, url, start_time, end_time, total_files, total_size, status, backend_detected) VALUES (?,?,?,?,?,?,?,?,?)',
        (d['session_id'], d['user_id'], d['url'], d['start_time'], d['end_time'], d['total_files'], d['total_size'], d['status'], d.get('backend_detected', '')))
    c.commit(); c.close()

# ---- Utilities ----
_FT_MAP = dict(zip('abcdefghijklmnopqrstuvwxyz', 'ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ'))

def format_text(text):
    return ''.join(_FT_MAP.get(c.lower(), c) for c in text)

def format_size(b):
    try: b = float(b or 0)
    except: b = 0
    for u in ['B', 'KB', 'MB', 'GB']:
        if b < 1024.0: return f"{b:.2f} {u}"
        b /= 1024.0
    return f"{b:.2f} TB"

def create_progress_bar(p, l=20):
    f = int(l * p / 100)
    return f"[{'█' * f}{'░' * (l - f)}] {p:.1f}%"

def get_file_hash(content): return hashlib.md5(content).hexdigest()[:12]

def clean_directory(path):
    try:
        if os.path.exists(path): shutil.rmtree(path)
    except Exception as e: logger.error(f"clean dir err: {e}")

def sanitize_filename(fn):
    if not fn: return "unnamed_file"
    fn = unquote(fn.split("?")[0].split("#")[0]); fn = os.path.basename(fn)
    fn = re.sub(r'[<>:"/\\|?*]', '_', fn); fn = re.sub(r'\s+', '_', fn); fn = fn.strip('._')
    if len(fn) > 150:
        n, e = os.path.splitext(fn)
        fn = n[:100] + "_" + hashlib.md5(n.encode()).hexdigest()[:8] + e
    return fn or "unnamed_file"

def detect_backend_technology(url, soup, content, headers=None):
    techs = []
    hl = str(soup).lower() if soup else ''
    cl = content.lower() if content else ''
    for tech, pats in BACKEND_PATTERNS.items():
        for p in pats:
            if p in hl or p in cl:
                techs.append(tech); break
    if headers:
        h = {k.lower(): v.lower() for k, v in headers.items()}
        s = h.get('server', '')
        for k in ['apache', 'nginx', 'iis', 'cloudflare']:
            if k in s: techs.append(k)
        pb = h.get('x-powered-by', '')
        for k in ['php', 'asp.net', 'express']:
            if k in pb: techs.append(k.replace('.net', 'net').replace('aspnet', 'aspnet'))
        g = h.get('x-generator', '')
        for k in ['wordpress', 'drupal', 'joomla']:
            if k in g: techs.append(k)
    pl = urlparse(url).path.lower()
    for ext, tech in [('.php', 'php'), ('.aspx', 'aspnet'), ('.jsp', 'java'), ('.py', 'python')]:
        if ext in pl: techs.append(tech)
    return list(set(techs))

def analyze_vulnerabilities(content, filepath):
    v = []
    if not content or not isinstance(content, str): return v
    cl = content.lower()
    for vt, rxs in {
        'sql_injection': [r'select\s.*\sfrom', r'insert\s+into', r'update\s.*\sset', r'delete\s+from', r'drop\s+table', r'union\s+select'],
        'xss': [r'<script>', r'alert\(', r'document\.cookie', r'eval\(', r'innerhtml\s*=', r'document\.write\('],
        'hardcoded_credentials': [r'password\s*=\s*[\'"][^\'"]+[\'"]', r'api[_-]?key\s*=\s*[\'"][^\'"]+[\'"]', r'secret\s*=\s*[\'"][^\'"]+[\'"]', r'token\s*=\s*[\'"][^\'"]+[\'"]', r'db[_-]?password\s*=\s*[\'"][^\'"]+[\'"]'],
        'debug_mode': [r'debug\s*=\s*true', r'debug_mode\s*=\s*true', r'app\.debug\s*=\s*true', r'display_errors\s*=\s*on'],
        'file_inclusion': [r'include\s*\([^)]*\$_', r'require\s*\([^)]*\$_', r'file_get_contents\s*\([^)]*\$_'],
        'command_injection': [r'system\s*\(', r'exec\s*\(', r'shell_exec\s*\(', r'passthru\s*\(', r'popen\s*\('],
    }.items():
        for rx in rxs:
            if re.search(rx, cl, re.IGNORECASE): v.append(vt); break
    if 'phpinfo()' in cl: v.append('php_info_disclosure')
    if 'index of /' in cl: v.append('directory_listing')
    return v

async def fetch_with_retry(session, url, max_retries=3):
    h = {'User-Agent': ua.random, 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
         'Accept-Language': 'en-US,en;q=0.5', 'Accept-Encoding': 'gzip, deflate', 'DNT': '1',
         'Connection': 'keep-alive', 'Upgrade-Insecure-Requests': '1', 'Cache-Control': 'max-age=0'}
    for a in range(max_retries):
        try:
            t = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with session.get(url, headers=h, timeout=t, ssl=False) as r:
                if r.status == 200:
                    c = await r.read(); return c, r.headers.get('Content-Type', ''), r.status, dict(r.headers)
                elif r.status in [403, 404, 500]: return None, None, r.status, dict(r.headers)
        except asyncio.TimeoutError:
            if a == max_retries - 1: logger.warning(f"Timeout {url}")
            await asyncio.sleep(2 ** a)
        except Exception as e:
            if a == max_retries - 1: logger.warning(f"Error {url}: {e}")
            await asyncio.sleep(2 ** a)
    return None, None, 0, {}

def extract_assets_from_css(css, base):
    urls = []
    for u in re.findall(r'url\([\'"]?(.*?)[\'"]?\)', css):
        if not u.startswith(('data:', '#')): urls.append(urljoin(base, u))
    for u in re.findall(r'@import\s+[\'"]?(.*?)[\'"]?;', css):
        urls.append(u if u.startswith('http') else (f'https:{u}' if u.startswith('//') else urljoin(base, u)))
    return urls

async def check_scrapable(url):
    try:
        async with aiohttp.ClientSession() as s:
            c, ct, st, h = await fetch_with_retry(s, url, 2)
            if st != 200: return False, f"HTTP {st}", None, None
            soup = BeautifulSoup(c, 'html.parser') if c else None
            techs = detect_backend_technology(url, soup, c.decode('utf-8', errors='ignore') if c else '', h)
            return True, "OK", techs, soup
    except Exception as e: return False, str(e), None, None

def analyze_website_structure(soup, base):
    m = {'title': soup.title.string if soup.title else 'No Title', 'description': '', 'keywords': [], 'language': 'en', 'viewport': '',
         'forms': len(soup.find_all('form')), 'links': len(soup.find_all('a')), 'images': len(soup.find_all('img')),
         'scripts': len(soup.find_all('script')), 'stylesheets': len(soup.find_all('link', rel='stylesheet')),
         'meta_tags': {}, 'api_endpoints': [], 'backend_files': []}
    for meta in soup.find_all('meta'):
        n = meta.get('name') or meta.get('property') or meta.get('http-equiv')
        if n: m['meta_tags'][n] = meta.get('content', '')
    d = soup.find('meta', attrs={'name': 'description'})
    if d: m['description'] = d.get('content', '')
    k = soup.find('meta', attrs={'name': 'keywords'})
    if k: m['keywords'] = [x.strip() for x in k.get('content', '').split(',')]
    l = soup.find('html')
    if l and l.get('lang'): m['language'] = l.get('lang')
    v = soup.find('meta', attrs={'name': 'viewport'})
    if v: m['viewport'] = v.get('content', '')
    for script in soup.find_all('script'):
        if script.string:
            for p in [r'fetch\([\'"]([^\'"]+)[\'"]\)', r'axios\.(?:get|post|put|delete)\([\'"]([^\'"]+)[\'"]\)',
                      r'\.ajax\([^)]*url:\s*[\'"]([^\'"]+)[\'"]', r'\/api\/[^\s"\']+', r'\/v[0-9]+\/[^\s"\']+']:
                for x in re.findall(p, script.string):
                    if x.startswith('/'): m['api_endpoints'].append(urljoin(base, x))
    return m

async def find_backend_files(base, s):
    found = []
    for ep in BACKEND_ENDPOINTS:
        u = urljoin(base, ep)
        try:
            async with s.get(u, timeout=5, ssl=False) as r:
                if r.status in [200, 403, 401, 500]:
                    try:
                        c = await r.read()
                        cs = c.decode('utf-8', errors='ignore')[:1000]
                        found.append({'url': u, 'path': ep, 'status': r.status, 'size': len(c),
                                     'vulnerabilities': analyze_vulnerabilities(cs, u), 'content_preview': cs[:200]})
                    except Exception:
                        found.append({'url': u, 'path': ep, 'status': r.status, 'size': 0, 'vulnerabilities': [], 'content_preview': ''})
        except Exception: continue
    return found

# ---- ZIP splitting (only for >49MB) ----
def split_file(fp, max_mb=18):
    mx = max_mb * 1024 * 1024
    sz = os.path.getsize(fp)
    if sz <= mx: return [(fp, 1)]
    parts = []
    with open(fp, 'rb') as f:
        n = 1
        while True:
            ch = f.read(mx)
            if not ch: break
            pp = f"{fp}.part{n:03d}"
            open(pp, 'wb').write(ch)
            parts.append((pp, n)); n += 1
    return parts

def send_zip_smart(chat_id, zip_path, zip_filename, caption, reply_markup=None):
    sz = os.path.getsize(zip_path)
    if sz <= TELEGRAM_MAX_UPLOAD:
        try:
            with open(zip_path, 'rb') as f:
                bot.send_document(chat_id, f, caption=caption[:1024], reply_markup=reply_markup, timeout=300, visible_file_name=zip_filename)
            return True
        except Exception as e:
            logger.error(f"send_zip direct err: {e}"); return False
    parts = split_file(zip_path, 18); total = len(parts); ok = True
    for pp, n in parts:
        if n == 1:
            cap = caption[:850] + f"\n\n📦 Part 1/{total}\n💡 Merge: cat {zip_filename}.part* > {zip_filename}"
        else: cap = f"📦 Part {n}/{total} — {zip_filename}"
        try:
            with open(pp, 'rb') as f:
                bot.send_document(chat_id, f, caption=cap[:1024], reply_markup=(reply_markup if n == 1 else None),
                                  timeout=300, visible_file_name=f"{zip_filename}.part{n:03d}")
            time.sleep(1.5)
        except Exception as e:
            logger.error(f"part {n} err: {e}"); ok = False
        finally:
            try: os.remove(pp)
            except: pass
    return ok

# ---- Reply keyboard ----
def main_reply_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=False, row_width=2)
    kb.add(KeyboardButton("🚀 Scrape Website"), KeyboardButton("📄 Single HTML"))
    kb.add(KeyboardButton("🛠️ Dev Tools"), KeyboardButton("📊 My Stats"))
    kb.add(KeyboardButton("📜 History"), KeyboardButton("⭐ Rate"))
    kb.add(KeyboardButton("❓ Help"), KeyboardButton("🏠 Menu"))
    return kb

REPLY_ACTIONS = {"🚀 Scrape Website": "mode_full", "📄 Single HTML": "mode_single",
    "🛠️ Dev Tools": "dev_tools", "📊 My Stats": "stats", "📜 History": "history",
    "⭐ Rate": "rate", "❓ Help": "help", "🏠 Menu": "menu"}

# ---- Dev tools ----
DEV_TOOLS = {'links': '🔗 Extract All Links', 'images': '🖼️ Extract All Images',
    'scripts': '📜 Extract All Scripts', 'meta': '🏷️ Meta Tags & Title',
    'headers': '📋 Response Headers', 'tech': '🛠️ Technology Stack',
    'forms': '📝 Analyze Forms', 'contacts': '📧 Emails & Phones',
    'robots': '🤖 robots.txt', 'sitemap': '🗺️ sitemap.xml',
    'api': '🔌 API Endpoints', 'source': '📄 Page Source'}

def dev_tools_keyboard():
    mk = InlineKeyboardMarkup(row_width=2)
    items = list(DEV_TOOLS.items())
    for i in range(0, len(items), 2):
        mk.add(*[InlineKeyboardButton(lbl, callback_data=f"dev_{k}") for k, lbl in items[i:i + 2]])
    mk.add(InlineKeyboardButton("❌ Close", callback_data="dev_close"))
    return mk

async def run_dev_tool(url, tool):
    try:
        async with aiohttp.ClientSession() as s:
            c, _, st, h = await fetch_with_retry(s, url)
            if not c: return f"❌ Failed (HTTP {st})"
            t = c.decode('utf-8', errors='ignore'); soup = BeautifulSoup(c, 'html.parser')
            if tool == 'links':
                r = []
                for a in soup.find_all('a', href=True):
                    hr = a['href'].strip()
                    if hr.startswith(('javascript:', 'mailto:', 'tel:', '#')): continue
                    r.append(f"• {(a.get_text(strip=True) or '(no text)')[:60]}\n  {urljoin(url, hr)}")
                return f"🔗 {len(r)} links:\n\n" + "\n".join(r[:120]) if r else "🔗 No links found."
            if tool == 'images':
                r = []
                for i in soup.find_all('img'):
                    src = i.get('src') or i.get('data-src') or ''
                    if src: r.append(f"• {(i.get('alt') or '(no alt)')[:60]}\n  {urljoin(url, src)}")
                return f"🖼️ {len(r)} images:\n\n" + "\n".join(r[:120]) if r else "🖼️ No images found."
            if tool == 'scripts':
                r = []
                for sc in soup.find_all('script'):
                    if sc.get('src'): r.append(f"• {urljoin(url, sc.get('src'))}")
                    elif sc.string: r.append(f"• Inline ({len(sc.string)}c): {sc.string.strip()[:100]}")
                return f"📜 {len(r)} scripts:\n\n" + "\n".join(r[:80]) if r else "📜 No scripts."
            if tool == 'meta':
                rows = [f"• {(m.get('name') or m.get('property') or m.get('http-equiv'))}: {(m.get('content') or '')[:150]}"
                        for m in soup.find_all('meta') if m.get('name') or m.get('property') or m.get('http-equiv')]
                return f"🏷️ Title: {soup.title.string if soup.title else '(none)'}\n\n📋 {len(rows)} meta:\n\n" + "\n".join(rows[:60])
            if tool == 'headers': return f"📋 HTTP {st}:\n\n" + "\n".join(f"• {k}: {v}" for k, v in h.items())
            if tool == 'tech':
                techs = detect_backend_technology(url, soup, t, h)
                return "🛠️:\n\n" + ("\n".join(f"• {x}" for x in techs) if techs else "• Frontend only")
            if tool == 'forms':
                fms = soup.find_all('form')
                if not fms: return "📝 No forms."
                o = []
                for i, fm in enumerate(fms):
                    fs = [f"    - {el.get('type') or el.name}: {el.get('name') or '(unnamed)'}"
                          for el in fm.find_all(['input', 'textarea', 'select'])]
                    o.append(f"📝 Form {i+1}: {(fm.get('method') or 'GET').upper()} {urljoin(url, fm.get('action') or '')}\n" + "\n".join(fs))
                return "\n\n".join(o)
            if tool == 'contacts':
                em = sorted(set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', t)))
                ph = sorted(set(re.findall(r'\+?\d[\d\s().-]{7,}\d', t)))[:20]
                p = []
                if em: p.append("📧 Emails:\n" + "\n".join(f"• {e}" for e in em[:30]))
                if ph: p.append("📱 Phones:\n" + "\n".join(f"• {x}" for x in ph))
                return "\n\n".join(p) if p else "No contacts found."
            if tool == 'robots':
                async with s.get(urljoin(url, '/robots.txt'), ssl=False, timeout=15) as r:
                    return f"🤖 robots.txt\n\n{(await r.text())[:3000]}" if r.status == 200 else f"🤖 not found (HTTP {r.status})"
            if tool == 'sitemap':
                async with s.get(urljoin(url, '/sitemap.xml'), ssl=False, timeout=15) as r:
                    if r.status == 200:
                        lc = re.findall(r'<loc>(.*?)</loc>', await r.text())
                        return f"🗺️ {len(lc)} URLs:\n\n" + "\n".join(f"• {u}" for u in lc[:80]) if lc else "🗺️ sitemap.xml empty."
                    return f"🗺️ not found (HTTP {r.status})"
            if tool == 'api':
                found = set()
                for p in [r'/api/[^\s"\'<>]+', r'/v\d+/[^\s"\'<>]+', r'https?://[^\s"\'<>]*/api/[^\s"\'<>]+']:
                    for m in re.findall(p, t): found.add(urljoin(url, m))
                return (f"🔌 {len(found)} endpoints:\n\n" + "\n".join(f"• {u}" for u in list(found)[:80])) if found else "🔌 No API endpoints."
            if tool == 'source': return f"📄 First 4000 chars:\n\n{t[:4000]}"
            return f"Unknown: {tool}"
    except Exception as e:
        logger.error(f"dev tool err: {e}"); return f"❌ Error: {str(e)[:200]}"

# ---- Main scrape ----
async def scrape_website_with_backend_detection(url, chat_id, user_info, mode='full'):
    start_time = time.time(); status_msg = None
    scrap_id = hashlib.md5(f"{url}{chat_id}{start_time}".encode()).hexdigest()[:10]
    try:
        status_msg = bot.send_message(chat_id, format_text(f"🔍 Analyzing...\n📝 Scrap ID: {scrap_id}"), parse_mode=None)
        ok, reason, techs, _ = await check_scrapable(url)
        if not ok:
            bot.edit_message_text(format_text(f"❌ Cannot scrape\n⚠️ {reason}"), chat_id, status_msg.message_id, parse_mode=None)
            notify_owner_about_scrape(user_info, url, {}, success=False, error_msg=f"Not scrapable: {reason}"); return
        tm = ", ".join(techs) if techs else "Frontend only"
        bot.edit_message_text(format_text(f"✅ Accessible\n🛠️ {tm}\n🔄 Starting..."), chat_id, status_msg.message_id, parse_mode=None)
        domain = re.sub(r'[^\w\-]', '_', urlparse(url).netloc.replace('www.', ''))
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_folder = os.path.join(BASE_DIR, f"{domain}_{ts}_{scrap_id}")
        clean_directory(base_folder); os.makedirs(base_folder, exist_ok=True)

        async with aiohttp.ClientSession() as session:
            bot.edit_message_text(format_text("🌐 Fetching page..."), chat_id, status_msg.message_id, parse_mode=None)
            html_content, _, status, headers = await fetch_with_retry(session, url)
            if not html_content:
                bot.edit_message_text(format_text(f"❌ Failed (HTTP {status})"), chat_id, status_msg.message_id, parse_mode=None)
                notify_owner_about_scrape(user_info, url, {}, success=False, error_msg=f"HTTP {status}"); return
            soup = BeautifulSoup(html_content, 'html.parser')
            metadata = analyze_website_structure(soup, url)
            metadata['backend_technologies'] = techs
            metadata['response_headers'] = {k: str(v) for k, v in headers.items()}

            # SINGLE HTML MODE
            if mode == 'single_html':
                hf = os.path.join(base_folder, 'html_files'); os.makedirs(hf, exist_ok=True)
                ip = os.path.join(hf, 'index.html')
                open(ip, 'w', encoding='utf-8').write(html_content.decode('utf-8', errors='ignore'))
                hs = os.path.getsize(ip); fname = f"{domain}.html"
                cap = format_text(f"📄 Single HTML\n🔗 {url[:60]}\n💾 {format_size(hs)}\n🛠️ {', '.join(techs) or 'Frontend'}\n🆔 {scrap_id}")
                sent = False
                try:
                    if hs <= TELEGRAM_MAX_UPLOAD:
                        with open(ip, 'rb') as f: bot.send_document(chat_id, f, caption=cap[:1024], timeout=300, visible_file_name=fname)
                        sent = True
                    else:
                        zp = os.path.join(BASE_DIR, f"{domain}_{ts}.zip")
                        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as zf: zf.write(ip, fname)
                        sent = send_zip_smart(chat_id, zp, f"{domain}.zip", cap)
                        try: os.remove(zp)
                        except: pass
                except Exception as e:
                    logger.error(f"single html err: {e}")
                    bot.edit_message_text(format_text(f"❌ {str(e)[:150]}"), chat_id, status_msg.message_id, parse_mode=None)
                if sent:
                    try: bot.delete_message(chat_id, status_msg.message_id)
                    except: pass
                    update_user_in_db(user_info['id'], user_info.get('username', 'unknown'), user_info.get('first_name', ''))
                    increment_user_scrapes(user_info['id'])
                    save_scraping_session({'session_id': scrap_id, 'user_id': user_info['id'], 'url': url,
                        'start_time': datetime.fromtimestamp(start_time).isoformat(), 'end_time': datetime.now().isoformat(),
                        'total_files': 1, 'total_size': hs, 'status': 'completed', 'backend_detected': ', '.join(techs)})
                    notify_owner_about_scrape(user_info, url, {'total_files': 1, 'total_size': hs,
                        'time_taken': time.time() - start_time, 'backend_technologies': techs, 'vulnerabilities_found': 0}, success=True)
                clean_directory(base_folder); return

            # Backend + assets
            bot.edit_message_text(format_text(f"🔍 Searching backend...\n🛠️ {tm}"), chat_id, status_msg.message_id, parse_mode=None)
            bf = await find_backend_files(url, session)
            metadata['backend_files_found'] = bf

            bot.edit_message_text(format_text("📦 Extracting assets..."), chat_id, status_msg.message_id, parse_mode=None)
            assets, backend_assets, asset_types = set(), set(), {}
            for tag, attr in [('script', 'src'), ('link', 'href'), ('img', 'src'), ('source', 'src'), ('video', 'src'),
                              ('audio', 'src'), ('iframe', 'src'), ('embed', 'src'), ('object', 'data'), ('a', 'href'),
                              ('form', 'action'), ('button', 'formaction'), ('input', 'src'), ('track', 'src'),
                              ('area', 'href'), ('base', 'href'), ('meta', 'content')]:
                for el in soup.find_all(tag):
                    l = el.get(attr)
                    if l and not l.startswith(('data:', 'javascript:', 'mailto:', 'tel:', '#')):
                        fu = urljoin(url, l.strip())
                        if fu.startswith('//'): fu = ('https:' if url.startswith('https') else 'http:') + fu
                        ext = os.path.splitext(fu.split("?")[0])[-1].lower()
                        ib = any(p in fu for ps in BACKEND_PATTERNS.values() for p in ps)
                        if ext in FOLDERS or tag in ['img', 'script', 'link'] or ib:
                            (backend_assets if ib else assets).add(fu)
                            asset_types[ext] = asset_types.get(ext, 0) + 1
            for st in soup.find_all('style'):
                if st.string: assets.update(extract_assets_from_css(st.string, url))
            for cl in soup.find_all('link', rel='stylesheet')[:5]:
                if cl.get('href'):
                    fu = urljoin(url, cl.get('href'))
                    cc, _, _, _ = await fetch_with_retry(session, fu)
                    if cc:
                        try: assets.update(extract_assets_from_css(cc.decode('utf-8', errors='ignore'), fu))
                        except: pass
            all_assets = (list(assets) + list(backend_assets))[:MAX_ASSETS]

            bot.edit_message_text(format_text(f"📥 Downloading {len(all_assets)} assets...\n{create_progress_bar(0)}"), chat_id, status_msg.message_id, parse_mode=None)
            downloaded_files, failed_assets = [], []
            dc = bd = ts_total = 0
            sem = asyncio.Semaphore(CONCURRENT_DOWNLOADS)

            async def dl(au, i):
                async with sem:
                    try:
                        c, _, st, _ = await fetch_with_retry(session, au)
                        if c and len(c) < MAX_FILE_SIZE:
                            e = os.path.splitext(au.split("?")[0])[-1].lower()
                            fn = FOLDERS.get(e, 'unknown')
                            ib = au in backend_assets
                            if ib: fn = 'backend/detected'
                            fname = sanitize_filename(os.path.basename(au))
                            if not fname or fname == 'unnamed_file': fname = f"asset_{i}_{get_file_hash(c)}{e or '.bin'}"
                            return {'url': au, 'content': c, 'filename': fname, 'folder': fn, 'extension': e, 'size': len(c), 'is_backend': ib, 'success': True}
                    except Exception as e_: logger.error(f"dl err {au}: {e_}")
                    return {'url': au, 'success': False}

            for idx, task in enumerate(asyncio.as_completed([dl(u, i) for i, u in enumerate(all_assets)])):
                r = await task
                if r['success']:
                    dc += 1; ts_total += r['size']
                    if r['is_backend']: bd += 1
                    fp = os.path.join(base_folder, r['folder']); os.makedirs(fp, exist_ok=True)
                    fpath = os.path.join(fp, r['filename'])
                    try:
                        if r['extension'] in ['.js', '.css', '.html', '.htm', '.php', '.txt', '.json', '.xml', '.py', '.rb']:
                            try: open(fpath, 'w', encoding='utf-8').write(r['content'].decode('utf-8', errors='ignore'))
                            except: open(fpath, 'wb').write(r['content'])
                        else: open(fpath, 'wb').write(r['content'])
                        downloaded_files.append({'path': fpath, 'size': r['size'], 'folder': r['folder'], 'is_backend': r['is_backend']})
                    except Exception as e_:
                        logger.error(f"save err {r['filename']}: {e_}"); failed_assets.append(r['url'])
                else: failed_assets.append(r['url'])
                if idx % 10 == 0 or idx == len(all_assets) - 1:
                    bot.edit_message_text(format_text(f"📥 {len(all_assets)} assets...\n{create_progress_bar((idx+1)*100//max(1,len(all_assets)))}\n✅ {dc}/{len(all_assets)}\n🔧 {bd}"), chat_id, status_msg.message_id, parse_mode=None)

            hf = os.path.join(base_folder, 'html_files'); os.makedirs(hf, exist_ok=True)
            ip = os.path.join(hf, 'index.html')
            open(ip, 'w', encoding='utf-8').write(html_content.decode('utf-8', errors='ignore'))

            metadata.update({'scrap_id': scrap_id, 'url': url, 'timestamp': ts, 'domain': domain,
                'total_assets_found': len(all_assets), 'assets_downloaded': dc, 'backend_files_downloaded': bd,
                'assets_failed': len(failed_assets), 'asset_types': asset_types, 'total_size': ts_total})
            vulns = []
            for b in bf: vulns.extend(b.get('vulnerabilities', []))
            metadata['vulnerabilities_found'] = list(set(vulns))

            json.dump(metadata, open(os.path.join(base_folder, 'comprehensive_analysis.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
            json.dump({'backend_files': bf, 'detected_technologies': techs, 'vulnerability_summary': {
                'total_vulnerabilities': len(vulns), 'vulnerability_types': list(set(vulns)),
                'high_risk_files': [b for b in bf if b.get('vulnerabilities', [])]}},
                open(os.path.join(base_folder, 'backend_analysis.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
            if failed_assets:
                open(os.path.join(base_folder, 'failed_assets.txt'), 'w', encoding='utf-8').write("\n".join(failed_assets))

            bot.edit_message_text(format_text("📦 Creating ZIP..."), chat_id, status_msg.message_id, parse_mode=None)
            zip_filename = f"Advanced_Scrape_{domain}_{ts}.zip"
            zip_path = os.path.join(BASE_DIR, zip_filename)
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root, _, files in os.walk(base_folder):
                    for file in files:
                        fp = os.path.join(root, file); zf.write(fp, os.path.relpath(fp, base_folder))

            tt = time.time() - start_time
            stats = {'total_files': len(downloaded_files) + 1, 'total_size': ts_total, 'time_taken': tt,
                'domain': domain, 'scrap_id': scrap_id, 'backend_technologies': techs,
                'backend_files_found': len(bf), 'vulnerabilities_found': len(vulns), 'metadata': metadata}

            bot.edit_message_text(format_text("📤 Preparing final package..."), chat_id, status_msg.message_id, parse_mode=None)
            vt = f"⚠️ Vulns: {len(vulns)}" if vulns else "✅ No vulns"
            report = format_text(f"🎉 Complete!\n\n📋 {url[:50]}...\n📁 {domain}\n🆔 {scrap_id}\n🕐 {tt:.1f}s\n\n🛠️ {tm}\n\n📊 Files: {len(downloaded_files)+1}\n💾 {format_size(ts_total)}\n✅ {dc}/{len(all_assets)}\n🔧 {bd}\n❌ {len(failed_assets)}\n\n🔍 Backend: {len(bf)}\n{vt}\n\n📈 🖼️{metadata['images']} 📜{metadata['scripts']} 🎨{metadata['stylesheets']} 🔗{metadata['links']} 📝{metadata['forms']} 🔌{len(metadata['api_endpoints'])}")

            mk = InlineKeyboardMarkup()
            mk.row(InlineKeyboardButton("📊 Analysis", callback_data=f"analysis_{scrap_id}"), InlineKeyboardButton("🔧 Backend", callback_data=f"backend_{scrap_id}"))
            mk.row(InlineKeyboardButton("👨‍💻 Dev", url=f"https://t.me/{OWNER_USERNAME[1:] if OWNER_USERNAME.startswith('@') else OWNER_USERNAME}"), InlineKeyboardButton("⭐ Rate", callback_data="rate_bot"))

            try:
                send_zip_smart(chat_id, zip_path, zip_filename, report, reply_markup=mk)
                try: bot.delete_message(chat_id, status_msg.message_id)
                except: pass
                update_user_in_db(user_info['id'], user_info.get('username', 'unknown'), user_info.get('first_name', ''))
                increment_user_scrapes(user_info['id'])
                save_scraping_session({'session_id': scrap_id, 'user_id': user_info['id'], 'url': url,
                    'start_time': datetime.fromtimestamp(start_time).isoformat(), 'end_time': datetime.now().isoformat(),
                    'total_files': len(downloaded_files) + 1, 'total_size': ts_total, 'status': 'completed',
                    'backend_detected': ', '.join(techs)})
                notify_owner_about_scrape(user_info, url, stats, success=True)
            except Exception as e:
                logger.error(f"send zip err: {e}")
                bot.edit_message_text(format_text(f"❌ {str(e)[:100]}"), chat_id, status_msg.message_id, parse_mode=None)
            try: os.remove(zip_path); clean_directory(base_folder)
            except Exception as e: logger.error(f"cleanup err: {e}")
    except Exception as e:
        logger.error(f"scrape err: {e}")
        if status_msg:
            try: bot.edit_message_text(format_text(f"❌ {str(e)[:200]}"), chat_id, status_msg.message_id, parse_mode=None)
            except: pass
        notify_owner_about_scrape(user_info, url, {}, success=False, error_msg=str(e)[:200])

# ---- Channels + helpers ----
def load_user_data():
    try: return json.load(open(USER_DATA_FILE, 'r')) if os.path.exists(USER_DATA_FILE) else {}
    except: return {}

def save_user_data(d):
    try: json.dump(d, open(USER_DATA_FILE, 'w'), indent=2)
    except Exception as e: logger.error(f"save user err: {e}")

def create_verification_buttons():
    mk = InlineKeyboardMarkup()
    mk.row(InlineKeyboardButton("📢 Join Channel 1", url=CHANNEL1_LINK))
    mk.row(InlineKeyboardButton("📢 Join Channel 2", url=CHANNEL2_LINK))
    mk.row(InlineKeyboardButton("✅ Verify Membership", callback_data="verify_membership"))
    return mk

def send_welcome_image(chat_id):
    cap = format_text("✨ Welcome!\n\n🔹 Join channels to use\n🔹 Click Verify\n🔹 Send URL\n\n🛠️ Features:\n• Backend detection\n• Vuln scan\n• Dev Browser\n• Single HTML\n• Auto-split >49MB")
    try: bot.send_photo(chat_id, photo=WELCOME_IMAGE_URL, caption=cap, reply_markup=create_verification_buttons(), parse_mode=None)
    except Exception as e:
        logger.error(f"welcome img err: {e}"); bot.send_message(chat_id, cap, reply_markup=create_verification_buttons())

def check_channel_membership(uid):
    req = [c for c in (CHANNEL1_ID, CHANNEL2_ID) if c]
    if not req: return True
    j = 0
    for ch in req:
        try:
            m = bot.get_chat_member(ch, uid)
            if m.status in ("member", "administrator", "creator"): j += 1
        except Exception as e:
            msg = str(e).lower()
            if "user not found" in msg or "member not found" in msg: pass
            else: logger.error(f"membership check err {ch}: {e}"); j += 1
    return j >= len(req)

def notify_owner_about_scrape(u, url, st, success=True, error_msg=""):
    try:
        uid = u.get('id', 'Unknown'); un = u.get('username', 'Unknown'); fn = u.get('first_name', 'User')
        if success:
            m = format_text(f"🚀 Scraped!\n👤 {fn} (@{un})\n🆔 {uid}\n🔗 {url}\n\n📁 {st.get('total_files', 0)}\n📦 {format_size(st.get('total_size', 0))}\n⏱️ {st.get('time_taken', 0):.1f}s\n🛠️ {', '.join(st.get('backend_technologies', ['None']))}\n⚠️ {st.get('vulnerabilities_found', 0)}\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            m = format_text(f"❌ Failed\n👤 {fn} (@{un})\n🆔 {uid}\n🔗 {url}\n\n⚠️ {error_msg[:200]}\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        try: bot.send_message(OWNER_ID, m, parse_mode=None)
        except Exception as e: logger.error(f"notify err: {e}")
    except Exception as e: logger.error(f"notify err: {e}")

# ---- Commands ----
@bot.message_handler(commands=['start', 'help', 'about'])
def handle_start(message):
    u = {'id': message.from_user.id, 'username': message.from_user.username, 'first_name': message.from_user.first_name}
    update_user_in_db(u['id'], u['username'], u['first_name'])
    if not check_channel_membership(message.from_user.id):
        send_welcome_image(message.chat.id); return
    if message.text.startswith('/help'):
        t = format_text("🆘 Help\n\n📌 Send URL\n2. Auto-detect backend\n3. Vuln scan\n4. Download assets\n5. Get ZIP\n\n⚡ /start /menu /mode /devtools /stats /history /rate /admin")
        bot.reply_to(message, t, parse_mode=None, reply_markup=main_reply_keyboard())
    elif message.text.startswith('/about'):
        t = format_text(f"🤖 Advanced Web Scraper\nDev: {OWNER_USERNAME}\nVersion: 7.0\n\n• Backend detect\n• Vuln scan\n• Dev Browser (12 tools)\n• Single HTML\n• Auto-split >49MB\n• Reply keyboard")
        bot.reply_to(message, t, parse_mode=None, reply_markup=main_reply_keyboard())
    else:
        t = format_text(f"👋 Welcome {message.from_user.first_name}!\n\n🛠️ Send a URL:\n1. 🔍 Detect backend\n2. 🛡️ Scan vulns\n3. 📁 Discover files\n4. 📥 Download assets\n5. 📊 Send analysis\n\n👇 Buttons below:")
        bot.reply_to(message, t, parse_mode=None, reply_markup=main_reply_keyboard())

@bot.message_handler(commands=['stats'])
def handle_stats(message):
    try:
        c = sqlite3.connect(DB_FILE).cursor()
        c.execute('SELECT * FROM users WHERE user_id = ?', (message.from_user.id,))
        d = c.fetchone()
        if d:
            uid, un, fn, jd, la, ts_, ta, tsz, bn = d
            ns = c.execute('SELECT COUNT(*) FROM scraping_sessions WHERE user_id = ?', (uid,)).fetchone()[0]
            t = format_text(f"📊 Stats\n\n👤 @{un} ({fn})\n📅 {str(jd)[:10]}\n🕒 {str(la)[:19]}\n🚀 {ts_}\n📊 {ns}\n📦 {ta}\n💾 {format_size(tsz)}\n🔒 {'✅ Active' if not bn else '❌ Banned'}")
        else: t = format_text("📊 No stats yet.")
        c.connection.close()
        bot.reply_to(message, t, parse_mode=None, reply_markup=main_reply_keyboard())
    except Exception as e:
        logger.error(f"stats err: {e}"); bot.reply_to(message, format_text("❌ Error"), parse_mode=None)

@bot.message_handler(commands=['mode'])
def handle_mode(message):
    if not check_channel_membership(message.from_user.id): send_welcome_image(message.chat.id); return
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(InlineKeyboardButton("📦 Full ZIP", callback_data="setmode_full"), InlineKeyboardButton("📄 Single HTML", callback_data="setmode_single"))
    cur = USER_SCRAPE_MODE.get(message.from_user.id, 'full')
    bot.reply_to(message, format_text(f"⚙️ Mode: {cur.upper()}\n\nChoose:"), reply_markup=mk, parse_mode=None)

@bot.callback_query_handler(func=lambda call: call.data.startswith("setmode_"))
def handle_setmode(call):
    m = call.data.split("_", 1)[1]; USER_SCRAPE_MODE[call.from_user.id] = m
    lbl = "📦 FULL ZIP" if m == "full" else "📄 SINGLE HTML"
    bot.answer_callback_query(call.id, f"Mode: {m}")
    bot.edit_message_text(format_text(f"✅ {lbl}\n\nSend URL."), call.message.chat.id, call.message.message_id, parse_mode=None)

@bot.message_handler(commands=['devtools'])
def handle_devtools(message):
    if not check_channel_membership(message.from_user.id): send_welcome_image(message.chat.id); return
    bot.reply_to(message, format_text("🛠️ Dev Browser:"), reply_markup=dev_tools_keyboard(), parse_mode=None)

@bot.callback_query_handler(func=lambda call: call.data.startswith("dev_"))
def handle_dev_callback(call):
    if call.data == "dev_close":
        try: bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        bot.answer_callback_query(call.id, "Closed"); return
    t = call.data[4:]; USER_DEV_TOOL[call.from_user.id] = t
    bot.answer_callback_query(call.id, f"Send URL for {DEV_TOOLS.get(t, t)}")
    bot.send_message(call.message.chat.id, format_text(f"🛠️ {DEV_TOOLS.get(t, t)}\n\n🔗 Send URL:"), parse_mode=None)

# ---- Inline menu ----
def main_menu_keyboard():
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(InlineKeyboardButton("🚀 Start Scrape", callback_data="menu_scrape"), InlineKeyboardButton("📚 Guide", callback_data="menu_help"))
    mk.add(InlineKeyboardButton("📊 Stats", callback_data="menu_stats"), InlineKeyboardButton("🗂️ History", callback_data="menu_history"))
    mk.add(InlineKeyboardButton("🛠️ Dev Tools", callback_data="menu_devtools"), InlineKeyboardButton("⚙️ Mode", callback_data="menu_mode"))
    mk.add(InlineKeyboardButton("⭐ Rate", callback_data="menu_rate"), InlineKeyboardButton("ℹ️ About", callback_data="menu_about"))
    mk.add(InlineKeyboardButton("👨‍💻 Dev", url=f"https://t.me/{OWNER_USERNAME[1:] if OWNER_USERNAME.startswith('@') else OWNER_USERNAME}"))
    return mk

@bot.message_handler(commands=['menu'])
def handle_menu_command(message):
    if not check_channel_membership(message.from_user.id): send_welcome_image(message.chat.id); return
    bot.send_message(message.chat.id, format_text("🏛️ Menu:"), reply_markup=main_menu_keyboard(), parse_mode=None)
    bot.send_message(message.chat.id, format_text("💡 Reply keyboard 👇"), reply_markup=main_reply_keyboard(), parse_mode=None)

@bot.callback_query_handler(func=lambda call: call.data.startswith("menu_"))
def handle_menu(call):
    cid = call.message.chat.id
    if not check_channel_membership(call.from_user.id):
        bot.answer_callback_query(call.id, "Join channels first", show_alert=True); return
    d = call.data
    try:
        if d == "menu_scrape": bot.answer_callback_query(call.id, "Send URL"); bot.send_message(cid, format_text("🔗 Send URL:"), parse_mode=None)
        elif d == "menu_help": bot.answer_callback_query(call.id); bot.send_message(cid, format_text("1. Send URL\n2. Detect\n3. Get ZIP"), parse_mode=None)
        elif d == "menu_stats": bot.answer_callback_query(call.id); handle_stats(call.message)
        elif d == "menu_history": bot.answer_callback_query(call.id); handle_history(call.message)
        elif d == "menu_devtools": bot.answer_callback_query(call.id); bot.send_message(cid, format_text("🛠️ Dev Browser:"), reply_markup=dev_tools_keyboard(), parse_mode=None)
        elif d == "menu_mode": bot.answer_callback_query(call.id); handle_mode(call.message)
        elif d == "menu_rate": bot.answer_callback_query(call.id); handle_rate(call.message)
        elif d == "menu_about": bot.answer_callback_query(call.id); bot.send_message(cid, format_text(f"Advanced Web Scraper\nDev: {OWNER_USERNAME}\nVersion: 7.0"), parse_mode=None)
    except Exception as e:
        logger.error(f"menu err: {e}"); bot.answer_callback_query(call.id, "Error", show_alert=True)

# ---- Admin ----
def admin_menu_keyboard():
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(InlineKeyboardButton("📊 Live Stats", callback_data="adm_stats"), InlineKeyboardButton("👥 Users", callback_data="adm_users"))
    mk.add(InlineKeyboardButton("📣 Broadcast", callback_data="adm_broadcast"), InlineKeyboardButton("🧹 Clean", callback_data="adm_clean"))
    mk.add(InlineKeyboardButton("🔁 Refresh", callback_data="adm_refresh"), InlineKeyboardButton("❌ Close", callback_data="adm_close"))
    return mk

@bot.message_handler(commands=['admin'])
def handle_admin(message):
    if not _is_owner(message.from_user.id):
        bot.reply_to(message, format_text("Admin only."), parse_mode=None); return
    bot.send_message(message.chat.id, format_text(f"🛠️ Admin\n\nOwner: {OWNER_USERNAME}"), reply_markup=admin_menu_keyboard(), parse_mode=None)

_pending_broadcast = set()

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_"))
def handle_admin_actions(call):
    if not _is_owner(call.from_user.id): bot.answer_callback_query(call.id, "Admin only", show_alert=True); return
    d = call.data; cid = call.message.chat.id
    try:
        if d == "adm_stats":
            t = format_text(f"Stats\n\nUsers: {total_users_count()}\nScrapes: {total_scrapes_count()}\nSessions: {total_sessions_count()}\nUptime: {int(time.time()-start_bot_time)}s")
            bot.edit_message_text(t, cid, call.message.message_id, reply_markup=admin_menu_keyboard(), parse_mode=None)
        elif d == "adm_users":
            rows = _db_query("SELECT user_id, username, first_name, total_scrapes, banned FROM users ORDER BY total_scrapes DESC LIMIT 25")
            if not rows: bot.answer_callback_query(call.id, "No users", show_alert=True); return
            t = format_text("Users:\n\n" + "\n".join(f"• {str(r['first_name'])[:14]} @{r['username'] or '?'} — {r['total_scrapes']}" + (" [BANNED]" if r['banned'] else "") for r in rows))
            bot.edit_message_text(t, cid, call.message.message_id, reply_markup=admin_menu_keyboard(), parse_mode=None)
        elif d == "adm_broadcast":
            bot.edit_message_text(format_text("Reply with broadcast text (or /cancel)."), cid, call.message.message_id, parse_mode=None)
            _pending_broadcast.add(cid); bot.answer_callback_query(call.id)
        elif d == "adm_clean":
            clean_directory(BASE_DIR); init_database(); os.makedirs(BASE_DIR, exist_ok=True)
            bot.edit_message_text(format_text("Cleaned."), cid, call.message.message_id, reply_markup=admin_menu_keyboard(), parse_mode=None)
        elif d == "adm_refresh":
            bot.edit_message_text(format_text("Admin\n\nSelect:"), cid, call.message.message_id, reply_markup=admin_menu_keyboard(), parse_mode=None)
            bot.answer_callback_query(call.id, "Refreshed")
        elif d == "adm_close": bot.delete_message(cid, call.message.message_id); bot.answer_callback_query(call.id, "Closed")
    except Exception as e: logger.error(f"admin err: {e}"); bot.answer_callback_query(call.id, "Error", show_alert=True)

@bot.message_handler(func=lambda m: m.chat.id in _pending_broadcast and _is_owner(m.from_user.id))
def handle_broadcast_text(message):
    _pending_broadcast.discard(message.chat.id)
    if message.text.strip().lower() == "/cancel": bot.reply_to(message, format_text("Cancelled."), parse_mode=None); return
    ids = get_all_user_ids(); sent = fail = 0
    for uid in ids:
        try: bot.send_message(uid, message.text, parse_mode=None); sent += 1
        except: fail += 1
    bot.reply_to(message, format_text(f"Sent: {sent}\nFailed: {fail}"), parse_mode=None)

# ---- Rate ----
@bot.message_handler(commands=['rate'])
def handle_rate(message):
    if not check_channel_membership(message.from_user.id): send_welcome_image(message.chat.id); return
    mk = InlineKeyboardMarkup(row_width=5)
    mk.add(*[InlineKeyboardButton(s, callback_data=f"rate_{s}") for s in ["1⭐", "2⭐", "3⭐", "4⭐", "5⭐"]])
    bot.reply_to(message, format_text("⭐ Rate:"), reply_markup=mk, parse_mode=None)

@bot.callback_query_handler(func=lambda call: call.data.startswith("rate_") or call.data == "rate_bot")
def handle_rate_callback(call):
    try:
        if call.data == "rate_bot":
            mk = InlineKeyboardMarkup(row_width=5)
            mk.add(*[InlineKeyboardButton(s, callback_data=f"rate_{s}") for s in ["1⭐", "2⭐", "3⭐", "4⭐", "5⭐"]])
            bot.send_message(call.message.chat.id, format_text("⭐ Rate:"), reply_markup=mk, parse_mode=None)
            bot.answer_callback_query(call.id); return
        st = call.data.split("_", 1)[1]; n = int(st.replace("⭐", ""))
        r = _load_ratings(); uid = str(call.from_user.id)
        prev = r["voters"].get(uid)
        if prev is not None: r["total"] = r["total"] - prev + n
        else: r["total"] += n; r["count"] += 1
        r["voters"][uid] = n; _save_ratings(r)
        avg = (r["total"] / r["count"]) if r["count"] else 0
        bot.answer_callback_query(call.id, f"Thanks! {st}")
        bot.edit_message_text(format_text(f"Thanks {st}!\n\nAverage: {avg:.1f}⭐ ({r['count']} votes)"), call.message.chat.id, call.message.message_id, parse_mode=None)
    except Exception as e: logger.error(f"rate err: {e}"); bot.answer_callback_query(call.id, "Error", show_alert=True)

# ---- History ----
HISTORY_PAGE_SIZE = 5

def get_user_sessions(uid, limit=30):
    return _db_query("SELECT session_id, url, start_time, end_time, total_files, total_size, status FROM scraping_sessions WHERE user_id = ? ORDER BY start_time DESC LIMIT ?", (uid, limit))

def _session_line(s):
    ic = "✅" if s["status"] == "completed" else ("⏳" if s["status"] == "running" else "❌")
    return f"{ic} {str(s['session_id'])[:10]}\n   🔗 {str(s['url'])[:40]}\n   📦 {s['total_files'] or 0} · {format_size(s['total_size'])}"

@bot.message_handler(commands=['history'])
def handle_history(message):
    if not check_channel_membership(message.from_user.id): send_welcome_image(message.chat.id); return
    rows = get_user_sessions(message.from_user.id)
    if not rows: bot.reply_to(message, format_text("🗂️ No history."), reply_markup=main_reply_keyboard(), parse_mode=None); return
    _send_history_page(message.chat.id, message.from_user.id, rows, 0, None)

def _send_history_page(cid, uid, rows, page, mid=None):
    total = len(rows); pages = max(1, (total + HISTORY_PAGE_SIZE - 1) // HISTORY_PAGE_SIZE)
    chunk = rows[page * HISTORY_PAGE_SIZE:(page + 1) * HISTORY_PAGE_SIZE]
    body = "\n".join(_session_line(s) for s in chunk) if chunk else "—"
    txt = format_text(f"🗂️ History\n\n{body}\n\n📄 {page+1}/{pages} · Total {total}")
    mk = InlineKeyboardMarkup(row_width=2); nav = []
    if page > 0: nav.append(InlineKeyboardButton("⬅️", callback_data=f"hist_{uid}_{page-1}"))
    if page < pages - 1: nav.append(InlineKeyboardButton("➡️", callback_data=f"hist_{uid}_{page+1}"))
    if nav: mk.add(*nav)
    mk.add(InlineKeyboardButton("🔄", callback_data=f"hist_{uid}_{page}"))
    if mid: bot.edit_message_text(txt, cid, mid, reply_markup=mk)
    else: bot.send_message(cid, txt, reply_markup=mk)

@bot.callback_query_handler(func=lambda call: call.data.startswith("hist_"))
def handle_history_callback(call):
    if not check_channel_membership(call.from_user.id): bot.answer_callback_query(call.id, "Join channels", show_alert=True); return
    try:
        _, us, ps = call.data.split("_"); u = int(us); p = int(ps)
        if u != call.from_user.id and not _is_owner(call.from_user.id): bot.answer_callback_query(call.id, "Not yours", show_alert=True); return
        rows = get_user_sessions(u)
        if not rows: bot.answer_callback_query(call.id, "No history", show_alert=True); return
        _send_history_page(call.message.chat.id, u, rows, p, call.message.message_id)
        bot.answer_callback_query(call.id)
    except Exception as e: logger.error(f"hist err: {e}"); bot.answer_callback_query(call.id, "Error", show_alert=True)

# ---- Analysis / verify ----
@bot.callback_query_handler(func=lambda call: call.data.startswith("analysis_"))
def handle_analysis_view(call):
    try:
        sid = call.data.split("_")[1]
        bot.send_message(call.message.chat.id, format_text(f"📊 Analysis {sid}\n\nFull report in ZIP."), parse_mode=None)
        bot.answer_callback_query(call.id, "📊")
    except Exception as e: bot.answer_callback_query(call.id, f"Err: {str(e)[:50]}", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("backend_"))
def handle_backend_report(call):
    try:
        sid = call.data.split("_")[1]
        bot.send_message(call.message.chat.id, format_text(f"🔧 Backend {sid}\n\nFull report in ZIP."), parse_mode=None)
        bot.answer_callback_query(call.id, "🔧")
    except Exception as e: bot.answer_callback_query(call.id, f"Err: {str(e)[:50]}", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "verify_membership")
def handle_verification(call):
    try:
        if check_channel_membership(call.from_user.id):
            bot.answer_callback_query(call.id, "✅ Verified!")
            bot.delete_message(call.message.chat.id, call.message.message_id)
            bot.send_message(call.message.chat.id, format_text("✨ Welcome!\n\nSend any URL:\nhttp:// or https://"), reply_markup=main_reply_keyboard(), parse_mode=None)
            update_user_in_db(call.from_user.id, call.from_user.username, call.from_user.first_name)
        else: bot.answer_callback_query(call.id, "❌ Join channels first!", show_alert=True)
    except Exception as e: logger.error(f"verify err: {e}"); bot.answer_callback_query(call.id, "❌ Failed", show_alert=True)

# ---- Catch-all handler ----
@bot.message_handler(func=lambda message: True)
def handle_url(message):
    text = (message.text or '').strip(); uid = message.from_user.id
    action = REPLY_ACTIONS.get(text)
    if action == "mode_full":
        USER_SCRAPE_MODE[uid] = 'full'
        bot.reply_to(message, format_text("✅ FULL ZIP\n\nSend URL."), reply_markup=main_reply_keyboard(), parse_mode=None); return
    if action == "mode_single":
        USER_SCRAPE_MODE[uid] = 'single_html'
        bot.reply_to(message, format_text("✅ SINGLE HTML\n\nSend URL."), reply_markup=main_reply_keyboard(), parse_mode=None); return
    if action == "dev_tools":
        if not check_channel_membership(uid): send_welcome_image(message.chat.id); return
        bot.reply_to(message, format_text("🛠️ Dev Browser:"), reply_markup=dev_tools_keyboard(), parse_mode=None); return
    if action == "stats": handle_stats(message); return
    if action == "history": handle_history(message); return
    if action == "rate": handle_rate(message); return
    if action == "help": message.text = '/help'; handle_start(message); return
    if action == "menu": message.text = '/menu'; handle_menu_command(message); return

    if not check_channel_membership(uid): send_welcome_image(message.chat.id); return

    def _norm(u):
        if u.startswith(('http://', 'https://')): return u
        if re.match(r'^[a-zA-Z0-9][a-zA-Z0-9-]*\.[a-zA-Z]{2,}(/.*)?$', u): return "https://" + u
        return None

    if uid in USER_DEV_TOOL:
        tool = USER_DEV_TOOL.pop(uid)
        url = _norm(text)
        if not url: bot.reply_to(message, format_text("❌ Invalid URL"), parse_mode=None); return
        bot.reply_to(message, format_text(f"🛠️ {DEV_TOOLS.get(tool, tool)}..."), parse_mode=None)
        def _run_dev():
            try:
                r = asyncio.run(run_dev_tool(url, tool))
                if len(r) > 3500:
                    fn = f"dev_{tool}_{int(time.time())}.txt"; os.makedirs(BASE_DIR, exist_ok=True)
                    fp = os.path.join(BASE_DIR, fn); open(fp, 'w', encoding='utf-8').write(r)
                    with open(fp, 'rb') as f: bot.send_document(message.chat.id, f, caption=format_text(f"🛠️ {DEV_TOOLS.get(tool, tool)}"), visible_file_name=fn)
                    try: os.remove(fp)
                    except: pass
                else: bot.send_message(message.chat.id, r)
            except Exception as e:
                logger.error(f"dev thread err: {e}")
                try: bot.send_message(message.chat.id, f"❌ {str(e)[:200]}")
                except: pass
        threading.Thread(target=_run_dev, daemon=True).start(); return

    url = _norm(text)
    if not url:
        bot.reply_to(message, format_text("❌ URL needs http:// or https://\n\nUse menu buttons."), reply_markup=main_reply_keyboard(), parse_mode=None); return

    mode = USER_SCRAPE_MODE.get(uid, 'full')
    u = {'id': uid, 'username': message.from_user.username, 'first_name': message.from_user.first_name}
    def _run():
        try: asyncio.run(scrape_website_with_backend_detection(url, message.chat.id, u, mode=mode))
        except Exception as e: logger.error(f"scrape thread err: {e}")
    threading.Thread(target=_run, daemon=True).start()

# ---- DB helpers ----
def _db_query(sql, params=()):
    c = sqlite3.connect(DB_FILE); c.row_factory = sqlite3.Row
    r = c.cursor().execute(sql, params).fetchall(); c.close(); return r

def _db_exec(sql, params=()):
    c = sqlite3.connect(DB_FILE); c.execute(sql, params); c.commit(); c.close()

def _is_owner(uid):
    try: return int(uid) == int(OWNER_ID)
    except: return False

def total_users_count():
    r = _db_query("SELECT COUNT(*) AS c FROM users"); return r[0]["c"] if r else 0

def total_scrapes_count():
    r = _db_query("SELECT COALESCE(SUM(total_scrapes),0) AS c FROM users"); return r[0]["c"] if r else 0

def total_sessions_count():
    r = _db_query("SELECT COUNT(*) AS c FROM scraping_sessions"); return r[0]["c"] if r else 0

def get_all_user_ids(): return [r["user_id"] for r in _db_query("SELECT user_id FROM users WHERE banned = 0")]

def set_user_banned(uid, b): _db_exec("UPDATE users SET banned = ? WHERE user_id = ?", (1 if b else 0, uid))

def get_user_banned(uid):
    r = _db_query("SELECT banned FROM users WHERE user_id = ?", (uid,)); return (r[0]["banned"] == 1) if r else False

def _load_ratings():
    try: return json.load(open(RATINGS_FILE, 'r')) if os.path.exists(RATINGS_FILE) else {"total": 0, "count": 0, "voters": {}}
    except: return {"total": 0, "count": 0, "voters": {}}

def _save_ratings(r):
    try: json.dump(r, open(RATINGS_FILE, 'w'), indent=2)
    except Exception as e: logger.error(f"save ratings err: {e}")

# ---- Startup ----
def init_system():
    os.makedirs(BASE_DIR, exist_ok=True); init_database()
    for sub in ['sessions', 'reports', 'temp', 'backups']: os.makedirs(os.path.join(BASE_DIR, sub), exist_ok=True)
    logger.info("✅ System initialized")

start_bot_time = time.time()

def run_bot():
    logger.info("🚀 Advanced Web Scraper v7.0 Starting...")
    try:
        bot.send_message(OWNER_ID, format_text(f"🤖 Started!\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n⚡ v7.0\n📊 Features:\n• Backend detect\n• Vuln scan\n• Dev Browser\n• Single HTML\n• Auto-split >49MB\n• Reply keyboard"), parse_mode=None)
    except Exception as e: logger.error(f"startup notify err: {e}")
    while True:
        try: bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except KeyboardInterrupt: logger.info("Stopped"); break
        except Exception as e: logger.error(f"Bot err: {e}"); time.sleep(10)

if __name__ == '__main__':
    init_system()
    bot.set_my_commands([
        telebot.types.BotCommand("/start", "Start"),
        telebot.types.BotCommand("/menu", "Menu"),
        telebot.types.BotCommand("/mode", "Full ZIP or Single HTML"),
        telebot.types.BotCommand("/devtools", "Dev Browser"),
        telebot.types.BotCommand("/help", "Help"),
        telebot.types.BotCommand("/stats", "Stats"),
        telebot.types.BotCommand("/history", "History"),
        telebot.types.BotCommand("/rate", "Rate"),
        telebot.types.BotCommand("/admin", "Admin panel"),
    ])
    run_bot()