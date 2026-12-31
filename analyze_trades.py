#!/usr/bin/env python3
"""Analyze recent trades to check holding times and patterns."""

from crypto_ai.db import get_session
from crypto_ai.db.models import Trade
from sqlalchemy import desc
import datetime

def analyze_recent_trades():
    session = get_session()
    try:
        recent_trades = session.query(Trade).filter(
            Trade.closed_at >= datetime.datetime.utcnow() - datetime.timedelta(hours=1)
        ).order_by(desc(Trade.closed_at)).limit(15).all()

        print('Recent Trades (Last 1 hour):')
        print('=' * 80)
        
        quick_exits = 0
        total_trades = len(recent_trades)
        
        for trade in recent_trades:
            duration_min = (trade.closed_at - trade.opened_at).total_seconds() / 60
            print(f'{trade.symbol:15} {trade.side:5} {trade.pnl_pct:6.2f}% in {duration_min:5.1f}min (status: {trade.status})')
            
            if duration_min < 2:  # Less than 2 minutes = quick exit
                quick_exits += 1
        
        print('=' * 80)
        print(f'Total trades: {total_trades}')
        print(f'Quick exits (<2min): {quick_exits} ({quick_exits/total_trades*100:.1f}% if {total_trades > 0} else 0%)')
        
        # Check average holding time
        if recent_trades:
            avg_duration = sum((t.closed_at - t.opened_at).total_seconds() / 60 for t in recent_trades) / len(recent_trades)
            print(f'Average holding time: {avg_duration:.1f} minutes')

    finally:
        session.close()

if __name__ == "__main__":
    analyze_recent_trades()