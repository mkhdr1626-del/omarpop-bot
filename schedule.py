#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدول المسلسلات الكورية — البوست المثبّت في القناة.

مصادر البيانات:
  5tv.rest            أسماء المسلسلات بالعربي والإنجليزي + أيام العرض
  koreandramacalendar جدول البث الحقيقي: وقت كل مسلسل بتوقيت كوريا + رقم الحلقة
  koreankorea         آخر حلقة لكل مسلسل (عشان نستبعد اللي خلص)
  ويكيبيديا           وقت احتياطي لو الجدول مش لاقي المسلسل

القاعدة: كل حاجة تفشل بهدوء. لو مصدر وقع، بنكمل بالكاش القديم،
والبوست المثبّت عمره ما يفضل فاضي.
"""
import datetime
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = {'User-Agent': 'Mozilla/5.0 (Linux; Android 10; SM-A505F) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36'}
WIKI_UA = {'User-Agent': 'kdrama-schedule/1.0 (telegram channel bot)'}

DAY_ORDER = ['saturday', 'sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday']
DAY_AR = {'saturday': 'السبت', 'sunday': 'الأحد', 'monday': 'الاثنين', 'tuesday': 'الثلاثاء',
          'wednesday': 'الأربعاء', 'thursday': 'الخميس', 'friday': 'الجمعة'}
DAY_EN = {'saturday': 'Sat', 'sunday': 'Sun', 'monday': 'Mon', 'tuesday': 'Tue',
          'wednesday': 'Wed', 'thursday': 'Thu', 'friday': 'Fri'}
MONTH_AR = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
            7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
NETWORKS = ('KBS1', 'KBS2', 'SBS', 'MBC', 'tvN', 'JTBC', 'ENA', 'Channel A', 'TVING',
            'Coupang Play', 'Netflix', 'Wavve')

# أسماء مختلفة لنفس المسلسل بين المصادر
ALIASES = {
    'the second signal': 'Signal',
    'signal 2': 'Signal',
    'your ground': 'On Your Ground',
    'good partner season 2': 'Good Partner',
    'the substitute': 'The Substitute',
    'crash': 'Crash',
}

ENTRY_RE = re.compile(r'\[\d+,"([^"]+)","(?:https?:\\?/\\?/5tv\.(?:rest|lol)\\?/series\\?/[^"]*)","korean",\d+\]')
DAY_RE = re.compile(r'"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)"\]')
KST_TIMES_RE = re.compile(
    r'every\s+([A-Za-z][A-Za-z,\s]*?)\s+at\s+(\d{1,2}):(\d{2})\s*(?:\(|\[)?\s*(?:\[\[[^\]|]*\|)?KST')


# ------------------------------------------------------------------ أدوات
def _get(url, headers, timeout=25):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def _retry(fn, tries=3, pause=2.0):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if i < tries - 1:
                time.sleep(pause * (i + 1))
    raise last


def norm(title):
    """اسم موحّد للمقارنة بين المصادر."""
    t = html.unescape(title or '').strip().lower()
    t = re.sub(r'\(season \d+\)', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' .·')
    if t in ALIASES:
        return ALIASES[t].lower()
    t2 = re.sub(r'^the ', '', t)
    if t2 in ALIASES:
        return ALIASES[t2].lower()
    return t2


def kst_to_cairo(hm):
    h, m = hm
    h = (h - 7) % 24
    return '%d:%02d %s' % (h % 12 or 12, m, 'ص' if h < 12 else 'م')


def esc(text):
    return html.escape(text or '', quote=False)


# ------------------------------------------------------------------ جداول HTML
class _TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables, self._t, self._r, self._c = [], None, None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'table':
            self._t = []
            self.tables.append(self._t)
        elif tag == 'tr' and self._t is not None:
            self._r = []
            self._t.append(self._r)
        elif tag in ('td', 'th') and self._r is not None:
            self._c = {'text': '', 'cs': int(a.get('colspan', 1) or 1)}
            self._r.append(self._c)

    def handle_endtag(self, tag):
        if tag in ('td', 'th'):
            self._c = None
        elif tag == 'table':
            self._t = self._r = self._c = None

    def handle_data(self, data):
        if self._c is not None:
            self._c['text'] += data


def parse_tables(page):
    p = _TableParser()
    p.feed(page)
    out = []
    for t in p.tables:
        rows = [[re.sub(r'\s+', ' ', c['text']).strip() for c in r] for r in t if r]
        if rows:
            out.append(rows)
    return out


# ------------------------------------------------------------------ 5tv: الأسماء والأيام
def split_name(raw):
    toks = raw.split()
    latin = [i for i, t in enumerate(toks) if re.search(r'[A-Za-z]', t)]
    if not latin:
        return raw.strip(), ''
    i0, i1 = latin[0], latin[-1]
    return (' '.join(toks[:i0]).strip(' -–·'), ' '.join(toks[i0:i1 + 1]).strip(' -–·'))


def fetch_5tv():
    errs = []
    for base in ('https://5tv.rest', 'https://5tv.lol'):
        try:
            page = _retry(lambda b=base: _get(b + '/schedule/', UA))
        except Exception as exc:  # noqa: BLE001
            errs.append('%s: %s' % (base, exc))
            continue
        entries = [(m.start(), m.group(1)) for m in ENTRY_RE.finditer(page)]
        days = [(m.start(), m.group(1)) for m in DAY_RE.finditer(page)]
        if not entries or not days:
            errs.append('%s: payload not found' % base)
            continue
        out = []
        for pos, raw in entries:
            day = next((d for p, d in days if pos < p), None)
            if not day:
                continue
            try:
                decoded = json.loads('"' + raw.replace('"', '\\"') + '"')
            except Exception:  # noqa: BLE001
                decoded = raw.replace('\\/', '/')
            ar, en = split_name(html.unescape(decoded))
            out.append({'day': day, 'ar': ar, 'en': en})
        if out:
            return out
        errs.append('%s: no korean entries' % base)
    raise RuntimeError('; '.join(errs) or '5tv unavailable')


# ------------------------------------------------------------------ koreandramacalendar: أوقات البث
def fetch_airing_grid():
    """{norm_title: {'kst': (h,m), 'network': str, 'ep': 'EP 7/8'}} من جدول آخر 7 أيام."""
    page = _retry(lambda: _get('https://www.koreandramacalendar.com/airing/', UA))
    for rows in parse_tables(page):
        head = rows[0]
        if not head or 'KST' not in head[0]:
            continue
        if not any(re.match(r'^(Sat|Sun|Mon|Tue|Wed|Thu|Fri)\b', c) for c in head[1:]):
            continue
        slots = {}
        for row in rows[1:]:
            m = re.match(r'^(\d{1,2}):(\d{2})$', row[0])
            if not m:
                continue
            hm = (int(m.group(1)), int(m.group(2)))
            for cell in row[1:]:
                for title, net, ep in _split_cell(cell):
                    key = norm(title)
                    if key and key not in slots:
                        slots[key] = {'kst': hm, 'network': net, 'ep': ep, 'title': title}
        if slots:
            return slots
    raise RuntimeError('airing grid not found')


def _split_cell(cell):
    """'Good Partner Season 2 SBS · EP 12/16 Your Ground MBC · EP 2/10' -> مسلسلين."""
    if not cell:
        return []
    out = []
    pat = re.compile(r'\b(' + '|'.join(re.escape(n) for n in NETWORKS) + r')\b\s*·?\s*(EP\s*\d+\s*/\s*\d+)?')
    last = 0
    for m in pat.finditer(cell):
        title = cell[last:m.start()].strip(' ·')
        if title:
            out.append((title, m.group(1), m.group(2) or ''))
        last = m.end()
    if not out and cell.strip():
        out.append((cell.strip(), '', ''))
    return out


# ------------------------------------------------------------------ koreankorea: آخر حلقة
def fetch_last_episodes():
    """{norm_title: {'final': date|None, 'network': str}} — عشان نستبعد المسلسلات اللي خلصت."""
    page = _retry(lambda: _get('https://koreankorea.com/kdramas-airing-now-schedule/', UA))
    out = {}
    for rows in parse_tables(page):
        flat = [c for r in rows for c in r]
        if not any('Final episode' in c for c in flat):
            continue
        for row in rows:
            if len(row) < 5:
                continue
            title = row[0]
            if not title or 'Drama' == title.strip():
                continue
            final = _parse_final(row[4] if len(row) > 4 else '')
            out[norm(title)] = {'final': final.isoformat() if final else '',
                                'network': row[1] if len(row) > 1 else ''}
    return out


def _parse_final(text):
    m = re.search(r'([A-Z][a-z]{2}) (\d{1,2}),? (\d{4})', text or '')
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)),
                             datetime.datetime.strptime(m.group(1), '%b').month,
                             int(m.group(2)))
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ ويكيبيديا: احتياطي
def wiki_slot(en):
    if not en:
        return None
    try:
        q = urllib.parse.urlencode({'action': 'query', 'list': 'search',
                                    'srsearch': en + ' South Korean television series',
                                    'format': 'json', 'srlimit': '3'})
        d = json.loads(_retry(lambda: _get('https://en.wikipedia.org/w/api.php?' + q, WIKI_UA),
                              tries=3, pause=2.5))
        hits = [x['title'] for x in d.get('query', {}).get('search', [])]
        if not hits:
            return None
        time.sleep(1.0)
        q = urllib.parse.urlencode({'action': 'parse', 'page': hits[0], 'prop': 'wikitext',
                                    'format': 'json', 'formatversion': '2', 'redirects': '1'})
        w = json.loads(_retry(lambda: _get('https://en.wikipedia.org/w/api.php?' + q, WIKI_UA),
                              tries=3, pause=2.5))
        wt = w.get('parse', {}).get('wikitext', '')
    except Exception:  # noqa: BLE001
        return None
    info = {'kst': None, 'network': None, 'times': {}}
    net = re.search(r'\|\s*network\s*=\s*([^\n]*)', wt)
    if net:
        raw = re.sub(r'\[\[([^\]|]*\|)?', '', net.group(1)).replace(']]', '').replace('|', ' ')
        info['network'] = re.sub(r'\s*\(South Korean TV channel\)', '', raw).replace('TV', '').strip()
    for m in KST_TIMES_RE.finditer(wt):
        for day in _expand_days(m.group(1)):
            info['times'].setdefault(day, (int(m.group(2)), int(m.group(3))))
    if info['times']:
        info['kst'] = list(info['times'].values())[0]
    return info


def _expand_days(text):
    text = text.strip().lower().replace(' and ', ',')
    out = []
    for part in [p.strip() for p in text.split(',') if p.strip()]:
        if ' to ' in part:
            a, b = [x.strip() for x in part.split(' to ', 1)]
            if a in DAY_ORDER and b in DAY_ORDER:
                i, j = DAY_ORDER.index(a), DAY_ORDER.index(b)
                out.extend(DAY_ORDER[i:j + 1] if i <= j else DAY_ORDER[i:] + DAY_ORDER[:j + 1])
        elif part in DAY_ORDER:
            out.append(part)
    return out


# ------------------------------------------------------------------ كاش
def cache_path(state_dir):
    return os.path.join(state_dir or '.', 'schedule_cache.json')


def load_cache(state_dir):
    try:
        with open(cache_path(state_dir), encoding='utf-8') as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def save_cache(state_dir, data):
    path = cache_path(state_dir)
    try:
        with open(path + '.tmp', 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1, default=str)
        os.replace(path + '.tmp', path)
        return True
    except Exception as exc:  # noqa: BLE001
        print('[cache] save failed: %s' % exc)
        return False


# ------------------------------------------------------------------ بناء البيانات
def build(state_dir, log=None, today=None):
    """يرجّع (list of shows, cache). كل مسلسل: ar,en,network,kst,days,final."""
    log = log or (lambda *a: None)
    today = today or datetime.date.today()
    cache = load_cache(state_dir)

    # 1) الأسماء والأيام من 5tv (كاش يوم واحد)
    names = cache.get('names') or []
    fresh = False
    try:
        fresh = (today - datetime.date.fromisoformat(cache.get('names_day', '1970-01-01'))).days < 1
    except Exception:  # noqa: BLE001
        fresh = False
    if not fresh:
        try:
            names = fetch_5tv()
            cache['names'] = names
            cache['names_day'] = today.isoformat()
            log('5tv: %d entries' % len(names))
        except Exception as exc:  # noqa: BLE001
            log('5tv failed, using cache: %s' % exc)
            names = names or cache.get('names') or []
    if not names:
        return [], cache

    # 2) أوقات البث (كاش 12 ساعة)
    grid = cache.get('grid') or {}
    grid_at = cache.get('grid_at') or ''
    try:
        grid_fresh = grid_at and (datetime.datetime.now() -
                                  datetime.datetime.fromisoformat(grid_at)).total_seconds() < 12 * 3600
    except Exception:  # noqa: BLE001
        grid_fresh = False
    if not grid_fresh:
        try:
            grid = fetch_airing_grid()
            cache['grid'] = grid
            cache['grid_at'] = datetime.datetime.now().isoformat(timespec='seconds')
            log('kdc grid: %d shows' % len(grid))
        except Exception as exc:  # noqa: BLE001
            log('kdc grid failed, using cache: %s' % exc)

    # 3) آخر حلقة (كاش يوم)
    finals = cache.get('finals') or {}
    try:
        finals_fresh = (today - datetime.date.fromisoformat(cache.get('finals_day', '1970-01-01'))).days < 1
    except Exception:  # noqa: BLE001
        finals_fresh = False
    if not finals_fresh:
        try:
            finals = fetch_last_episodes()
            cache['finals'] = finals
            cache['finals_day'] = today.isoformat()
            log('koreankorea: %d shows' % len(finals))
        except Exception as exc:  # noqa: BLE001
            log('koreankorea failed, using cache: %s' % exc)

    # 4) ويكيبيديا للاحتياطي فقط
    wiki = cache.get('wiki') or {}
    attempts = cache.get('wiki_attempts') or {}

    shows = []
    seen = set()
    for n in names:
        key = norm(n['en'])
        if not key or key in seen:
            continue
        seen.add(key)
        days = sorted({x['day'] for x in names if norm(x['en']) == key}, key=DAY_ORDER.index)
        slot = grid.get(key) or {}
        fin = finals.get(key) or {}
        final = None
        if fin.get('final'):
            try:
                final = datetime.date.fromisoformat(fin['final'])
            except Exception:  # noqa: BLE001
                final = None
        if final and final < today:
            continue                      # المسلسل خلص
        if not fin and not slot:
            log('drop (not airing anywhere now): %s' % n['en'])
            continue                      # مش في قايمة اللي شغال دلوقتي ولا في جدول البث
        kst = slot.get('kst')
        network = slot.get('network') or (fin.get('network') or '').replace(' TV', '').strip()
        if not kst:
            w = wiki.get(key)
            if w is None:
                time.sleep(1.2)          # مانضربش ويكيبيديا بطلبات ورا بعض
                try:
                    w = wiki_slot(n['en'])
                except Exception:  # noqa: BLE001
                    w = None
                if w is None:
                    log('wiki unavailable for %s, will retry next build' % n['en'])
                    attempts[key] = attempts.get(key, 0) + 1
                else:
                    wiki[key] = w
                    attempts.pop(key, None)
            if w:
                kst = w.get('kst')
                network = network or w.get('network')
        shows.append({'ar': n['ar'], 'en': n['en'], 'network': network or '',
                      'kst': tuple(kst) if kst else None, 'days': days,
                      'final': final.isoformat() if final else ''})

    cache['wiki'] = wiki
    cache['wiki_attempts'] = attempts
    shows.sort(key=lambda s: (DAY_ORDER.index(s['days'][0]) if s['days'] else 9,
                              s['kst'] or (99, 99)))
    return shows, cache


# ------------------------------------------------------------------ الرسم
def header(today):
    wd = DAY_ORDER[(today.weekday() + 2) % 7]
    return ['📌 <b>جدول المسلسلات الكورية</b>',
            'قناة أخبار الدراما الكوريه · 🗓️ %s %d %s %d' % (DAY_AR[wd], today.day,
                                                             MONTH_AR[today.month], today.year),
            '⏰ كل الأوقات بتوقيت القاهرة']


def _block(show):
    parts = ['%s · %s' % (show['ar'], show['en']) if show['ar'] and show['en']
             else (show['ar'] or show['en'])]
    if show['network']:
        parts.append(show['network'])
    if show['kst']:
        parts.append(kst_to_cairo(show['kst']))
    return '<blockquote>%s</blockquote>' % esc(' — '.join(parts))


def _days_label(days):
    if len(days) == 5 and set(days) == {'monday', 'tuesday', 'wednesday', 'thursday', 'friday'}:
        return 'يوميًا من الاثنين إلى الجمعة'
    names = [DAY_AR[d] for d in days]
    if len(names) == 2:
        return '%s و%s' % (names[0], names[1])
    return ' و'.join(names)


def render(shows, today, style='b'):
    out = header(today)
    if style == 'a':
        for day in DAY_ORDER:
            rows = [s for s in shows if day in s['days']]
            if not rows:
                continue
            rows.sort(key=lambda s: s['kst'] or (99, 99))
            out.append('')
            out.append('<b>%s</b>' % DAY_AR[day])
            out.extend(_block(s) for s in rows)
        return '\n'.join(out)
    groups = {}
    for s in shows:
        groups.setdefault(tuple(s['days']), []).append(s)
    ordered = sorted(groups.items(), key=lambda kv: (-len(kv[0]),
                                                     DAY_ORDER.index(kv[0][0]) if kv[0] else 9))
    for days, rows in ordered:
        if not days:
            continue
        out.append('')
        out.append('<b>%s</b>' % _days_label(list(days)))
        for s in sorted(rows, key=lambda s: s['kst'] or (99, 99)):
            out.append(_block(s))
    return '\n'.join(out)


def get_schedule_text(state_dir, log=None, today=None, style='b'):
    """نص البوست، أو None لو مفيش أي بيانات خالص (ساعتها منلمسش الرسالة المثبتة)."""
    log = log or (lambda *a: None)
    today = today or datetime.date.today()
    shows, cache = build(state_dir, log, today)
    if not shows:
        log('schedule: no data at all, keeping the pinned message as it is')
        return None
    text = render(shows, today, style)
    cache['rendered_' + style] = text
    cache['rendered_at'] = datetime.datetime.now().isoformat(timespec='seconds')
    save_cache(state_dir, cache)
    return text


if __name__ == '__main__':
    import sys
    d = sys.argv[1] if len(sys.argv) > 1 else '/tmp/schedtest'
    style = sys.argv[2] if len(sys.argv) > 2 else 'b'
    os.makedirs(d, exist_ok=True)
    t = get_schedule_text(d, log=lambda m: print('[log]', m, file=sys.stderr), style=style)
    if not t:
        print('NO TEXT')
        raise SystemExit(1)
    print(t)
    print('\n---- chars: %d ----' % len(t), file=sys.stderr)
