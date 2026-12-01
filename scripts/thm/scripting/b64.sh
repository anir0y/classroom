#!/bin/bash
# THM Scripting, Task 1: undo 50 layers of base64.  Usage: b64.sh <file>
data=$(cat "$1")
for i in $(seq 1 50); do
  data=$(printf '%s' "$data" | base64 -d)
done
echo "$data"
