#!/bin/bash
# queue.sh NAME SUB: wait until no sweep runs, then solve NAME
cd /tmp/claude-0/s/914143562866/scratchpad/work/three; while pgrep -f "sweep4.py" >/dev/null; do sleep 2; done; SUB=$2 bash sweep4.sh $1
