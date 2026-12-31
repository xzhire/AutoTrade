#!/usr/bin/env python3
"""Analyze trading performance and SL/TP effectiveness"""

from crypto_ai.db.models import Trade, Position
from crypto_ai.db import get_session
from datetime import datetime, timedelta
from decimal import Decimal

session = get_session()

# Get trades from last 24h
since = datetime.utcnow() - timedelta(hours=24)
trades = session.query(Trade).filter(Trade.closed_at >= since).all()

total = len(trades)
wins = sum(1 for t in trades if t.pnl and t.pnl > 0)
losses = sum(1 for t in trades if t.pnl and t.pnl < 0)

print('=== TRADE ANALYSIS (Last 24h) ===')
print(f'Total Trades: {total}')
if total > 0:
    print(f'Wins: {wins} ({wins/total*100:.1f}%)')
    print(f'Losses: {losses} ({losses/total*100:.1f}%)')
    print()
    
    total_pnl = sum(t.pnl for t in trades if t.pnl)
    avg_win = sum(t.pnl for t in trades if t.pnl and t.pnl > 0) / wins if wins > 0 else 0
    avg_loss = sum(t.pnl for t in trades if t.pnl and t.pnl < 0) / losses if losses > 0 else 0
    
    print(f'Total PnL: ${total_pnl:.2f}')
    print(f'Avg Win: ${avg_win:.2f}')
    print(f'Avg Loss: ${avg_loss:.2f}')
    if avg_loss != 0:
        print(f'Risk/Reward Ratio: {abs(avg_win/avg_loss):.2f}')
    print()
    
    # Exit reasons breakdown
    print('=== EXIT REASONS ===')
    exit_reasons = {}
    for t in trades:
        reason = t.exit_reason or t.state or 'UNKNOWN'
        exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
    
    for reason, count in sorted(exit_reasons.items(), key=lambda x: x[1], reverse=True):
        print(f'{reason}: {count} ({count/total*100:.1f}%)')
    print()
    
    # Show recent losses
    print('=== RECENT LOSSES (Last 10) ===')
    recent_losses = sorted([t for t in trades if t.pnl and t.pnl < 0], 
                          key=lambda x: x.closed_at, reverse=True)[:10]
    for t in recent_losses:
        pnl_pct = (float(t.pnl) / (float(t.entry_price) * float(t.qty))) * 100 if t.entry_price and t.qty else 0
        duration = (t.closed_at - t.opened_at).seconds // 60 if t.closed_at and t.opened_at else 0
        print(f'{t.symbol:15} ${t.pnl:>7.2f} ({pnl_pct:>6.2f}%) {duration:>3}m - {t.exit_reason or t.state}')

    # Analyze SL/TP hit rates
    print('\n=== SL/TP EFFECTIVENESS ===')
    sl_hits = sum(1 for t in trades if 'SL' in (t.exit_reason or t.state or ''))
    tp_hits = sum(1 for t in trades if 'TP' in (t.exit_reason or t.state or ''))
    
    print(f'SL Triggered: {sl_hits} ({sl_hits/total*100:.1f}% of all trades)')
    print(f'TP Triggered: {tp_hits} ({tp_hits/total*100:.1f}% of all trades)')
    
    # Analyze SL/TP distances
    print('\n=== SL/TP DISTANCE ANALYSIS ===')
    if trades:
        sl_distances = []
        tp_distances = []
        for t in trades:
            if t.entry_price and t.sl:
                sl_dist_pct = abs((float(t.sl) - float(t.entry_price)) / float(t.entry_price)) * 100
                sl_distances.append(sl_dist_pct)
            if t.entry_price and t.tp:
                tp_dist_pct = abs((float(t.tp) - float(t.entry_price)) / float(t.entry_price)) * 100
                tp_distances.append(tp_dist_pct)
        
        if sl_distances:
            print(f'Avg SL Distance: {sum(sl_distances)/len(sl_distances):.2f}%')
            print(f'Min SL Distance: {min(sl_distances):.2f}%')
            print(f'Max SL Distance: {max(sl_distances):.2f}%')
        if tp_distances:
            print(f'Avg TP Distance: {sum(tp_distances)/len(tp_distances):.2f}%')
            print(f'Min TP Distance: {min(tp_distances):.2f}%')
            print(f'Max TP Distance: {max(tp_distances):.2f}%')

else:
    print('No trades in last 24 hours')

# Check current open positions
print('\n=== CURRENT OPEN POSITIONS ===')
open_positions = session.query(Position).filter(Position.state == 'OPEN').all()
print(f'Total Open: {len(open_positions)}')
for pos in open_positions[:5]:  # Show first 5
    print(f'{pos.symbol:15} {pos.side:5} Entry:${pos.entry_price} SL:${pos.sl} TP:${pos.tp}')

session.close()
