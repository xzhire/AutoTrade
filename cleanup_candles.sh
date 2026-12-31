#!/bin/bash
# Wrapper script for cleanup_old_candles.py - designed for cron execution
# Non-interactive, logs all output

cd /root/cryptoai || exit 1
source venv/bin/activate || exit 1

# Add logging with timestamp
LOG_FILE="/root/cryptoai/cleanup.log"
{
    echo "========================================"
    echo "Cleanup started at $(date)"
    echo "========================================"
    
    # Run cleanup (no user input needed - script detects non-interactive mode)
    python cleanup_old_candles.py --days 30
    
    # Also do a stats check
    echo ""
    echo "Post-cleanup stats:"
    python cleanup_old_candles.py --stats
    
    echo ""
    echo "========================================"
    echo "Cleanup completed at $(date)"
    echo "========================================"
} >> "$LOG_FILE" 2>&1

# Also cleanup MySQL logs
find /var/log/mysql -type f -name "*.log" -mtime +7 -delete 2>/dev/null

exit 0
