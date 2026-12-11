#!/bin/bash
# Sequential render queue: runs each line of jobs.txt once (marks done in jobs.done)
cd "$(dirname "$0")"
while true; do
  job=$(grep -vxF -f jobs.done jobs.txt 2>/dev/null | head -1)
  if [ -z "$job" ]; then sleep 20; continue; fi
  while pgrep -f "shears.py -- .*final" >/dev/null; do sleep 15; done
  echo "$(date -u +%H:%M:%S) START $job" >> queue.log
  bash -c "$job" >> queue.log 2>&1
  echo "$job" >> jobs.done
  echo "$(date -u +%H:%M:%S) END $job" >> queue.log
done
