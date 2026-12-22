#!/bin/bash
# dump.sh <run> <slug>: ממתין עד 50 שניות, ואם נגמר - קורא
cd /home/user/leokmei-girsa; R=$1
for i in $(seq 1 7); do s=$(gh api repos/michaelFLEGG/leokmei-girsa/actions/runs/$R -q '[.status,.conclusion]|@tsv'); case "$s" in completed*) break;; esac; sleep 7; done; echo "$s"
case "$s" in completed*) J=$(gh api repos/michaelFLEGG/leokmei-girsa/actions/runs/$R/jobs -q '.jobs[]|select(.name=="packets")|.id'); gh api repos/michaelFLEGG/leokmei-girsa/actions/jobs/$J/logs > /tmp/claude-0/s/892961304054/scratchpad/dump-$2.log; node tools/sakem/bahirut.mjs read $2 /tmp/claude-0/s/892961304054/scratchpad/dump-$2.log | tail -8;; esac
