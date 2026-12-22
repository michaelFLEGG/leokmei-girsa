import re,sys
def load(ch):
    s=open(f'/home/user/leokmei-girsa/_work/sakem/prep-pesachim-{ch}/leokmei.md').read()
    s=re.sub(r"\[תוס':\d+\]|\[מקור:[^\]]*\]\n?|\[קבוע:\d+\]\n?",'',s)
    s=re.sub(r' \(כותרת / עיטור\)','',s)
    return s
if __name__=='__main__':
    s=load(sys.argv[1]); a=int(sys.argv[2]); n=int(sys.argv[3]) if len(sys.argv)>3 else 24000
    print(len(s)); print(s[a:a+n])
