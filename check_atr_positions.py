"""Check ATR trailing status of current positions"""
import sys
sys.path.insert(0, "/root/cryptoai")

from crypto_ai.db import get_session
from crypto_ai.db.models import Position

session = get_session()

positions = session.query(Position).filter(Position.state == "OPEN").all()

print(f"Found {len(positions)} open positions:\n")

for pos in positions:
    print(f"Symbol: {pos.symbol}")
    print(f"  Side: {pos.side}")
    print(f"  Entry: ${pos.entry_price}")
    print(f"  SL: ${pos.sl} | TP: ${pos.tp}")
    print(f"  Trailing Active: {pos.trailing_active}")
    print(f"  Partial Take Done: {pos.partial_take_done}")
    print(f"  Last Rearm Price: {pos.last_rearm_price}")
    print()

session.close()
