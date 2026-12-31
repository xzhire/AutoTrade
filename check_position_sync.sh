#!/bin/bash
# Check if position sync is working

echo "=== Recent Position Monitoring Logs ==="
journalctl -u cryptoai -n 200 --no-pager | grep -E "Monitoring|live positions|database record|Open positions|ATR calculated|Mark=" | tail -30

echo ""
echo "=== Database Positions Count ==="
mysql -uroot -pAdminMysqlAutoTrd@2024 crypto_ai -e "SELECT COUNT(*) as open_positions FROM positions WHERE state='OPEN';" 2>/dev/null

echo ""
echo "=== Database Position Details ==="
mysql -uroot -pAdminMysqlAutoTrd@2024 crypto_ai -e "SELECT symbol, side, entry_price, qty, state, opened_at FROM positions WHERE state='OPEN' ORDER BY opened_at DESC LIMIT 3;" 2>/dev/null

echo ""
echo "=== Live Service Status ==="
systemctl status cryptoai --no-pager | grep -E "Active|PID|Memory"
