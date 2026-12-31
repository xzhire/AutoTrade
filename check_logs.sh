#!/bin/bash
# Check ATR and position management logs

echo "=== Recent ATR Calculations ==="
journalctl -u cryptoai -n 200 --no-pager | grep "ATR calculated" | tail -10

echo ""
echo "=== ATR Trailing Activations ==="
journalctl -u cryptoai -n 200 --no-pager | grep "Activating ATR trailing" | tail -5

echo ""
echo "=== ATR Re-stepping Events ==="
journalctl -u cryptoai -n 200 --no-pager | grep "Re-stepping trail" | tail -5

echo ""
echo "=== Position Management Blocks ==="
journalctl -u cryptoai -n 200 --no-pager | grep "BLOCKED" | tail -10

echo ""
echo "=== Opposite Signal Actions ==="
journalctl -u cryptoai -n 200 --no-pager | grep "Opposite signal" | tail -10

echo ""
echo "=== Current Monitoring (last 20 lines) ==="
journalctl -u cryptoai -n 20 --no-pager
