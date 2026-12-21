#!/bin/zsh
# Start or resume the delisted-company price download (D-041, D-052) in the background.
# Safe to run any time: the Python script refuses to start a second copy and picks up where it stopped.
# Progress: PYTHONPATH=. .venv/bin/python -m pipeline.tiingo_history status    Log: cache/logs/tiingo.log
cd "$(dirname "$0")/.." || exit 1
mkdir -p cache/logs
PYTHONPATH=. nohup .venv/bin/python -u -m pipeline.tiingo_history run >> cache/logs/tiingo.log 2>&1 &
echo "started pid $! (log: cache/logs/tiingo.log)"
