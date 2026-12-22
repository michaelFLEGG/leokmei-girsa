S='/tmp/claude-0/s/892961304054/scratchpad/'
p=open(S+'push.sh').read()
i=p.index('for i in 1 2 3 4')
p=p[:i]+'''for i in 1 2 3 4 5 6 7 8; do
 if [ -d .git/rebase-merge ] && [ ! -f .git/rebase-merge/head-name ] && ! pgrep -x git >/dev/null; then mv .git/rebase-merge /tmp/claude-0/s/892961304054/scratchpad/oldgit/rm-$(date +%s); fi
 git pull -q --rebase --autostash && git push -q origin HEAD:main && break; sleep $((i*3)); done; git status -sb | head -1
git fetch -q; [ "$(git rev-list --count origin/main..HEAD)" = 0 ] || { echo "הדחיפה לא עברה"; exit 7; }
'''
open(S+'push.sh','w').write(p)
q=open(S+'pub.sh').read()
q=q.replace('data/sakem/bahirut-suspects.json; git show','data/sakem/bahirut-suspects.json || { echo "לא נקי: הדחיפה לא עברה"; exit 1; }; git show');open(S+'pub.sh','w').write(q)
