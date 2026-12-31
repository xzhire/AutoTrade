#!/bin/bash
echo "=== Database Open Positions ==="
mysql -uroot -pAdminMysqlAutoTrd@2024 crypto_ai -e "SELECT symbol, side, entry_price, state FROM positions WHERE state='OPEN' LIMIT 5;" 2>/dev/null

echo ""
echo "=== Recent Monitor Logs (last 2 minutes) ==="
journalctl -u cryptoai --since "2 minutes ago" --no-pager | grep -E "Created DB|ATR calculated|Monitoring|Open positions" | tail -20
