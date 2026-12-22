import sys
p,i=int(sys.argv[1]),int(sys.argv[2])
s=open(f'psna{p}.txt').read()
# split at line ends into ~26000-char chunks
ch=[];cur=''
for l in s.split('\n'):
    if len(cur)+len(l)>15000: ch.append(cur); cur=''
    cur+=l+'\n'
ch.append(cur)
print(f'== p{p} chunk {i}/{len(ch)-1}'); print(ch[i])
