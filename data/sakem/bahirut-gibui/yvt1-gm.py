import json,re
p=json.load(open('/home/user/leokmei-girsa/data/sources/yevamot.json'))['pages']
o=''
for k in list(p)[:67]:
    o+='\n## '+k+' '+re.sub(r'[\u0591-\u05C7]|<[^>]+>','',' '.join(p[k]['gemara']))
o=o.replace(' — ',' - ')
print(len(o))
for i in range(0,len(o),24000): open(f'yvt1-g{i//24000}.txt','w').write(o[i:i+24000])
