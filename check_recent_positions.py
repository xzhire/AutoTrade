"""Check recent positions that opened and closed immediately."""
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from crypto_ai.db.models import Position
from crypto_ai.db import get_db_session
from datetime import datetime, timedelta
from sqlalchemy import func

def main():
    with get_db_session() as session:
        # Get positions from last 7 days
        since = datetime.utcnow() - timedelta(days=7)
        
        positions = session.query(Position).filter(
            Position.opened_at >= since
        ).order_by(Position.opened_at.desc()).limit(30).all()
        
        print(f"\n{'='*120}")
        print(f"📊 Recent 30 Positions (Last 7 days)")
        print(f"{'='*120}\n")
        
        if not positions:
            print("⚠️  No positions found in database!")
            return
        
        for pos in positions:
            duration_seconds = 0
            if pos.closed_at and pos.opened_at:
                duration_seconds = (pos.closed_at - pos.opened_at).total_seconds()
            
            emoji = "🟢" if pos.state == "OPEN" else "🔴"
            
            print(f"{emoji} #{pos.id} {pos.symbol} {pos.side}")
            print(f"   Entry: ${pos.entry_price:.6f} | Qty: {pos.qty}")
            print(f"   State: {pos.state} | Reason: {pos.exit_reason or 'N/A'}")
            print(f"   Opened:  {pos.opened_at.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Closed:  {pos.closed_at.strftime('%Y-%m-%d %H:%M:%S') if pos.closed_at else 'N/A'}")
            print(f"   Duration: {duration_seconds:.0f} seconds")
            
            # Show PnL if closed
            if pos.closed_at and pos.exit_price:
                # Calculate PnL
                if pos.side == "LONG":
                    pnl_pct = ((float(pos.exit_price) / float(pos.entry_price)) - 1) * 100
                else:
                    pnl_pct = (1 - (float(pos.exit_price) / float(pos.entry_price))) * 100
                pnl_emoji = "💰" if pnl_pct > 0 else "💸"
                print(f"   {pnl_emoji} PnL: {pnl_pct:.2f}%")
            
            print()
        
        # Summary statistics
        if len(positions) == 0:
            print("\n⚠️  No positions to analyze")
            return
            
        immediate_closes = sum(1 for p in positions 
                              if p.closed_at and p.opened_at 
                              and (p.closed_at - p.opened_at).total_seconds() < 5)
        
        print(f"\n📈 Summary:")
        print(f"   Total positions: {len(positions)}")
        print(f"   Immediate closes (<5s): {immediate_closes} ({immediate_closes/len(positions)*100:.0f}%)")
        
        # Group by state_reason
        reasons = {}
        for p in positions:
            if p.exit_reason:
                reasons[p.exit_reason] = reasons.get(p.exit_reason, 0) + 1
        
        print(f"\n🔍 Close Reasons:")
        for reason, count in sorted(reasons.items(), key=lambda x: -x[1]):
            print(f"   {reason}: {count}")

if __name__ == "__main__":
    main()
