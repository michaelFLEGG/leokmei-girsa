exec(open('/tmp/claude-0/s/892961304054/scratchpad/yvna_scan.py').read())
import sys
for a in sys.argv[1:]:
    ch,u=map(int,a.split('/'))
    print('==',a); 
    for i,l in enumerate(units(ch)[u].split('\n')): print(i,l)
