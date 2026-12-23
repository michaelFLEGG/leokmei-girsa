# -*- coding: utf-8 -*-
"""edits_guard.py - דף שנפתח מכלי אוטומטי אינו כותב לשכבת העריכות כשאין לו מה לשלוח (22.12.2026).

הדף במצב מנהל מושך בטעינה את העריכות בבקשת PUT /edits, גם כשהרשימה שלו ריקה. השרת קורא אז את רשומת המסכת וכותב
אותה כולה בחזרה, והקריאה מן המאגר יכולה להיות ישנה בדקה ויותר: עריכות שהמנהל שמר בינתיים נמחקות מן השרת.
כאן בקשה עם רשימה ריקה הופכת לקריאה בלבד (GET /edits). בקשה שיש בה עריכות עוברת כרגיל.

23.12.2026: "הסקירה החכמה" (skira_pass.js, skAutoRun) מחילה בטעינת הדף, לבד, תיקונים מממצאי הבקרה של המסכת. בדף של כלי
אוטומטי התיקונים האלה נכנסו בשם הקבלה ושינו מילים (זבחים פח. "אבא שאולאמר", מנחות ונדה "ואם לאו" - "ואם לא"). כאן
הדף של הכלי אינו מקבל ממצאי בקרה, ולכן אין לו מה להחיל. אצל המנהל דבר אינו משתנה."""
import json, urllib.request

API = 'https://leokmei-suggest.m7654301.workers.dev'


def guard(ctx, key):
    def h(route):
        q = route.request
        if q.method != 'PUT':
            return route.continue_()
        try:
            body = json.loads(q.post_data or '')
        except Exception:
            return route.continue_()
        if body.get('edits'):
            return route.continue_()
        r = urllib.request.Request(API + '/edits?slug=' + body['slug'], headers={'x-admin-key': key, 'user-agent': 'leokmei-sakem'})
        with urllib.request.urlopen(r, timeout=60) as f:
            txt = f.read().decode('utf-8')
        print('עריכות: קריאה בלבד במקום כתיבה ריקה (' + body['slug'] + ')')
        return route.fulfill(status=200, content_type='application/json; charset=utf-8',
                             headers={'access-control-allow-origin': '*'}, body=txt)
    ctx.route(lambda u: u.split('?')[0] == API + '/edits', h)
    ctx.route(lambda u: u.startswith(API + '/bakara/'), lambda route: route.fulfill(
        status=200, content_type='application/json; charset=utf-8',
        headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}, body='{"doc":null}'))
