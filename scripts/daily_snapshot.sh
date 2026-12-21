#!/bin/zsh
# Daily Yahoo estimate snapshot, stored on this Mac only (D-032, D-052). Run by launchd on weekdays.
# Then live tracking (D-060): records the latest completed month-end once (first weekday after it), rescoring after.
cd "/Users/igorflor/Claude/Claude Code/stock-analysis" || exit 1
echo "=== $(date) ===" >> cache/logs/snapshot.log
.venv/bin/python -m pipeline.estimates >> cache/logs/snapshot.log 2>&1
echo "=== $(date) ===" >> cache/logs/tracking.log
PYTHONWARNINGS=ignore .venv/bin/python -m pipeline.tracking run >> cache/logs/tracking.log 2>&1
