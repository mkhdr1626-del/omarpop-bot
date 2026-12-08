# ===== جزء 1 من 5 =====
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوت تليجرام: ينشر أخبار الدراما الكورية مترجمة للعربي في قناة عمر.

بيشتغل على بلتيز أو أي سيرفر فيه بايثون 3، من غير أي مكتبات خارجية.

طريقة التشغيل:
    python3 kdrama_bot.py

ولو عايز تشوف شكل البوست قبل ما ينشر فعلاً:
    DRY_RUN=1 python3 kdrama_bot.py
"""

# =====================================================================
# 1) التوكن
# =====================================================================
# حط توكن البوت بتاعك هنا بين العلامتين، وجيبه من @BotFather.
# سيب مكانه فاضي متحطوش في الكود نفسه، ولا في جيت هاب، ولا تبعته لحد.
# ولو حسيت إنه اتكشف: من BotFather اعمل Revoke وهيديك واحد جديد.
TOKEN = '8639905690:AAFYufUwPpLXs2EwK9lsdkuwCXEs-l2DREA'

# =====================================================================
# 2) الإعدادات
# =====================================================================
CHANNEL = '-1005781198306'      # آي دي القناة اللي البوت ينشر فيها
MENTION = '@OmarPOPe'           # المنشن اللي بيتحط في آخر كل بوست
CHECK_MINUTES = 10              # كل قد إيه يفحص المصدر (بالدقايق)
MAX_POSTS_PER_RUN = 3           # أقصى عدد بوستات في الدورة الواحدة (عشان ميعملش سبام لو النت قطع)
FIRST_RUN_POST_NEWEST = True    # أول تشغيل: يحفظ القديم كله كأنه متشال، وينشر أحدث خبر بس للتجربة
STATE_FILE = 'posted_state.json'  # ملف بيحفظ الأخبار اللي اتنشرت عشان ميعيدهاش

# =====================================================================
# 3) المصادر
# =====================================================================
# المصدر الأساسي: RSS موقع Soompi (أكبر موقع إنجليزي لأخبار الدراما والترفيه الكوري).
# ده رابط RSS عادي، بيتفتح بـ urllib من غير براوزر ولا JavaScript.
SOOMPI_FEED = 'https://www.soompi.com/feed'

# لو Soompi وقع، بيجرب Google News RSS (كوري دراما بس). مش مصدر أساسي لأنه بيدي لينكات
# بتعدي على جوجل الأول، بس بيشتغل وقت الطوارئ.
GOOGLE_NEWS_FEED = 'https://news.google.com/rss/search?q=korean+drama+OR+kdrama&hl=en-US&gl=US&ceid=US:en'

UA = 'Mozilla/5.0 (X11; Linux x86_64) kdrama-bot/1.0'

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

DRY_RUN = os.environ.get('DRY_RUN', '') not in ('', '0', 'false', 'False')
STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), STATE_FILE)
if not os.access(os.path.dirname(STATE_PATH) or '.', os.W_OK):
    STATE_PATH = os.path.join('/tmp', STATE_FILE)


def log(msg):
    print('%s | %s' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg), flush=True)


# =====================================================================
# 5) أدوات الشبكة
# =====================================================================
def http_get(url, timeout=25):
    """طلب GET بسيط بـ urllib. بيرجع نص، أو بيرمي Exception."""
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return raw.decode('utf-8', 'replace')


def clean_text(s):
 # ===== جزء 2 من 5 =====
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<style.*?</style>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = htmlmod.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()


# =====================================================================
# 6) قراءة المصدر
# =====================================================================
def parse_feed(xml_text):
    """بيرجع list من dict فيه: id, title, link, categories, published."""
    items = []
    root = ET.fromstring(xml_text)
    for it in root.iter('item'):
        def txt(tag):
            el = it.find(tag)
            return clean_text(el.text or '') if el is not None else ''
        cats = [clean_text(c.text or '') for c in it.findall('category')]
        guid = txt('guid')
        link = txt('link')
        items.append({
            'id': guid or link,
            'title': txt('title'),
            'link': link,
            'categories': [c for c in cats if c],
            'published': txt('pubDate'),
            'description': txt('description'),
        })
    return items


def fetch_items():
    """بيجرب Soompi الأول، ولو فشل بيجرب Google News. بيرجع (items, source_name)."""
    try:
        items = parse_feed(http_get(SOOMPI_FEED))
        if items:
            for i in items:
                i['source_name'] = 'Soompi'
            return items, 'Soompi RSS'
        log('Soompi رجع فاضي')
    except Exception as e:
        log('فشل قراءة Soompi: %s: %s' % (type(e).__name__, e))
    try:
        items = parse_feed(http_get(GOOGLE_NEWS_FEED))
        if items:
            for i in items:
                i['source_name'] = 'Google News'
            return items, 'Google News RSS (احتياطي)'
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
DRAMA_HINT = re.compile(r'\b(drama|dramas|series|episode|episodes|premiere|cast|casting|teaser|'
                        r'recap|ratings|k-drama|kdrama)\b', re.I)


def is_korean_drama(item):
    cats = [c.lower() for c in item['categories']]
    title = item['title']
    blob = title + ' ' + ' '.join(item['categories'])

    # لازم يكون فيه تصنيف دراما
    has_drama_cat = any(c.startswith('drama') for c in cats)
    if not has_drama_cat:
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
 # ===== جزء 3 من 5 =====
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
        if total >= 900:
            break
    text = ' '.join(out)
    # نقف عند آخر نقطة كاملة
    if len(text) > 900:
        cut = text.rfind('. ', 0, 900)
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
        cut = max(text.rfind('. ', 0, size), text.rfind('! ', 0, size), text.rfind('? ', 0, size))
        if cut < size // 3:
            cut = text.rfind(' ', 0, size)
        if cut <= 0:
            cut = size
        parts.append(text[:cut + 1].strip())
        text = text[cut + 1:].strip()
    if text:
        parts.append(text)
    return parts


def translate_ar(text, prefer='google'):
    """ترجمة إنجليزي -> عربي.

    prefer='mymemory': للعناوين القصيرة، لأنها بتترجم أسماء الممثلين أحسن من جوجل.
    prefer='google': للملخصات الطويلة (جوجل مش بيحدد طول الطلب).
    وفي الحالتين لو الخدمة الأولى فشلت بنجرب التانية.
    """
    if not text.strip():
        return ''
     # ===== جزء 4 من 5 =====
    out = []
    for part in chunk(text):
        pairs = [('google', _tr_google), ('mymemory', _tr_mymemory)]
        if prefer == 'mymemory' and len(part.encode('utf-8')) < 450:
            pairs.reverse()
        translated = None
        for name, fn in pairs:
            try:
                translated = fn(part)
                if translated and re.search(r'[\u0600-\u06FF]', translated):
                    break
                translated = None
            except Exception as e:
                log('ترجمة %s فشلت: %s: %s' % (name, type(e).__name__, e))
            time.sleep(1)
        out.append(translated if translated else part)
        time.sleep(1)
    return re.sub(r'\s+', ' ', ' '.join(out)).strip()


# =====================================================================
# 10) بناء البوست
# =====================================================================
def esc(s):
    return htmlmod.escape(s, quote=False)


def build_post(item, ar_title, ar_summary):
    link = item['link'].replace('"', '%22')
    summary = ar_summary.strip()
    if len(summary) > 780:
        head = summary[:780]
        cut = max(head.rfind('.'), head.rfind('!'), head.rfind('?'), head.rfind('،'))
        if cut > 300:
            summary = head[:cut + 1]
        else:
            summary = head.rsplit(' ', 1)[0] + '...'
    if not ar_title.strip():
        ar_title = item['title']
    return (
        '<b>{title}</b>\n\n'
        '<blockquote><i>{summary}</i></blockquote>\n\n'
        '{mention}\n'
        '<a href="{link}">المصدر: {source}</a>'
    ).format(title=esc(ar_title), summary=esc(summary), mention=esc(MENTION),
             link=link, source=esc(item.get('source_name', 'Soompi')))


def telegram_send(text):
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
        raise RuntimeError('تليجرام رفض (%s): %s' % (e.code, detail[:300]))
    if not body.get('ok'):
        raise RuntimeError('تليجرام رفض: %s' % str(body)[:300])
    return body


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


def save_state(seen):
    seen = list(dict.fromkeys(seen))[-800:]
    tmp = STATE_PATH + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'seen': seen, 'updated': time.strftime('%Y-%m-%d %H:%M:%S')}, f, ensure_ascii=False)
    os.replace(tmp, STATE_PATH)


# =====================================================================
# 12) دورة واحدة
# =====================================================================
def run_once():
 # ===== جزء 5 من 5 =====
    items, source = fetch_items()
    if not items:
        log('مفيش مصدر شغال دلوقتي، هجرب تاني في الدورة الجاية')
        return

    state = load_state()
    first_run = state is None
    seen = set(state['seen']) if state else set()

    drama = [i for i in items if is_korean_drama(i)]
    new = [i for i in drama if i['id'] not in seen]
    # الأحدث الأول
    new.sort(key=lambda i: i['published'], reverse=True)

    if first_run:
        # بنحفظ كل القديم كأنه متشال، وبعدين ننشر أحدث خبر بس للتجربة
        log('أول تشغيل: بحفظ %d خبر قديم عشان منشرهومش مرة واحدة' % len(drama))
        seen |= {i['id'] for i in drama}
        save_state(list(seen))
        if FIRST_RUN_POST_NEWEST and new:
            new = new[:1]
        else:
            new = []

    if not new:
        log('مفيش أخبار جديدة (%s، %d خبر دراما في الفيد)' % (source, len(drama)))
        return

    posted = 0
    for item in new[:MAX_POSTS_PER_RUN]:
        log('خبر جديد: %s' % item['title'])
        try:
            ar_title = translate_ar(item['title'], prefer='mymemory')
            ar_summary = translate_ar(english_summary(item), prefer='google')
            post = build_post(item, ar_title, ar_summary)
        except Exception as e:
            log('فشل تجهيز البوست: %s: %s' % (type(e).__name__, e))
            continue

        if DRY_RUN:
            print('---------- DRY RUN ----------')
            print(post)
            print('-----------------------------')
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
        save_state(list(seen))

    # الباقي اللي عدّى الحد بنحفظه كأنه متشال عشان ميتنشرش بعدين بالغلط
    for item in new[MAX_POSTS_PER_RUN:]:
        seen.add(item['id'])
    save_state(list(seen))
    log('خلصت الدورة: %d بوست' % posted)


# =====================================================================
# 13) التشغيل
# =====================================================================
def main():
    if not DRY_RUN and not TOKEN.strip():
        print('لازم تحط التوكن بتاع البوت في أول الملف (TOKEN) قبل التشغيل.')
        sys.exit(1)
    log('البوت بدأ. القناة %s، فحص كل %d دقيقة.' % (CHANNEL, CHECK_MINUTES))
    if DRY_RUN:
        log('وضع التجربة (DRY_RUN): مش هينشر في القناة، هيطبع البوست بس')
    while True:
        try:
            run_once()
        except Exception as e:
            log('خطأ غير متوقع: %s: %s' % (type(e).__name__, e))
        time.sleep(CHECK_MINUTES * 60)


if __name__ == '__main__':
    main()
