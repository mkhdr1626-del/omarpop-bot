#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوت تليجرام: ينشر أخبار الدراما الكورية مترجمة للعربي في قناة عمر.

نسخة 2:
- كل الكلام اللي بيظهر في القناة عربي، العنوان والملخص الاتنين مترجمين.
- شكل البوست زي قناة «اخبار كيدراما»: سطر نوع الخبر، بعده العنوان،
  بعده الملخص في اقتباس، وبعده إيموجي، وفي الآخر المنشن والمصدر.
- الترتيب بقى بالتاريخ الحقيقي (مش بالاسم)، وأول تشغيل بينشر آخر
  كام خبر بدل ما يرميهم كلهم.

بيشتغل على بلتيز أو أي سيرفر فيه بايثون 3، من غير أي مكتبات خارجية.

طريقة التشغيل:
    python3 main.py

ولو عايز تشوف شكل البوست قبل ما ينشر فعلاً:
    DRY_RUN=1 python3 main.py
"""

# =====================================================================
# 1) التوكن
# =====================================================================
# التوكن الصح بيتحط في إعدادات التطبيق على بلتيز: Environment -> BOT_TOKEN.
# اللي تحت ده توكن قديم متسجل هنا كخطة احتياطية بس، عشان البوت يقوم
# حتى لو الإعداد مش متظبط. لو عملت Revoke للتوكن ده، لازم تحط الجديد
# في BOT_TOKEN، وبعدها اللي تحت ده مبقاش بيعمل حاجة.
# ومتحطش أي توكن جديد في الملف ده، ولا في جيت هاب، ولا تبعته لحد.
HARDCODED_TOKEN = '8639905690:AAFYufUwPpLXs2EwK9lsdkuwCXEs-l2DREA'

# =====================================================================
# 2) الإعدادات
# =====================================================================
CHANNEL = '-1005781198306'      # آي دي القناة اللي البوت ينشر فيها
CHANNEL_USER = 'gwsggsv'        # يوزر القناة، عشان نقرا صفحتها العامة ونتأكد إن الخبر مش منشور
MENTION = '@OmarPOPe'           # المنشن اللي بيتحط في آخر كل بوست
CHECK_MINUTES = 10              # كل قد إيه يفحص المصدر (بالدقايق) = 600 ثانية
MAX_POSTS_PER_RUN = 3           # أقصى عدد بوستات في الدورة الواحدة
COLD_START_MAX_AGE_HOURS = 48   # أول تشغيل: مينشرش خبر أقدم من كده
STATE_FILE = 'posted_state.json'  # ملف بيحفظ الأخبار اللي اتنشرت
SUMMARY_LIMIT = 900             # أقصى طول للملخص العربي (حروف)
MAX_TRANSLATE_RETRIES = 3       # كام مرة نحاول نترجم الخبر قبل ما نسيبه

# =====================================================================
# 3) المصادر
# =====================================================================
# المصدر الأساسي: RSS موقع Soompi (أكبر موقع إنجليزي لأخبار الدراما الكورية).
SOOMPI_FEED = 'https://www.soompi.com/feed'

# لو Soompi وقع، بيجرب Google News RSS (كوري دراما بس).
GOOGLE_NEWS_FEED = ('https://news.google.com/rss/search?q=korean+drama+OR+kdrama'
                    '&hl=en-US&gl=US&ceid=US:en')

UA = 'Mozilla/5.0 (X11; Linux x86_64) kdrama-bot/2.0'

# =====================================================================
# 4) استيراد المكتبات (كلها من مكتبة بايثون القياسية)
# =====================================================================
import html as htmlmod
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

DRY_RUN = os.environ.get('DRY_RUN', '') not in ('', '0', 'false', 'False')

# التوكن: إعدادات التطبيق الأول، والاحتياطي لو الإعداد مش موجود
ENV_TOKEN = (os.environ.get('BOT_TOKEN') or '').strip()
TOKEN = ENV_TOKEN or HARDCODED_TOKEN


def _state_dir():
    """أول مكان نقدر نكتب فيه. لو بلتيز بيدّي مساحة دائمة هنستخدمها."""
    for d in (os.environ.get('STATE_DIR') or '', '/data', '/app/data',
              os.path.dirname(os.path.abspath(__file__)), '/tmp'):
        if not d:
            continue
        try:
            if os.path.isdir(d) and os.access(d, os.W_OK):
                return d
        except Exception:
            pass
    return '/tmp'


STATE_PATH = os.path.join(_state_dir(), STATE_FILE)


def log(msg):
    print('%s | %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg), flush=True)


# =====================================================================
# 5) أدوات الشبكة
# =====================================================================
def http_get(url, timeout=25, headers=None):
    """طلب GET بسيط بـ urllib. بيرجع نص، أو بيرمي Exception."""
    hdrs = {
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
    }
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return raw.decode('utf-8', 'replace')


def clean_text(s):
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<style.*?</style>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = htmlmod.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()


# =====================================================================
# 6) قراءة المصدر
# =====================================================================
def parse_feed(xml_text):
    """بيرجع list من dict فيه: id, title, link, categories, published, ts."""
    items = []
    root = ET.fromstring(xml_text)

    def txt(node, tag):
        el = node.find(tag)
        return clean_text(el.text or '') if el is not None else ''

    for it in root.iter('item'):
        cats = [clean_text(c.text or '') for c in it.findall('category')]
        guid = txt(it, 'guid')
        link = txt(it, 'link')
        published = txt(it, 'pubDate')
        items.append({
            'id': guid or link,
            'title': txt(it, 'title'),
            'link': link,
            'categories': [c for c in cats if c],
            'published': published,
            'published_ts': _parse_date(published),
            'description': txt(it, 'description'),
        })
    return items


def _parse_date(value):
    """تاريخ RSS -> timestamp. بيرجع 0 لو مش عارف يقراه."""
    if not value:
        return 0
    try:
        return parsedate_to_datetime(value).timestamp()
    except Exception:
        return 0


def fetch_items():
    """بيجرب Soompi الأول، ولو فشل بيجرب Google News. بيرجع (items, source_name)."""
    try:
        items = parse_feed(http_get(SOOMPI_FEED))
        if items:
            for i in items:
                i['source_name'] = 'Soompi'
            return items, 'Soompi'
        log('Soompi رجع فاضي')
    except Exception as e:
        log('فشل قراءة Soompi: %s: %s' % (type(e).__name__, e))
    try:
        items = parse_feed(http_get(GOOGLE_NEWS_FEED))
        if items:
            for i in items:
                i['source_name'] = 'Google News'
            return items, 'Google News'
    except Exception as e:
        log('فشل قراءة Google News كمان: %s: %s' % (type(e).__name__, e))
    return [], None


# =====================================================================
# 7) فلتر: دراما كورية بس
# =====================================================================
# كلمات بتدل إن الخبر مش كوري (دراما صيني / ياباني / تايلاندي...)
NOT_KOREAN = re.compile(
    r'(\b[cdj]\s*-\s*drama\b|\bcdrama\b|\bjdrama\b|\bkdrama\b(?=.*(?:chinese|japanese))|'
    r'chinese\s+drama|japanese\s+drama|thai\s+drama|taiwanese\s+drama|'
    r'filipino\s+drama|mainland\s+china|\bc-ent\b|\bj-ent\b)',
    re.I,
)

# كلمات بتدل إنه خبر دراما/مسلسلات (مش ألبوم أو حفلة)
DRAMA_HINT = re.compile(
    r'\b(drama|dramas|series|episode|episodes|premiere|cast|casting|teaser|'
    r'recap|ratings|k-drama|kdrama)\b', re.I)


def is_korean_drama(item):
    cats = [c.lower() for c in item['categories']]
    title = item['title']
    blob = title + ' ' + ' '.join(item['categories'])

    # لازم يكون فيه تصنيف دراما
    if not any(c.startswith('drama') for c in cats):
        return False

    # وميكونش خبر كيبوب بحت
    if 'kpop' in cats and not DRAMA_HINT.search(title):
        return False

    if NOT_KOREAN.search(blob):
        return False

    return True


# =====================================================================
# 8) تجميع ملخص من الخبر
# =====================================================================
STOP_PARAGRAPH = re.compile(
    r'(read the full statement|read the full article|the post .* appeared first on soompi|'
    r'source\s*\(|sharedaddy|share this|follow us|subscribe)',
    re.I,
)


def article_paragraphs(url):
    """بيجيب أول فقرات من صفحة الخبر نفسه. بيرجع نص إنجليزي، أو '' لو فشل."""
    try:
        page = http_get(url, timeout=25)
    except Exception as e:
        log('مش قادر أفتح الخبر: %s: %s' % (type(e).__name__, e))
        return ''
    m = re.search(r'<div[^>]+class="[^"]*article-content[^"]*"[^>]*>(.*)', page, re.S)
    if not m:
        return ''
    body = m.group(1)
    body = body.split('<div class="sharedaddy')[0]
    body = body.split('id="comments"')[0]
    out = []
    total = 0
    for p in re.findall(r'<p[^>]*>(.*?)</p>', body, re.S):
        t = clean_text(p)
        if len(t) < 40:
            continue
        if STOP_PARAGRAPH.search(t):
            continue
        if re.match(r'^(photo|image|credit|copyright)\b', t, re.I):
            continue
        out.append(t)
        total += len(t)
        if total >= 1100:
            break
    text = ' '.join(out)
    if len(text) > 1100:
        cut = text.rfind('. ', 0, 1100)
        if cut > 300:
            text = text[:cut + 1]
    return text.strip()


def english_summary(item):
    """نص إنجليزي فيه حقائق الخبر: من صفحة الخبر لو قدرت، وإلا من وصف الـ RSS."""
    text = article_paragraphs(item['link'])
    if len(text) >= 120:
        return text
    desc = re.sub(r'Continue reading.*$', '', item.get('description') or '', flags=re.S).strip()
    desc = re.sub(r'The post .*? appeared first on Soompi\.?', '', desc).strip()
    if len(desc) >= 60:
        return desc
    return item['title']


# =====================================================================
# 9) الترجمة (مجانية من غير أي مفتاح)
# =====================================================================
def _tr_google(text):
    url = ('https://translate.googleapis.com/translate_a/single'
           '?client=gtx&sl=en&tl=ar&dt=t&q=' + urllib.parse.quote(text))
    data = json.loads(http_get(url, timeout=25))
    return ''.join(part[0] for part in data[0] if part and part[0])


def _tr_mymemory(text):
    url = ('https://api.mymemory.translated.net/get?q=' +
           urllib.parse.quote(text) + '&langpair=en|ar')
    data = json.loads(http_get(url, timeout=25))
    if str(data.get('responseStatus')) != '200':
        raise RuntimeError('MyMemory status %s' % data.get('responseStatus'))
    out = (data.get('responseData') or {}).get('translatedText') or ''
    if not out or 'MYMEMORY WARNING' in out.upper():
        raise RuntimeError('MyMemory limit')
    return out


def chunk(text, size=1800):
    """تقسيم النص عند آخر نقطة قبل الحد الأقصى."""
    parts = []
    while len(text) > size:
        cut = max(text.rfind('. ', 0, size), text.rfind('! ', 0, size),
                  text.rfind('? ', 0, size))
        if cut < size // 3:
            cut = text.rfind(' ', 0, size)
        if cut <= 0:
            cut = size
        parts.append(text[:cut + 1].strip())
        text = text[cut + 1:].strip()
    if text:
        parts.append(text)
    return parts


ARABIC_RE = re.compile(r'[\u0600-\u06FF]')

# كلمات مترجمة غلط على طول، بنصلحها بعد الترجمة
GLOSSARY = [
    (r'\bكي\s*دراما\b', 'دراما كورية'),
    (r'\bكيدراما\b', 'دراما كورية'),
    (r'\bسوومبي\b', 'Soompi'),
    (r'\bسومبي\b', 'Soompi'),
    (r'\bدراما\s+كيه\b', 'دراما كورية'),
    # جوجل بيسمي المسلسل «فيلم» أو «برنامج» ساعات، وكل اللي هنا دراما
    (r'في فيلم «', 'في دراما «'),
    (r'\bفيلم «', 'دراما «'),
    (r'\bبرنامج «', 'دراما «'),
    (r'\bفيلم\s+(?=[A-Z])', 'دراما '),
    (r'\bبرنامج\s+(?=[A-Z])', 'دراما '),
]


def polish_ar(text):
    """تنظيف عربي بعد الترجمة: علامات تنصيص، كلمات مترجمة غلط، مسافات وترقيم."""
    if not text:
        return ''
    s = text.replace('\u201c', '"').replace('\u201d', '"').replace('\u2018', "'").replace('\u2019', "'")
    # عناوين الأعمال بين علامتي تنصيص -> «»
    s = re.sub(r'"([^"\n]{2,70})"', '«\\1»', s)
    for pat, rep in GLOSSARY:
        s = re.sub(pat, rep, s, flags=re.I)
    s = re.sub(r'(?<=\S)\s+([\u060c\u061b:.!?])', r'\1', s)
    s = re.sub(r'([\u060c\u061b:])(?=\S)', r'\1 ', s)
    s = re.sub(r'\.{3,}', '\u2026', s)
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'^[\s\u060c.:\u061b-]+', '', s)
    return s.strip()


def translate_ar(text, prefer='google'):
    """ترجمة إنجليزي -> عربي.

    بترجع (النص، نجحت؟). لو الاتنين فشلوا بترجع النص الإنجليزي زي ما هو
    ونجحت؟ = False، وساعتها البوست بيتأجل للدورة الجاية بدل ما ينشر إنجليزي.

    prefer='google' الأول لأنه أدق في العربي، ولو فشل بنجرب MyMemory.
    """
    if not text.strip():
        return '', True
    out = []
    ok = True
    for part in chunk(text):
        pairs = [('google', _tr_google), ('mymemory', _tr_mymemory)]
        if prefer == 'mymemory' and len(part.encode('utf-8')) < 450:
            pairs.reverse()
        translated = None
        for name, fn in pairs:
            try:
                candidate = fn(part)
                if candidate and ARABIC_RE.search(candidate):
                    translated = candidate
                    break
            except Exception as e:
                log('ترجمة %s فشلت: %s: %s' % (name, type(e).__name__, e))
            time.sleep(1)
        if translated is None:
            ok = False
        out.append(translated if translated else part)
        time.sleep(1)
    return polish_ar(' '.join(out)), ok


# =====================================================================
# 10) شكل البوست
# =====================================================================
# نوع الخبر من العنوان الإنجليزي، زي سطور «دراما جديدة :» في قناة كيدراما
LABEL_RULES = [
    (r'\b(teaser|trailer|first look|video preview)\b', 'إعلان تشويقي'),
    (r'\b(ratings?|viewership)\b', 'نسب المشاهدة'),
    (r'\b(premieres?|debuts?|first episode)\b', 'العرض الأول'),
    (r'\b(awards?|wins?|nomination|nominations?|honou?red)\b', 'جوائز'),
    (r'\b(next episode|upcoming episode|ahead of (?:its|the) next)\b', 'الحلقة القادمة'),
    (r'\b(in talks|casts?|casting|confirmed|confirms?|joins?)\b', 'تأكيد البطولة'),
    (r'\b(interview|talks about|opens up)\b', 'تصريحات'),
    (r'\b(posters?|stills?|photos?|pictures?)\b', 'صور جديدة'),
]
DEFAULT_LABEL = 'خبر جديد'

EMOJIS = ['🔥', '💙', '💕', '✨', '🦋', '🌺',
          '🥺', '☁️', '❤️‍🔥', '🐰']

LABEL_ICONS = {
    'إعلان تشويقي': '🎬',
    'نسب المشاهدة': '📊',
    'العرض الأول': '📺',
    'جوائز': '🏆',
    'الحلقة القادمة': '⏭',
    'تأكيد البطولة': '✅',
    'تصريحات': '💬',
    'صور جديدة': '📸',
    'خبر جديد': '📰',
}
DEFAULT_ICON = '🎬'


def post_label(item, extra=''):
    """نوع الخبر من العنوان ونص الخبر (مش من العنوان بس)."""
    blob = ' '.join([item['title'], extra,
                     clean_text(item.get('description') or '')[:400]]).lower()
    for pattern, label in LABEL_RULES:
        if re.search(pattern, blob):
            return label
    return DEFAULT_LABEL


def post_icon(label):
    return LABEL_ICONS.get(label, DEFAULT_ICON)


def post_emoji(item):
    return EMOJIS[sum(bytearray(item['id'].encode('utf-8'))) % len(EMOJIS)]


def esc(s):
    return htmlmod.escape(s, quote=False)


def _split_paragraphs(text, limit=SUMMARY_LIMIT):
    """يقصّ الملخص عند حد معقول ويقسمه فقرتين عند آخر جملة كاملة."""
    text = text.strip()
    if len(text) > limit:
        head = text[:limit]
        cut = max(head.rfind('.'), head.rfind('!'), head.rfind('?'))
        if cut > 300:
            text = head[:cut + 1]
        else:
            text = head.rsplit(' ', 1)[0] + '…'
    if len(text) <= 320:
        return [text]
    mid = len(text) // 2
    cut = text.rfind('. ', 0, mid + 120)
    if cut < 150:
        return [text]
    first, second = text[:cut + 1].strip(), text[cut + 1:].strip()
    if not second or len(second) < 80:
        return [text]
    return [first, second]


def build_post(item, ar_title, ar_summary, label=None):
    """بوست واحد: سطر نوع الخبر، وبعده اقتباس فيه العنوان والملخص، وبعده المصدر."""
    link = item['link'].replace('"', '%22')
    title = (ar_title or '').strip() or item['title']
    label = label or post_label(item)
    icon = post_icon(label)

    body = ['<b>%s</b>' % esc(title)]
    for para in _split_paragraphs(ar_summary or ''):
        if para:
            body += ['', esc(para)]
    body += ['', post_emoji(item)]

    return '\n'.join([
        '%s| %s :' % (icon, label),
        '',
        '<blockquote>%s</blockquote>' % '\n'.join(body),
        '',
        '<b>%s</b> | <a href="%s">المصدر</a>' % (esc(MENTION), link),
    ])


def telegram_send(text, _retry=True):
    url = 'https://api.telegram.org/bot%s/sendMessage' % TOKEN
    payload = urllib.parse.urlencode({
        'chat_id': CHANNEL,
        'text': text,
        'parse_mode': 'HTML',
        'disable_web_page_preview': 'false',
    }).encode()
    req = urllib.request.Request(url, data=payload, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')
        # لو تليجرام قال استنى، بنستنى ونحاول مرة واحدة بس
        if e.code == 429 and _retry:
            wait = 30
            try:
                wait = int(json.loads(detail)['parameters']['retry_after'])
            except Exception:
                pass
            log('تليجرام طلب استنى %d ثانية' % wait)
            time.sleep(min(wait, 120) + 2)
            return telegram_send(text, _retry=False)
        raise RuntimeError('تليجرام رفض (%s): %s' % (e.code, detail[:300]))
    if not body.get('ok'):
        raise RuntimeError('تليجرام رفض: %s' % str(body)[:300])
    return body


# =====================================================================
# 10.5) اللي اتنشر خلاص في القناة
# =====================================================================
def _link_key(url):
    """شكل موحّد للينك عشان المقارنة تظبط."""
    u = (url or '').strip().lower()
    u = u.split('#')[0].split('?')[0]
    return u.rstrip('/')


def posted_urls_from_channel():
    """لينكات المقالات اللي ظاهرة في صفحة القناة العامة.

    بترجع set، أو None لو مقدرناش نقرا الصفحة (وساعتها بنعتمد على ملف الذاكرة).
    """
    url = 'https://t.me/s/%s' % CHANNEL_USER
    try:
        page = http_get(url, timeout=25)
    except urllib.error.HTTPError as e:
        log('مش قادر أقرا صفحة القناة (HTTP %s)، هعتمد على الذاكرة بس' % e.code)
        return None
    except Exception as e:
        log('مش قادر أقرا صفحة القناة: %s: %s' % (type(e).__name__, e))
        return None
    urls = set()
    for m in re.finditer(r'href="(https?://[^"]+)"', page):
        key = _link_key(htmlmod.unescape(m.group(1)))
        if key:
            urls.add(key)
    return urls


# =====================================================================
# 11) الذاكرة (عشان ميعيدش نفس الخبر)
# =====================================================================
def load_state():
    try:
        with open(STATE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get('seen'), list):
            return data
    except Exception:
        pass
    return None


def save_state(seen, fails=None):
    seen = list(dict.fromkeys(seen))[-800:]
    fails = {k: v for k, v in (fails or {}).items() if k not in seen}
    tmp = STATE_PATH + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'seen': seen, 'fails': fails,
                       'updated': time.strftime('%Y-%m-%d %H:%M:%S')},
                      f, ensure_ascii=False)
        os.replace(tmp, STATE_PATH)
    except Exception as e:
        log('مش قادر أحفظ الذاكرة: %s: %s' % (type(e).__name__, e))


# =====================================================================
# 12) دورة واحدة
# =====================================================================
def run_once():
    items, source = fetch_items()
    if not items:
        log('مفيش مصدر شغال دلوقتي، هجرب تاني في الدورة الجاية')
        return

    state = load_state()
    first_run = state is None
    seen = set(state['seen']) if state else set()
    fails = dict(state.get('fails') or {}) if state else {}

    drama = [i for i in items if is_korean_drama(i)]
    new = [i for i in drama if i['id'] not in seen]
    # الأحدث الأول: بالتاريخ الحقيقي، واللي ملوش تاريخ يروح الآخر
    new.sort(key=lambda i: (i['published_ts'] or 0), reverse=True)

    if first_run:
        # أول تشغيل بعد أي ريفرش: بننشر آخر كام خبر بدل ما نرميهم كلهم
        fresh = [i for i in new if _is_recent(i, COLD_START_MAX_AGE_HOURS)]
        log('أول تشغيل: %d خبر دراما، منهم %d لسه جديد' % (len(drama), len(fresh)))
        new = fresh[:MAX_POSTS_PER_RUN]
        # كل القديم يتحفظ كأنه متشال، ما عدا اللي هنحاول ننشره دلوقتي،
        # عشان لو الترجمة فشلت يتأجل ويتجرب تاني في الدورة الجاية
        keep = {i['id'] for i in new}
        seen |= {i['id'] for i in drama if i['id'] not in keep}
        save_state(list(seen), fails)
        if not new:
            log('مفيش أخبار جديدة النهارده')
            return

    if not new:
        log('مفيش أخبار جديدة (%s، %d خبر دراما في الفيد)' % (source, len(drama)))
        return

    # اللي اتنشر خلاص في القناة: ده اللي بيمنع التكرار حتى لو ملف الذاكرة راح
    posted_before = posted_urls_from_channel()
    if posted_before is None:
        log('فحص القناة مش متاح دلوقتي، هعتمد على الذاكرة بس')
    else:
        log('لقيت %d لينك في صفحة القناة' % len(posted_before))

    posted = 0
    skipped = 0
    deferred = 0
    for item in new[:MAX_POSTS_PER_RUN]:
        if posted_before and _link_key(item['link']) in posted_before:
            # موجود في القناة خلاص، مهما كان ملف الذاكرة بيقول إيه
            seen.add(item['id'])
            fails.pop(item['id'], None)
            save_state(list(seen), fails)
            log('الخبر ده منشور في القناة خلاص، هتخطاه: %s' % item['title'][:70])
            skipped += 1
            continue
        log('خبر جديد: %s' % item['title'])
        try:
            english = english_summary(item)
            ar_title, ok_title = translate_ar(item['title'], prefer='google')
            ar_summary, ok_summary = translate_ar(english, prefer='google')
        except Exception as e:
            log('فشل تجهيز البوست: %s: %s' % (type(e).__name__, e))
            continue

        if not (ok_title and ok_summary):
            # الترجمة فشلت: مننشرش إنجليزي في قناة عربية، بنأجل الخبر للدورة الجاية
            tries = fails.get(item['id'], 0) + 1
            fails[item['id']] = tries
            if tries == 1:
                log('الترجمة فشلت للخبر ده (محاولة %d من %d)، هأجله للدورة الجاية: %s'
                    % (tries, MAX_TRANSLATE_RETRIES, item['title'][:70]))
            if tries >= MAX_TRANSLATE_RETRIES:
                seen.add(item['id'])
                fails.pop(item['id'], None)
                log('استسلمت من الخبر ده بعد %d محاولات ترجمة ومش هنشره: %s'
                    % (tries, item['title'][:70]))
            save_state(list(seen), fails)
            deferred += 1
            continue

        fails.pop(item['id'], None)
        try:
            post = build_post(item, ar_title, ar_summary, post_label(item, english[:400]))
        except Exception as e:
            log('فشل تجهيز البوست: %s: %s' % (type(e).__name__, e))
            continue

        if DRY_RUN:
            print('---------- DRY RUN ----------')
            print(post)
            print('-----------------------------')
            posted += 1
        else:
            try:
                telegram_send(post)
                posted += 1
                log('اتنشر في القناة')
            except Exception as e:
                log('فشل النشر: %s' % e)
                continue
            time.sleep(4)

        seen.add(item['id'])
        save_state(list(seen), fails)

    # الباقي اللي عدّى الحد بنحفظه كأنه متشال عشان ميتنشرش بعدين بالغلط
    for item in new[MAX_POSTS_PER_RUN:]:
        seen.add(item['id'])
    save_state(list(seen), fails)
    log('خلصت الدورة: %d بوست، %d اتخطى (منشور قبل كده)، %d اتأجل للترجمة'
        % (posted, skipped, deferred))


def _is_recent(item, hours):
    ts = item.get('published_ts') or 0
    if not ts:
        return True
    return (time.time() - ts) <= hours * 3600



# =====================================================================
# 12.5) البوست المثبّت: جدول المسلسلات الكورية
# =====================================================================
SCHEDULE_PIN_FILE = 'schedule_pin.json'


def _pin_path():
    return os.path.join(_state_dir(), SCHEDULE_PIN_FILE)


def _load_pin():
    try:
        with open(_pin_path(), 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def _save_pin(data):
    try:
        tmp = _pin_path() + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, _pin_path())
    except Exception as e:
        log('مش قادر أحفظ رقم الرسالة المثبتة: %s: %s' % (type(e).__name__, e))


def tg_api(method, payload, _retry=True):
    """أي دالة في تليجرام، بنفس أسلوب telegram_send."""
    url = 'https://api.telegram.org/bot%s/%s' % (TOKEN, method)
    data = urllib.parse.urlencode(payload).encode()
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        detail = e.read().decode('utf-8', 'replace')
        if e.code == 429 and _retry:
            wait = 30
            try:
                wait = int(json.loads(detail)['parameters']['retry_after'])
            except Exception:
                pass
            log('تليجرام طلب استنى %d ثانية (%s)' % (wait, method))
            time.sleep(min(wait, 120) + 2)
            return tg_api(method, payload, _retry=False)
        raise RuntimeError('تليجرام %s رفض (%s): %s' % (method, e.code, detail[:300]))
    if not body.get('ok'):
        raise RuntimeError('تليجرام %s رفض: %s' % (method, str(body)[:300]))
    return body



def _schedule_plain_header(text):
    first = (text or '').split('\n')[0]
    return re.sub(r'<[^>]+>', '', first).strip()


def _find_existing_schedule(text):
    """البوست المثبت بتاعنا لو موجود، حتى لو ملف الحالة ضاع بعد ريفرش.

    من غير الحماية دي، كل ريفرش بيبعت نسخة جديدة من الجدول ويثبتها،
    فالقناة بتتراكم فيها نسخ. بنشوف الأول الرسالة المثبتة، وبعدين آخر
    بوستات القناة.
    """
    header = _schedule_plain_header(text)
    if not header:
        return None, False
    # من غير الإيموجي: تليجرام بيرسمه صورة في صفحة القناة، والنص بيتقطع
    key = re.sub(r'[^\w\s\u0600-\u06FF]+', ' ', header)
    key = re.sub(r'\s+', ' ', key).strip()[:22]
    # سطر من وسط البوست: رسالة «تم التثبيت» بتقص النص، فمش هتلاقيه
    body_key = ''
    for raw in (text or '').split('\n'):
        plain_line = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', raw)).strip()
        if len(plain_line) >= 12 and key not in plain_line:
            body_key = plain_line[:20]
            break
    try:
        body = tg_api('getChat', {'chat_id': CHANNEL})
        pm = (body.get('result') or {}).get('pinned_message') or {}
        body_text = pm.get('text') or pm.get('caption') or ''
        if pm.get('message_id') and key and key in body_text:
            log('الجدول: لقيت البوست المثبت القديم (%s)، هعدله بدل ما أبعت جديد'
                % pm['message_id'])
            return pm['message_id'], True
    except Exception as e:
        log('الجدول: مش قادر أقرا الرسالة المثبتة: %s' % e)
    try:
        page = http_get('https://t.me/s/%s' % CHANNEL_USER, timeout=25)
    except Exception as e:
        log('الجدول: مش قادر أقرا صفحة القناة: %s' % e)
        return None, False
    marks = list(re.finditer(r'<div class="tgme_widget_message([^"]*)"[^>]*data-post="[^"/]+/(\d+)"', page))
    found = None
    for idx in range(len(marks) - 1, -1, -1):     # الأحدث الأول
        m = marks[idx]
        if 'service_message' in m.group(1):
            continue                              # «تم تثبيت الرسالة» مش بوست
        end = marks[idx + 1].start() if idx + 1 < len(marks) else len(page)
        chunk = page[m.end():end]
        plain = re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', chunk)))
        if key in plain and (not body_key or body_key in plain):
            found = int(m.group(2))
            break
    if found:
        log('الجدول: لقيت البوست في القناة (%s)، هعدله بدل ما أبعت جديد' % found)
    return found, True


def sync_schedule_post():
    """يبعت بوست الجدول مرة واحدة، يثبته، وبعد كده يعدّله في مكانه كل يوم."""
    if DRY_RUN:
        return
    try:
        import schedule as sched
    except Exception as e:
        log('موديول الجدول مش موجود: %s' % e)
        return
    try:
        text = sched.get_schedule_text(_state_dir(), log=log, style='b')
    except Exception as e:
        log('الجدول: خطأ في التجهيز (%s: %s)، مش هلمس الرسالة المثبتة'
            % (type(e).__name__, e))
        return
    if not text:
        # مفيش بيانات خالص: منلمسش الرسالة، عشان مايفضلش البوست فاضي
        return

    pin = _load_pin()
    mid = pin.get('message_id')
    if mid and pin.get('text') == text:
        return
    if mid:
        try:
            tg_api('editMessageText', {
                'chat_id': CHANNEL, 'message_id': mid, 'text': text,
                'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
            pin['text'] = text
            _save_pin(pin)
            log('الجدول: اتعدل في مكانه (رسالة %s)' % mid)
            return
        except Exception as e:
            msg = str(e).lower()
            if 'not modified' in msg:
                # تليجرام بيرفض التعديل لو النص هو هو، وده معناه إن كل حاجة تمام
                pin['text'] = text
                _save_pin(pin)
                log('الجدول: البوست زي ما هو (رسالة %s)' % mid)
                return
            if 'not found' in msg or 'message_id_invalid' in msg:
                log('الجدول: الرسالة القديمة مش موجودة، هبعت واحدة جديدة')
                pin = {}
            else:
                log('الجدول: مش قادر أعدل الرسالة المثبتة: %s' % e)
                return

    existing, checked = _find_existing_schedule(text)
    if existing:
        try:
            tg_api('editMessageText', {
                'chat_id': CHANNEL, 'message_id': existing, 'text': text,
                'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
            pin = {'message_id': existing, 'text': text, 'pinned': True}
            _save_pin(pin)
            return
        except Exception as e:
            msg = str(e).lower()
            if 'not modified' in msg:
                # البوست موجود بنفس النص بالظبط: ده نجاح مش فشل
                pin = {'message_id': existing, 'text': text, 'pinned': True}
                _save_pin(pin)
                log('الجدول: لقيت البوست الموجود زي ما هو (رسالة %s)' % existing)
                return
            if 'not found' in msg or 'message_id_invalid' in msg:
                log('الجدول: البوست القديم مش موجود، هبعت واحد جديد')
            else:
                log('الجدول: لقيت بوست قديم بس مش قادر أعدله (%s)، هأجله' % e)
                return

    if not checked:
        # صفحة القناة مش متاحة: مش هنبعت نسخة جديدة بالشك، نجرب في الدورة الجاية
        log('الجدول: مش قادر أتأكد من البوست الموجود، هأجله للدورة الجاية')
        return

    body = tg_api('sendMessage', {
        'chat_id': CHANNEL, 'text': text, 'parse_mode': 'HTML',
        'disable_notification': 'true', 'disable_web_page_preview': 'true'})
    mid = body['result']['message_id']
    pin = {'message_id': mid, 'text': text}
    log('الجدول: اتبعت (رسالة %s)' % mid)
    try:
        tg_api('pinChatMessage', {'chat_id': CHANNEL, 'message_id': mid,
                                  'disable_notification': 'true'})
        pin['pinned'] = True
        log('الجدول: اتثبت في القناة')
    except Exception as e:
        pin['pinned'] = False
        log('الجدول: اتبعت بس التثبيت فشل (البوت لازم يكون أدمن بصلاحية تعديل الرسائل): %s' % e)
    _save_pin(pin)


# =====================================================================
# 13) التشغيل
# =====================================================================
def main():
    if not DRY_RUN and not TOKEN.strip():
        print('مفيش توكن: حط BOT_TOKEN في إعدادات التطبيق على بلتيز قبل التشغيل.')
        sys.exit(1)
    if ENV_TOKEN:
        log('التوكن جاي من إعدادات التطبيق (BOT_TOKEN).')
    else:
        log('تنبيه: BOT_TOKEN مش متظبط، فالبوت شغال بالتوكن القديم المكتوب في الكود. '
            'لو ده اتغير أو اتعمله Revoke، حط الجديد في BOT_TOKEN.')
    log('البوت بدأ. القناة %s، فحص كل %d دقيقة. الذاكرة في %s'
        % (CHANNEL, CHECK_MINUTES, STATE_PATH))
    if DRY_RUN:
        log('وضع التجربة (DRY_RUN): مش هينشر في القناة، هيطبع البوست بس')
    try:
        sync_schedule_post()
    except Exception as e:
        log('الجدول: خطأ في أول تشغيل: %s: %s' % (type(e).__name__, e))
    while True:
        try:
            run_once()
        except Exception as e:
            log('خطأ غير متوقع: %s: %s' % (type(e).__name__, e))
        try:
            sync_schedule_post()
        except Exception as e:
            log('الجدول: خطأ غير متوقع: %s: %s' % (type(e).__name__, e))
        time.sleep(CHECK_MINUTES * 60)


if __name__ == '__main__':
    main()
