#!/bin/bash
# Verify configuration update

echo "🔧 Checking Updated Configuration..."

cd /root/cryptoai
source venv/bin/activate

echo "📊 Current Settings:"
python -c "
from crypto_ai.config import get_settings
cfg = get_settings()
print(f'✅ Position Size: {cfg.POSITION_SIZE_PCT*100}% of wallet')
print(f'✅ Max Positions: {cfg.MAX_CONCURRENT_POSITIONS}')
print(f'✅ Leverage: {cfg.LEVERAGE}x')
print(f'✅ Mode: {cfg.MODE}')
print(f'✅ Risk ATR Multiplier: {cfg.RISK_ATR_MULTIPLIER}')
print('')
print('💰 Position Sizing Example (with 1000 USDT wallet):')
position_value = 1000 * cfg.POSITION_SIZE_PCT * cfg.LEVERAGE
print(f'   Position Value: ${position_value:.2f} USDT (6% * 5x leverage)')
print('')
"

echo "📋 Environment File Settings:"
grep -E "(POSITION_SIZE_PCT|LEVERAGE|MAX_CONCURRENT)" .env | head -5

echo ""
echo "🤖 Service Status:"
systemctl is-active cryptoai && echo "✅ Service: RUNNING" || echo "❌ Service: STOPPED"