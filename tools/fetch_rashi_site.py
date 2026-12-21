# -*- coding: utf-8 -*-
"""fetch_rashi_site.py - רש"י לאתר, שזור בגמרא (21.12.2026, בקשת המנהל).

המקור: ספריא, Rashi on <Tractate>, מהדורת דפוס וילנא (Vilna Edition), ברישיון "Public Domain"
(נבדק ב-API של ספריא, 21.12.2026). לכן הקובץ נשמר במאגר הציבורי, ב-data/rashi/<מסכת>.json,
ואינו נלקח מן המאגר הפרטי של סכם (CLAUDE.md, סעיף ו).

המבנה: {"pages": {"ב.": [[רש"י על קטע 1], [רש"י על קטע 2], ...]}} - האינדקס הוא מספר הקטע
של הגמרא המנוקדת (Sukkah.2a.<n>), כמו ב-data/sources. כך האתר שוזר כל דיבור במקומו.
בירושלמי (שקלים) אין רש"י, והמסכת מדולגת.
רשב"ם (21.12.2026, בקשת המנהל): בבבא בתרא מדף כט: ובסוף פסחים אין רש"י, ובדפוס וילנא מפרש שם רשב"ם
(Rashbam on <Tractate>, Vilna Edition, Public Domain). עמוד כזה נמשך מרשב"ם ונרשם ב-"by" ("רשב״ם"),
והאתר כותב "רשב״ם" במקום "רש״י" בראש הפירוש.

    python tools/fetch_rashi_site.py --all            מסכת שכבר נמשכה מדולגת
    python tools/fetch_rashi_site.py sukkah --force
"""
import os, sys, json, io, re, time, html, argparse, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data', 'rashi')
UA = {'user-agent': 'leokmei-site/1.0'}
# fill: רשב"ם רק בעמוד שאין בו רש"י (בבא בתרא). prefer: רשב"ם קודם - בספריא פרק ערבי פסחים (מצט:) רשום גם
# כ"רש"י", אבל בדפוס וילנא הוא רשב"ם
RASHBAM = {'bava-batra': 'fill', 'pesachim': 'prefer'}


def clean(t):
    t = re.sub(r'<[^>]+>', '', t or '')
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


def fetch(tractate, daf, book='Rashi'):
    url = 'https://www.sefaria.org/api/v3/texts/' + urllib.parse.quote('%s_on_%s.%s' % (book, tractate.replace(' ', '_'), daf))
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                d = json.loads(r.read().decode('utf-8'))
            for v in d.get('versions') or []:
                if v.get('language') != 'he':
                    continue
                lic = v.get('license') or ''
                if 'public domain' not in lic.lower() and lic.upper() not in ('CC0', 'CC-BY', 'CC-BY-SA'):
                    raise SystemExit('רישיון לא צפוי ל-%s %s: %s' % (tractate, daf, lic))
                t = v.get('text') or []
                if isinstance(t, str):
                    t = [[t]]
                return [[clean(c) for c in (seg if isinstance(seg, list) else [seg]) if clean(c)] for seg in t]
            return []
        except SystemExit:
            raise
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):      # אין רש"י לעמוד הזה (למשל בבא בתרא אחרי כט. - שם רשב"ם; תמיד)
                return []
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def one(slug, force=False):
    p = os.path.join(OUT, slug + '.json')
    if os.path.exists(p) and not force and not (slug in RASHBAM and json.load(io.open(p, encoding='utf-8')).get('by_v') != 2):
        print('%-14s קיים, מדולג' % slug)
        return 0
    src = json.load(io.open(os.path.join(HERE, 'data', 'sources', slug + '.json'), encoding='utf-8'))
    tr = src.get('tractate') or ''
    pages = src.get('pages') or {}
    first = next(iter(pages.values()), {})
    if not re.match(r'^\d+[ab]$', first.get('daf') or '') or (first.get('refs') or [''])[0].startswith('Jerusalem'):
        print('%-14s אינו בבלי, מדולג' % slug)
        return 0
    labs = [k for k, v in pages.items() if re.match(r'^\d+[ab]$', v.get('daf') or '')]
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda k: fetch(tr, pages[k]['daf']), labs))
    out = {'v': 1, 'slug': slug, 'tractate': tr,
           'source': 'Sefaria, Rashi on %s (Vilna Edition)' % tr, 'license': 'Public Domain',
           'attribution': 'רש"י: דפוס וילנא, דרך ספריא (נחלת הכלל)', 'pages': {}, 'missing': []}
    for k, t in zip(labs, res):
        if t is None:
            out['missing'].append(k)
        elif any(t):
            out['pages'][k] = t
    if slug in RASHBAM:
        out['by'] = {}
        out['by_v'] = 2
        out['attribution'] = 'רש"י ורשב"ם: דפוס וילנא, דרך ספריא (נחלת הכלל)'
        if RASHBAM[slug] == 'prefer':
            rest = list(labs)
            out['missing'] = []
        else:
            rest = [k for k in labs if k not in out['pages'] and k not in out['missing']]
        with ThreadPoolExecutor(4) as ex:
            rb = list(ex.map(lambda k: fetch(tr, pages[k]['daf'], 'Rashbam'), rest))
        for k, t in zip(rest, rb):
            if t is None:
                if k not in out['pages']:
                    out['missing'].append(k)
            elif any(t):
                out['pages'][k] = t
                out['by'][k] = 'רשב״ם'
        out['pages'] = {k: out['pages'][k] for k in labs if k in out['pages']}
        print('%-14s רשב"ם ב-%d עמודים' % (slug, len(out['by'])))
    if out['missing'] and len(out['missing']) > len(labs) // 10:
        print('%-14s נכשל: %d עמודים לא נמשכו, לא נשמר' % (slug, len(out['missing'])))
        return 1
    os.makedirs(OUT, exist_ok=True)
    io.open(p, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n')
    print('%-14s %4d עמודים עם רש"י, %d לא נמשכו' % (slug, len(out['pages']), len(out['missing'])))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slugs', nargs='*')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--budget', type=int, default=0, help='שניות; אחריהן לא מתחילים מסכת חדשה')
    a = ap.parse_args()
    slugs = a.slugs
    if a.all:
        slugs = sorted(f[:-5] for f in os.listdir(os.path.join(HERE, 'data', 'sources')) if f.endswith('.json'))
    t0, bad = time.time(), 0
    for s in slugs:
        if a.budget and time.time() - t0 > a.budget:
            print('נגמר הזמן; הריצה הבאה תמשיך')
            break
        bad += one(s, a.force)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
