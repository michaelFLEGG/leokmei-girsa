import json,sys,difflib
S='/tmp/claude-0/s/892961304054/scratchpad/'
x,p,seg,*k=sys.argv[1:]
j=[l.split() for l in open(S+'jids2.txt') if l.split()[1:3]==[x,p]][0][3]
b=[s for s in json.load(open(f'_work/bahirut/{j}/batch.json')) if str(s['seg'])==seg][0]
B=b['text'].split('\n')
M=open(f'_work/sakem/{j}/leokmei.md').read().split('\n');MS=set(M)
print('##',x,p,seg)
for i,l in enumerate(B):
  if l not in MS and (not k or any(q in l for q in k)): print('+',l[:200],'  ◂', B[i+1][:110] if i+1<len(B) else '')
  elif k and any(q in l for q in k): print(' ',B[i-1][:50],'|',l[:200])
