# החוקר - סיכום הלילה 2026-12-06

מסכים: 10 · הדפסות: 9 · כפתורים: 32 · ממצאים ייחודיים: 8 · חדשים: 2 · נסיגות: 0 · נעלמו/אומתו: 1

## לפי כלל (פתוחים הלילה)

- T11-final-letter-mid (2) - אות סופית באמצע מילה
- N01-foreign-domain (1) - נטפרי: הכל תחת דומיין האתר, בלי סקריפטים, גופנים או שרתים חיצוניים
- L13-side-long (1) - כותרת צד עד שתי מילים, שלוש רק בחריג
- G05-font-fallback (1) - כל גופן שהדף מבקש נטען (לא גופן מערכת חלופי)
- P07-engine-warn (1) - מנוע ההדפסה אינו מתריע
- G04-tap-small (1) - כפתורים נוחים למגע בטאבלט ובטלפון
- E02-walk (1) - תקלה בהליכה עצמה (החוקר מתקן את עצמו)

## דוגמאות (עד 5 לכל כלל)

- `afb5d1af77a4` [פתוח] G05-font-fallback * · phone/btn:הש"ס arakhin,phone/btn:הש"ס avodah-zarah,phone/btn:הש"ס bava-batra · גופן לא נטען: Vilna (4 רכיבים)
- `f92bdde0130c` [פתוח] N01-foreign-domain * · net · leokmei-suggest.m7654301.workers.dev (42 בקשות) שרת ההצעות וההדפסה - לבדוק שנטפרי אינו חוסם (רצוי להעביר תחת leokmei.com)
- `5b457e626feb` [פתוח] L13-side-long kiddushin · desktop/book,desktop/flow,phone/flow · כותרת צד ארוכה מ-3 מילים: • בעו מרב עולא
- `bfd598aeddd4` [פתוח] P07-engine-warn kiddushin · print · מנוע ההדפסה הזהיר על עוגני תוספות שאינם במקומם (מעקב: data/fold/anchor-check.json): 2 אזהרות
- `d52bd8c38f7a` [פתוח] T11-final-letter-mid kiddushin · desktop/book,desktop/flow,phone/flow · אות סופית באמצע מילה: …י את לעצמך' לאשתו - האם גירושיןלמלאכה אמר לה, או לגמרי?…
- `d4915a93f658` [פתוח] T11-final-letter-mid kiddushin · desktop/book,desktop/flow,phone/flow · אות סופית באמצע מילה: …כדרכה מאן לימא שאין הנאה לשניהםועוד דהוקש משכבי אשה לשלא כדר…
- `1d74c16fa7ad` [פתוח] G04-tap-small * · phone/btn:השתקת צליל הלחיצה kiddushin,phone/btn:עוד kiddushin,phone/btn:תוס' kiddushin · כפתור קטן מדי למגע (63x20): חזרה לדף
- `5b702b0eb467` [פתוח] E02-walk * · walk · מדידת ה-PDF נכשלה (תקלה בחוקר): ^^^^^^^
  File "/home/user/leokmei-girsa/tools/chokker/walk.py", line 304, in measure_pdf
    import fitz
ModuleNotFou
