import re
L=open('rhd1.txt').read().split('\n')[2:]
m=[l[1:] for l in L if l.startswith('-')];p=[l[1:] for l in L if l.startswith('+')]
strip=lambda s:re.sub(r'\{(?:אם|הס):([^{}]*)\}',r'\1',s)
h=lambda s:('(נושא)' in s or 'כותרת-נושא' in s)
def v(s):
  s=s.replace('(נושא) ','').replace('[כותרת-נושא:','').rstrip(']')
  for _ in range(3): s=strip(s)
  return s
hp=[x for x in p if h(x)];hm=[x for x in m if h(x)]
print(len(hp),len([x for x in hp if '(נושא)' in x]),len(hm))
for x in hp: print(len(v(x)),v(x))
b=lambda A:re.sub(r'[\s\[\]]|צד:','',''.join(strip(strip(x)) for x in A if not h(x)))
print(b(m)==b(p))
oldn=sum(x.count('{אם:') for x in m if not h(x));newn=sum(x.count('{אם:') for x in p if not h(x));print('names',oldn,newn)
for x in p:
  if not h(x):print('B',x[:90])
for x in hm:
  if not any(v(y).startswith(v(x)) for y in hp):print('CHANGED',v(x))
