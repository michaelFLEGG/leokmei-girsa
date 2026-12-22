import json,sys
S='/tmp/claude-0/s/892961304054/scratchpad/'
x,p,seg,*ks=sys.argv[1:]
j=[l.split() for l in open(S+'jids2.txt') if l.split()[1:3]==[x,p]][0][3]
b=[s for s in json.load(open(f'_work/bahirut/{j}/batch.json')) if str(s['seg'])==seg][0]['text'].split('\n')
for i,l in enumerate(b):
  if any(k in l for k in ks): print(x,p,seg,'|',b[i-1][:120],'|',l[:220])
