#!/bin/bash
# push.sh "הודעה" קבצים...
cd /home/user/leokmei-girsa; m="$1"; shift
echo "חשבון שני - סבב בהירות הש\"ס · $(date -u +%FT%TZ) · סדר מועד" > .locks/bahirut-shas.lock
git add .locks/bahirut-shas.lock "$@"
git diff --cached --name-only | grep -E '^_work|gemara\.md|chavruta' && { echo "חומר אסור"; exit 1; }
git commit -qm "$m

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01TFdvAvuQfCjKyPybJM3Axc"
for i in 1 2 3 4 5 6 7 8; do
 if [ -d .git/rebase-merge ] && [ ! -f .git/rebase-merge/head-name ] && ! pgrep -x git >/dev/null; then mv .git/rebase-merge /tmp/claude-0/s/892961304054/scratchpad/oldgit/rm-$(date +%s); fi
 git pull -q --rebase --autostash && git push -q origin HEAD:main && break; sleep $((i*3)); done; git status -sb | head -1
git fetch -q; [ "$(git rev-list --count origin/main..HEAD)" = 0 ] || { echo "הדחיפה לא עברה"; exit 7; }
