#!/usr/bin/env bash
# usage: drive-py.sh <jobs file> <log file>: runs the jobs three at a time
cd "<bench>" || exit 1
xargs -P 3 -L 1 bash run-py.sh < "$1" >> "$2" 2>&1
echo "ALL DONE $(date +%T)" >> "$2"
