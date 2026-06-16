#!/usr/bin/env bash
set -euo pipefail

if [ ! -d .runtime ]; then
  echo "No runtime directory found."
  exit 0
fi

for pid_file in .runtime/*.pid; do
  [ -e "$pid_file" ] || continue
  pid="$(cat "$pid_file")"
  if kill -0 "$pid" 2>/dev/null; then
    kill "$pid"
    echo "stopped $(basename "$pid_file" .pid)"
  fi
  rm -f "$pid_file"
done
