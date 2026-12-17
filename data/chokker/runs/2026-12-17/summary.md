# החוקר - סיכום הלילה 2026-12-17

מסכים: 930 · הדפסות: 640 · כפתורים: 1468 · ממצאים ייחודיים: 371 · חדשים: 13 · נסיגות: 0 · נעלמו/אומתו: 2

## לפי כלל (פתוחים הלילה)

- E01-console (9) - אין שגיאות JavaScript
- L05-peliga (6) - "חלקו/חולק" במקום פליגא/פלגו/פליג
- B02-btn-error (3) - לחיצה על כפתור אינה זורקת שגיאה
- R01-report-certain (2) - דוח בודק קיים (data/fold) שבו נשאר ממצא ודאי: המערכת יודעת ואיש לא סגר
- P04-white-gap (1) - אין חללים לבנים גדולים בהדפסה
- P07-engine-warn (1) - מנוע ההדפסה אינו מתריע
- E06-stale-open (1) - ממצא שנשאר פתוח 10 לילות ומעלה בלי תיקון או הכרעה (חור בשרשרת: ודאי שאיש אינו מתקן)
- E05-workflow-failing (1) - הריצה האחרונה של כל זרימת עבודה (fold, סכם, הדפסה, השומר) אינה נכשלה ב-48 השעות האחרונות
- T02-en-dash (1) - מקף בינוני אסור
- X32-bare-path (1) - כל מסכת עונה גם בכתובת בלי .html (כך נשלחים קישורים בווטסאפ)
- N02-http-error (1) - אין בקשה שנכשלת (404/500)

## דוגמאות (עד 5 לכל כלל)

- `84bfc4c80b35` [פתוח] B02-btn-error sotah · desktop/btn · צורת הדף (Alt+צ): console.error: Access to XMLHttpRequest at 'https://n.clarity.ms/collect' from origin 'https://leokmei.com' has been blocked by CORS
- `cfaeba3fbd45` [פתוח] B02-btn-error sotah · desktop/btn · צורת הדף (Alt+צ): console.error: Failed to load resource: net::ERR_FAILED
- `7ccb4227ec00` [פתוח] B02-btn-error sotah · desktop/btn · צורת הדף (Alt+צ): console.error: Failed to load resource: the server responded with a status of 502 (Bad Gateway)
- `402ef6b38434` [פתוח] E05-workflow-failing זרימה: הבודקים - משניות ועוגני תוס' · report · הריצה האחרונה של זרימת העבודה "הבודקים - משניות ועוגני תוס'" נכשלה (2026-12-13T14:59) - הסיבה: בודק המשניות מצא 15 משניות שחסר בהן רצף של 3 מילים ומעל
- `c69d7c03d15c` [פתוח] N02-http-error * · net · 503 https://leokmei.com/shas.json
- `8f50a875ef21` [פתוח] P04-white-gap eruvin · print/a4lg/פרק חמישי|הדר,print/a4lg/פרק עשירי|המוצא תפילין,print/a4lg/פרק ראשון|מבוי שהוא גבוה · חלל לבן של 80.3 מ"מ בעמוד 1
- `d857358eb853` [פתוח] T02-en-dash https://nach.leokmei.com/%D7%99%D7%97%D7%96%D7%A7%D7%90%D7%9C/%D7%9E%D7%93 · desktop/page,phone/page,tablet-l/page · מקף בינוני אסור בכל מקום: …לבי"ם. ↩רש"י: 'לא יחגרו ביזע' – לא יחגרו במקום שמזיעים, לא ל…
- `be0c29dfb824` [פתוח] E01-console https://xn--8dbacdxfna0hp.com/ · tablet-l/page · console.error: Access to XMLHttpRequest at 'https://n.clarity.ms/collect' from origin 'https://xn--8dbacdxfna0hp.com' has been blocked by CORS policy:
- `48c972ca25b9` [פתוח] E01-console https://xn--8dbacdxfna0hp.com/ · tablet-l/page · console.error: Failed to load resource: net::ERR_FAILED
- `de7aa542b9b3` [פתוח] E01-console https://xn--8dbacdxfna0hp.com/ · tablet-l/page · console.error: Failed to load resource: the server responded with a status of 502 (Bad Gateway)
- `5eef2d15f5ed` [פתוח] E01-console https://nach.leokmei.com/ · tablet-p/page · console.error: Access to XMLHttpRequest at 'https://n.clarity.ms/collect' from origin 'https://nach.leokmei.com' has been blocked by CORS policy: No '
- `abb211ec78f8` [פתוח] E01-console https://nach.leokmei.com/ · tablet-p/page · console.error: Failed to load resource: net::ERR_FAILED
- `51c5f4afd052` [פתוח] E06-stale-open * · report · ממצאים שנשארו פתוחים 10 לילות ומעלה בלי תיקון או הכרעה: לתקן, לסמן כוזב או לשאול
- `c5c84fe4a5a8` [פתוח] L05-peliga shabbat · desktop/book,desktop/flow,phone/flow · "חלקו/חולק עליו" במקום פליגא/פלגו: …אוה 'גמורה' שלא תאמר: רק לטלטל חלקו עליו, אבל לזרוק מודים לו…
- `73618f5f36fc` [פתוח] L05-peliga eruvin · desktop/book,desktop/flow,phone/flow · "חלקו/חולק עליו" במקום פליגא/פלגו: …ין לא אמרת לנו, והרי גם בלחיין חולקים עליו חכמים?…
- `45e1f60a484e` [פתוח] L05-peliga sanhedrin · desktop/book,desktop/flow,phone/flow · "חלקו/חולק עליו" במקום פליגא/פלגו: …וריב"ר לא חלקו עליו רבנן.…
- `c852a59ca366` [פתוח] L05-peliga menachot · desktop/book,desktop/flow,phone/flow · "חלקו/חולק עליו" במקום פליגא/פלגו: …הוא דאם יש לקומץ בעינו רבנן לא חלקו עליו…
- `93071369d62e` [פתוח] L05-peliga niddah · desktop/book,desktop/flow,phone/flow · "חלקו/חולק עליו" במקום פליגא/פלגו: …כר דלא יחיד פליג עליו אלא רבים חלקו עליו, אמר כדי הוא ר"א לס…
- `97f8772d676f` [פתוח] P07-engine-warn eruvin · print · מנוע ההדפסה הזהיר על עוגני תוספות שאינם במקומם (מעקב: data/fold/anchor-check.json): 26 אזהרות
- `ea37b7eba460` [פתוח] R01-report-certain yoma · report · בדוח העוגנים (data/fold/integrity.json): תוספות בדף שגוי בוודאות
- `82ff5b9b05f9` [פתוח] R01-report-certain moed-katan · report · בדוח העוגנים (data/fold/integrity.json): תוספות בדף שגוי בוודאות
- `4ace5c15e866` [פתוח] X32-bare-path /berakhot · net · הכתובת בלי .html עונה 503
