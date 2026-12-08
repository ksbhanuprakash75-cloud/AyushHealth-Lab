#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -f hospital.db ]; then
  if [ ! -f healthcare_dataset.csv ]; then
    echo "Copy healthcare_dataset.csv from Downloads into this folder first."
    exit 1
  fi
  python3 import_dataset.py
fi
echo "Building AyushHealth..."
c++ -std=c++17 -O2 main.cpp -o ayush
./ayush test
PORT="${1:-8004}"
if [ -z "${GROQ_API_KEY:-}" ] && [ -t 0 ]; then
  printf 'Enter Groq API key (hidden; press Enter for local chat): '
  read -r -s GROQ_API_KEY
  printf '\n'
  export GROQ_API_KEY
fi
echo "Open http://127.0.0.1:$PORT in your browser. Press Control+C to stop."
python3 server.py --port "$PORT"
