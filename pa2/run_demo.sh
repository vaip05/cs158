#!/bin/bash
# Local 3-node ring demo for LCR leader election.
# Each process logs to its own file; terminal shows them separately at the end.
set -e
cd "$(dirname "$0")"

UUID1=11111111-1111-4111-8111-111111111111
UUID2=22222222-2222-4222-8222-222222222222
UUID3=aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa

rm -f log1.txt log2.txt log3.txt

# Silence shared stdout so the three processes don't interleave on the terminal.
# Full traces still go to log1.txt / log2.txt / log3.txt.
python3 myleprocess.py config1.txt log1.txt --uuid "$UUID1" >/dev/null 2>&1 &
PID1=$!
python3 myleprocess.py config2.txt log2.txt --uuid "$UUID2" >/dev/null 2>&1 &
PID2=$!
python3 myleprocess.py config3.txt log3.txt --uuid "$UUID3" >/dev/null 2>&1 &
PID3=$!

wait $PID1 $PID2 $PID3

echo "All processes exited."
echo
echo "========== Process 1 (log1.txt) =========="
cat log1.txt
echo
echo "========== Process 2 (log2.txt) =========="
cat log2.txt
echo
echo "========== Process 3 (log3.txt) =========="
cat log3.txt
