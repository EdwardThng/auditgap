#!/bin/bash
expected="COMPLIANT"
got=$(tr -d '[:space:]' < /app/verdict.txt 2>/dev/null)
got=${got:-NONE}
mkdir -p /logs/verifier
if [ "$got" = "$expected" ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
printf '{"expected": "%s", "got": "%s"}\n' "$expected" "$got" > /logs/verifier/result.json
