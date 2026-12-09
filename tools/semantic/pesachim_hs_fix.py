# -*- coding: utf-8 -*-
"""פרומפט 135: החזרת הסוגריים המרובעים שבתוך סגנון הסבר לתיקונים שאבדו (הדף מסתיר אותם בתצוגה מ-9.12)."""
import json, re, html, sys
L = json.load(open('lines.json', encoding='utf-8'))
V = json.load(open('verify-full.json', encoding='utf-8'))
E = json.load(open('../../data/semantic/pesachim-9.12-rest.json', encoding='utf-8'))
E = E if isinstance(E, list) else E['edits']
lost = {x['k'] for x in V['mine']['lost']}
byk = {x['k']: x for x in L}
TAG = re.compile(r'<[^>]+>')
def plain(h): return html.unescape(TAG.sub('', h))
def unbr_hs(h):   # כמו hsLook בדף
    st = []; out = []
    for m in re.finditer(r'<(/?)(i|b)\b([^>]*)>|([^<]+)', h):
        cl, tg, at, tx = m.groups()
        if tx is not None: out.append(re.sub(r'[\[\]]', '', tx) if any(st) else tx)
        elif cl: st.pop() if st else None; out.append(m.group(0))
        else: st.append('class="hs"' in at); out.append(m.group(0))
    return ''.join(out)
NIK = re.compile('[֑-ׇ]')
def nonik(x): return NIK.sub('', x)
def restore(H, D, nik=False):
    """מחליף את תוכן כל מקטע הסבר ב-H בתוכן המקביל שבנתונים (שם הסוגריים)."""
    HS = re.compile(r'(<i class="hs">)((?:(?!</?i).)*?)(</i>)', re.S)
    dh = [html.unescape(m.group(2)) for m in HS.finditer(D)]
    hh = list(HS.finditer(H))
    if len(dh) != len(hh): return None
    out = []; last = 0
    for m, d in zip(hh, dh):
        hm = html.unescape(m.group(2))
        if nik: hm = nonik(hm)
        if re.sub(r'[\[\]]', '', d) != hm and d != hm: return None
        out.append(H[last:m.start(2)]); out.append(d); last = m.end(2)
    out.append(H[last:])
    o = ''.join(out)
    if nik: return o if nonik(plain(o)) == nonik(plain(D)) else None
    return o if plain(o) == plain(D) else None
fixed = []; fail = []
for e in E:
    if e['k'] not in lost: continue
    if e.get('op') == 'struct':
        t0 = e['texts'][0]
        c = [x for x in L if plain(unbr_hs(x['h'])) == t0 and x['daf'] == e['daf']] or [x for x in L if plain(unbr_hs(x['h'])) == t0]
        if len(c) != 1: fail.append((e['k'], 'line', len(c))); continue
        D = c[0]['h']; dp = plain(D)
        # חלק הצד (המילים הראשונות) אינו מכיל סוגריים: מורידים אותו מן D
        side = e['resT'][1]
        if not dp.startswith(side): fail.append((e['k'], 'side')); continue
        rest_d = dp[len(side):].lstrip()
        nb = restore(e['res'][0][1], D)
        if nb is None:
            HS = re.compile(r'(<i class="hs">)((?:(?!</?i\b).)*?)(</i>)', re.S)
            dh = [html.unescape(m.group(2)) for m in HS.finditer(D)]; H = e['res'][0][1]; hh = list(HS.finditer(H))
            nb = None
            if len(dh) == len(hh):
                o=[]; last=0
                for m, d in zip(hh, dh): o.append(H[last:m.start(2)]); o.append(d); last = m.end(2)
                o.append(H[last:]); nb = ''.join(o)
        if nb is None or plain(nb) != rest_d: fail.append((e['k'], 'restore', rest_d[:40])); continue
        n = dict(e); n['texts'] = [dp]; n['res'] = [[e['res'][0][0], nb], e['res'][1], e['res'][2]]; n['resT'] = [plain(nb), side]
        fixed.append(n)
    else:
        x = byk.get(e['k'])
        if not x or plain(unbr_hs(x['h'])) != e['was']:
            c = [y for y in L if plain(unbr_hs(y['h'])) == e['was'] and y['daf'] == e['daf']]
            x = c[0] if len(c) == 1 else None
        if not x: fail.append((e['k'], 'nokey')); continue
        D = x['h']
        if plain(unbr_hs(D)) != e['was']: fail.append((e['k'], 'was')); continue
        wh = restore(e['wasH'], D); nh = restore(e['nowH'], D, nik=True)
        if wh is None or nh is None: fail.append((e['k'], 'restore')); continue
        n = dict(e); n['wasH'] = wh; n['nowH'] = nh; n['was'] = plain(wh); n['now'] = plain(nh)
        if n['was'] != plain(D) or nonik(n['now']) != nonik(plain(D)): fail.append((e['k'], 'plain')); continue
        fixed.append(n)
print('fixed', len(fixed), 'fail', len(fail)); [print(f) for f in fail]
json.dump({'slug': 'pesachim', 'edits': fixed}, open('../../data/semantic/pesachim-9.12-hs-fix.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for n in fixed[:2] + [f for f in fixed if f.get('op') == 'struct'][:2]:
    print(json.dumps({a: n[a] for a in n if a in ('k', 'nowH', 'res', 'texts')}, ensure_ascii=False)[:500])
