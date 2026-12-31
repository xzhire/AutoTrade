"""
Check recent positions with TP/SL details
"""
from decimal import Decimal
from crypto_ai.config import get_settings
from crypto_ai.db import get_session
from crypto_ai.db.models import Position
from sqlalchemy import desc

def check_positions():
    cfg = get_settings()
    session = get_session()
    
    try:
        # Get recent positions (both open and closed)
        positions = session.query(Position).filter(
            Position.mode == cfg.MODE
        ).order_by(desc(Position.opened_at)).limit(15).all()
        
        if not positions:
            print("❌ No positions found in database")
            return
        
        print(f"\n{'='*120}")
        print(f"📊 RECENT POSITIONS (LIVE MODE) - Last 15")
        print(f"{'='*120}\n")
        
        for i, pos in enumerate(positions, 1):
            # Calculate TP/SL percentages
            if pos.entry_price and pos.entry_price > 0:
                if pos.side == "LONG":
                    sl_pct = ((pos.entry_price - pos.sl) / pos.entry_price * 100) if pos.sl else 0
                    tp_pct = ((pos.tp - pos.entry_price) / pos.entry_price * 100) if pos.tp else 0
                else:  # SHORT
                    sl_pct = ((pos.sl - pos.entry_price) / pos.entry_price * 100) if pos.sl else 0
                    tp_pct = ((pos.entry_price - pos.tp) / pos.entry_price * 100) if pos.tp else 0
            else:
                sl_pct = 0
                tp_pct = 0
            
            # Calculate duration
            duration = None
            if pos.opened_at and pos.closed_at:
                duration = (pos.closed_at - pos.opened_at).total_seconds()
            
            # Status indicator
            status_emoji = {
                'OPEN': '🟢',
                'STOP_LOSS': '🛑',
                'TAKE_PROFIT': '🎯',
                'MANUAL': '✋',
                'EMERGENCY': '🚨'
            }.get(pos.state, '⚪')
            
            print(f"{status_emoji} #{i} {pos.symbol} {pos.side}")
            print(f"   State: {pos.state}")
            print(f"   Entry: ${pos.entry_price:.4f}")
            print(f"   SL:    ${pos.sl:.4f} ({sl_pct:+.2f}%)")
            print(f"   TP:    ${pos.tp:.4f} ({tp_pct:+.2f}%)")
            print(f"   Qty:   {pos.qty}")
            
            # Timestamps
            opened_str = pos.opened_at.strftime('%H:%M:%S') if pos.opened_at else 'N/A'
            closed_str = pos.closed_at.strftime('%H:%M:%S') if pos.closed_at else 'OPEN'
            print(f"   Time:  {opened_str} → {closed_str}", end='')
            
            if duration:
                minutes = int(duration // 60)
                seconds = int(duration % 60)
                print(f" ({minutes}m {seconds}s)")
            else:
                print()
            
            # SL/TP order IDs
            if pos.sl_order_id or pos.tp_order_id:
                print(f"   Orders: SL={pos.sl_order_id or 'None'}, TP={pos.tp_order_id or 'None'}")
            
            print()
        
        # Summary statistics
        total = len(positions)
        open_count = sum(1 for p in positions if p.state == 'OPEN')
        sl_count = sum(1 for p in positions if p.state == 'STOP_LOSS')
        tp_count = sum(1 for p in positions if p.state == 'TAKE_PROFIT')
        
        print(f"{'='*120}")
        print(f"📈 SUMMARY: Total={total}, Open={open_count}, SL={sl_count}, TP={tp_count}")
        print(f"{'='*120}\n")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    check_positions()
