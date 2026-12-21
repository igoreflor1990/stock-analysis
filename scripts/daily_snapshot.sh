#!/bin/zsh
# Daily Yahoo estimate snapshot, stored on this Mac only (D-032, D-052). Run by launchd on weekdays.
cd "/Users/igorflor/Claude/Claude Code/stock-analysis" || exit 1
echo "=== $(date) ===" >> cache/logs/snapshot.log
.venv/bin/python -m pipeline.estimates >> cache/logs/snapshot.log 2>&1
