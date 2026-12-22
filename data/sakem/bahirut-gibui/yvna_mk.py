exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
import json,re
E=collections={} 
out={ch:[] for ch in range(1,17)}
for l in open('yvna_list.txt'):
    p=l.split(); ch,u,li=map(int,p[:3]); h=' '.join(p[3:])
    t=units(ch)[u]; L=t.split('\n')[li]
    name=h[2:] if h.startswith('- ') else h
    pat=r"\{אם:\s*"+r"(?:\s*\}\s*\{אם:)?\s*".join(re.escape(w) for w in name.split())+r"(?![א-ת\"'])\s*"
    m=re.search(pat,L); assert m,(ch,u,h,L)
    e=m.end(); closed=False
    tail=re.match(r":?\s*(\})?\s*:?[ ]*",L[e:]); 
    closed=bool(tail[1]); e+=tail.end()
    before=L[:m.start()]
    keep='{ב: }' if '{ב: }' in before else ''
    assert re.fullmatch(r"(?:\(תשובה\) )?(?:\{ב: \})?(?:\{ב:•\} )?(?:• )?",before),(ch,u,before)
    old=L[:e]; new=f"[צד:{h}:]\n"+keep+('' if closed else '{אם:')
    k=e
    while t.count(old)!=1:
        k+=1; old=L[:k]; new2=new+L[e:k]
        assert k<=len(L)
    if k>e: new=new2
    why='בה10: '+('התירוץ' if h.startswith('- ') else 'האמורא' if name!="ר' שמעון" else 'שם החכם')+(' בשם האמורא' if h.startswith('- ') else '')+' בכותרת הצד'
    if re.match(r'(?:[א-ה]\.) ',name): why='בה5, בה10: כל השיטות באותה תבנית'
    out[ch].append({"u":u,"old":old,"new":new,"why":why})
# סימון שמות
def mk(ch,u,old,new): out[ch].append({"u":u,"old":old,"new":new,"why":"בה10: שם מסומן"})
mk(2,688,'שפירש רבא קרא','שפירש {אם:רבא} קרא')
mk(3,968,"ובהמשך ר' אשי דוחה","ובהמשך {אם:ר' אשי} דוחה")
mk(3,1144,'אשת רבא התעברה','אשת {אם:רבא} התעברה')
mk(3,838,'{הס:אבל רב}','{הס:אבל {אם:רב}}')
mk(4,1202,'[הפי\' לרי"ו]','[הפי\' {אם:לרי"ו}]')
mk(4,1570,'[שמעון התימני ד','[{אם:שמעון התימני} ד')
mk(4,1570,'[ריה"ו ד','[{אם:ריה"ו} ד')
mk(6,2091,'[ולא כרב ושמואל שנקטו','[ולא {אם:כרב} {אם:ושמואל} שנקטו')
mk(6,2372,'[רבא: כיון','[{אם:רבא}: כיון')
mk(8,2775,'[כר"ש (עג.)]','[{אם:כר"ש} (עג.)]')
mk(8,3089,'[ריו"ס]','[{אם:ריו"ס}]')
mk(8,3106,'[ר"ה]','[{אם:ר"ה}]')
mk(8,3117,'[ר"ה]','[{אם:ר"ה}]')
mk(9,3276,'[דר"ע]','[{אם:דר"ע}]')
mk(10,3511,'{הס:[ורב]}','{הס:[{אם:ורב}]}')
mk(13,4301,'רק כאן אמר רב -','רק כאן אמר {אם:רב} -')
mk(13,4301,'רק שם אמר שמואל -','רק שם אמר {אם:שמואל} -')
mk(16,4948,"ר''א ורבינא בר''ל ורי''ו","{אם:ר''א} {אם:ורבינא} {אם:בר''ל} {אם:ורי''ו}")
mk(16,4952,"קושיות על ר''ל","קושיות על {אם:ר''ל}")
for ch,L in out.items():
    L.sort(key=lambda e:e['u'])  # stable
    json.dump(L,open(f'yv{ch}-names.json','w'),ensure_ascii=False,indent=0)
    print(ch,len(L),sum('[צד:' in e['new'] for e in L))
