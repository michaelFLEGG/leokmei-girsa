exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
def clean(t):
    t=re.sub(r'\[(?:תוס\'|מקור|דף|קבוע)[^\]]*\]','',t); t=re.sub(r'\{(?:הס|ב|נש|מש|אם|פס):','',t); return t.replace('}','').strip()
C={}
for l in open('yvna_5.txt'):
    a,b=l.split()[:2]; u,li=b.split('.'); C[(int(a),int(u),int(li))]=1
out=[]
for ch in range(1,17):
    flat=[]
    for u,t in units(ch).items():
        for li,l in enumerate(t.split('\n')): flat.append((u,li,l))
    idx=[i for i,(u,li,l) in enumerate(flat) if (ch,u,li) in C]
    for i in idx:
        u,li,l=flat[i]; block=[]; end='EOF'
        for u2,li2,l2 in flat[i+1:]:
            if '[צד:' in l2 or l2.startswith('(נושא)') or '[כותרת' in l2 or (ch,u2,li2) in C:
                end=('CAND' if (ch,u2,li2) in C else clean(l2)[:40] or l2[:40]); break
            c=clean(l2)
            if c: block.append(c[:75])
        out.append(f"# {ch} {u}.{li} {clean(l)[:80]} ||n={len(block)} => {end[:40]}")
        for b in block[:6]: out.append('   '+b)
        if len(block)>6: out.append('   …'+str(len(block)-6))
open('yvna_b.txt','w').write('\n'.join(out))
