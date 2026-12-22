import json,sys,difflib
o=json.load(open(f'data/sakem/out/{sys.argv[1]}.json'))
for x in o['items']:
    print('### קטע',x.get('iid'))
    if x.get('orig')==x.get('text'): continue
    for l in difflib.unified_diff(x['orig'].split('\n'),x['text'].split('\n'),n=1,lineterm=''): print(l)
