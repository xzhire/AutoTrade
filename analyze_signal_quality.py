#!/usr/bin/env python3
"""Analyze signal quality and suggest improvements."""

import os
import sys
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from crypto_ai.config import get_settings
from crypto_ai.db import get_session
from crypto_ai.db.models import Signal, Trade, Position
from sqlalchemy import and_, func, desc
import pandas as pd

def analyze_recent_signals():
    """Analyze recent signal performance and bias."""
    session = get_session()
    
    try:
        # Get signals from last 24 hours
        since = datetime.utcnow() - timedelta(hours=24)
        
        signals = session.query(Signal).filter(
            Signal.timestamp >= since
        ).order_by(desc(Signal.timestamp)).all()
        
        if not signals:
            print("❌ No signals found in last 24 hours")
            return
        
        # Analyze signal distribution
        signal_counts = {"LONG": 0, "SHORT": 0, "NEUTRAL": 0}
        score_ranges = {"0.0-0.3": 0, "0.3-0.4": 0, "0.4-0.6": 0, "0.6-0.7": 0, "0.7-1.0": 0}
        
        total_signals = len(signals)
        
        for signal in signals:
            signal_counts[signal.signal] += 1
            
            score = signal.final_score
            if score <= 0.3:
                score_ranges["0.0-0.3"] += 1
            elif score <= 0.4:
                score_ranges["0.3-0.4"] += 1
            elif score <= 0.6:
                score_ranges["0.4-0.6"] += 1
            elif score <= 0.7:
                score_ranges["0.6-0.7"] += 1
            else:
                score_ranges["0.7-1.0"] += 1
        
        print(f"📊 SIGNAL ANALYSIS (Last 24h - {total_signals} signals)")
        print("=" * 60)
        
        print("\n🎯 Signal Distribution:")
        for signal_type, count in signal_counts.items():
            pct = (count / total_signals) * 100
            print(f"  {signal_type:8}: {count:4d} ({pct:5.1f}%)")
        
        # Check for bias
        long_pct = (signal_counts["LONG"] / total_signals) * 100
        short_pct = (signal_counts["SHORT"] / total_signals) * 100
        
        if long_pct > 70:
            print(f"🚨 STRONG LONG BIAS DETECTED: {long_pct:.1f}% LONG vs {short_pct:.1f}% SHORT")
        elif short_pct > 70:
            print(f"🚨 STRONG SHORT BIAS DETECTED: {short_pct:.1f}% SHORT vs {long_pct:.1f}% LONG")
        else:
            print(f"✅ Signal bias acceptable: {long_pct:.1f}% LONG vs {short_pct:.1f}% SHORT")
        
        print("\n📈 Score Distribution:")
        for range_name, count in score_ranges.items():
            pct = (count / total_signals) * 100
            print(f"  {range_name:8}: {count:4d} ({pct:5.1f}%)")
        
    except Exception as e:
        print(f"❌ Error analyzing signals: {e}")
    finally:
        session.close()


def analyze_trade_performance():
    """Analyze trade performance and win rate by signal strength."""
    session = get_session()
    
    try:
        # Get completed trades from last 48 hours
        since = datetime.utcnow() - timedelta(hours=48)
        
        trades = session.query(Trade).filter(
            and_(
                Trade.closed_at >= since,
                Trade.status.in_(["STOP_LOSS", "TAKE_PROFIT", "MANUAL_CLOSE"])
            )
        ).order_by(desc(Trade.closed_at)).all()
        
        if not trades:
            print("❌ No completed trades found in last 48 hours")
            return
        
        print(f"\n💰 TRADE PERFORMANCE ANALYSIS (Last 48h - {len(trades)} trades)")
        print("=" * 60)
        
        # Overall stats
        wins = [t for t in trades if t.pnl_pct > 0]
        losses = [t for t in trades if t.pnl_pct <= 0]
        
        win_rate = (len(wins) / len(trades)) * 100
        avg_win = sum(t.pnl_pct for t in wins) / len(wins) if wins else 0
        avg_loss = sum(t.pnl_pct for t in losses) / len(losses) if losses else 0
        avg_pnl = sum(t.pnl_pct for t in trades) / len(trades)
        
        print(f"\n📊 Overall Performance:")
        print(f"  Total trades: {len(trades)}")
        print(f"  Wins: {len(wins)} ({win_rate:.1f}%)")
        print(f"  Losses: {len(losses)} ({100-win_rate:.1f}%)")
        print(f"  Average win: {avg_win:.3f}%")
        print(f"  Average loss: {avg_loss:.3f}%")
        print(f"  Average PnL: {avg_pnl:.3f}%")
        
        if avg_loss != 0:
            risk_reward = abs(avg_win / avg_loss)
            print(f"  Risk:Reward: 1:{risk_reward:.2f}")
        
        # Analyze by side
        long_trades = [t for t in trades if t.side == "LONG"]
        short_trades = [t for t in trades if t.side == "SHORT"]
        
        print(f"\n📈 Performance by Side:")
        
        if long_trades:
            long_wins = [t for t in long_trades if t.pnl_pct > 0]
            long_win_rate = (len(long_wins) / len(long_trades)) * 100
            long_avg_pnl = sum(t.pnl_pct for t in long_trades) / len(long_trades)
            print(f"  LONG: {len(long_trades)} trades, {long_win_rate:.1f}% win rate, {long_avg_pnl:.3f}% avg PnL")
        
        if short_trades:
            short_wins = [t for t in short_trades if t.pnl_pct > 0]
            short_win_rate = (len(short_wins) / len(short_trades)) * 100
            short_avg_pnl = sum(t.pnl_pct for t in short_trades) / len(short_trades)
            print(f"  SHORT: {len(short_trades)} trades, {short_win_rate:.1f}% win rate, {short_avg_pnl:.3f}% avg PnL")
        
        # Analyze by exit reason
        exit_reasons = {}
        for trade in trades:
            reason = trade.status
            if reason not in exit_reasons:
                exit_reasons[reason] = []
            exit_reasons[reason].append(trade)
        
        print(f"\n🚪 Performance by Exit Reason:")
        for reason, reason_trades in exit_reasons.items():
            reason_wins = [t for t in reason_trades if t.pnl_pct > 0]
            reason_win_rate = (len(reason_wins) / len(reason_trades)) * 100
            reason_avg_pnl = sum(t.pnl_pct for t in reason_trades) / len(reason_trades)
            print(f"  {reason:12}: {len(reason_trades):3d} trades, {reason_win_rate:5.1f}% win, {reason_avg_pnl:7.3f}% avg")
        
        # Holding time analysis
        holding_times = []
        for trade in trades:
            if trade.opened_at and trade.closed_at:
                holding_minutes = (trade.closed_at - trade.opened_at).total_seconds() / 60
                holding_times.append(holding_minutes)
        
        if holding_times:
            avg_holding = sum(holding_times) / len(holding_times)
            print(f"\n⏱️  Average holding time: {avg_holding:.1f} minutes")
            
            # Quick vs longer trades
            quick_trades = [t for t in trades if t.opened_at and t.closed_at and 
                          (t.closed_at - t.opened_at).total_seconds() / 60 < 15]
            if quick_trades:
                quick_wins = [t for t in quick_trades if t.pnl_pct > 0]
                quick_win_rate = (len(quick_wins) / len(quick_trades)) * 100
                quick_avg_pnl = sum(t.pnl_pct for t in quick_trades) / len(quick_trades)
                print(f"  Quick trades (<15min): {len(quick_trades)} trades, {quick_win_rate:.1f}% win, {quick_avg_pnl:.3f}% avg")
        
    except Exception as e:
        print(f"❌ Error analyzing trades: {e}")
    finally:
        session.close()


def analyze_current_positions():
    """Analyze current open positions."""
    session = get_session()
    
    try:
        cfg = get_settings()
        
        positions = session.query(Position).filter(
            and_(
                Position.mode == cfg.MODE,
                Position.state == "OPEN"
            )
        ).all()
        
        print(f"\n💼 CURRENT POSITIONS ({len(positions)} open)")
        print("=" * 60)
        
        if not positions:
            print("No open positions")
            return
        
        total_pnl_pct = 0
        for pos in positions:
            print(f"  {pos.symbol:15} {pos.side:5} {pos.size:10.4f} @ {pos.entry_price:10.4f}")
            print(f"    Entry: {pos.opened_at}")
            if pos.unrealized_pnl_pct:
                total_pnl_pct += pos.unrealized_pnl_pct
                print(f"    PnL: {pos.unrealized_pnl_pct:.3f}%")
        
        print(f"\nTotal unrealized PnL: {total_pnl_pct:.3f}%")
        
    except Exception as e:
        print(f"❌ Error analyzing positions: {e}")
    finally:
        session.close()


def suggest_improvements():
    """Suggest parameter improvements based on analysis."""
    print(f"\n🔧 SUGGESTED IMPROVEMENTS")
    print("=" * 60)
    
    cfg = get_settings()
    
    print(f"\n📊 Current Parameters:")
    print(f"  SL_PCT: {cfg.SL_PCT} ({cfg.SL_PCT*100:.1f}%)")
    print(f"  TP_PCT: {cfg.TP_PCT} ({cfg.TP_PCT*100:.1f}%)")
    print(f"  SIGNAL_LONG_THRESHOLD: {cfg.SIGNAL_LONG_THRESHOLD}")
    print(f"  SIGNAL_SHORT_THRESHOLD: {cfg.SIGNAL_SHORT_THRESHOLD}")
    print(f"  ATR_TRAILING_MULTIPLIER: {cfg.ATR_TRAILING_MULTIPLIER}")
    
    print(f"\n💡 Recommended Adjustments:")
    print(f"  1. WIDEN TP/SL distances:")
    print(f"     SL_PCT: {cfg.SL_PCT} → 0.025 (2.5%)")
    print(f"     TP_PCT: {cfg.TP_PCT} → 0.04 (4.0%)")
    print(f"     ATR_TRAILING_MULTIPLIER: {cfg.ATR_TRAILING_MULTIPLIER} → 2.0")
    
    print(f"  2. REDUCE LONG BIAS:")
    print(f"     SIGNAL_LONG_THRESHOLD: {cfg.SIGNAL_LONG_THRESHOLD} → 0.70 (more selective)")
    print(f"     SIGNAL_SHORT_THRESHOLD: {cfg.SIGNAL_SHORT_THRESHOLD} → 0.30 (less restrictive)")
    
    print(f"  3. IMPROVE VOLATILITY FILTERS:")
    print(f"     MIN_VOLATILITY_PCT: {cfg.MIN_VOLATILITY_PCT} → 0.01 (1%)")
    print(f"     MAX_VOLATILITY_PCT: {cfg.MAX_VOLATILITY_PCT} → 0.06 (6%)")
    
    print(f"\n🎯 Signal Quality Improvements:")
    print(f"  4. Add SHORT signal boosting in bearish conditions")
    print(f"  5. Implement market regime detection")
    print(f"  6. Use true 5m candle data instead of 1m simulation")
    print(f"  7. Add momentum divergence detection")
    
    print(f"\n⚡ Risk Management Improvements:")
    print(f"  8. Dynamic TP based on volatility")
    print(f"  9. Time-based exits for stalled positions")
    print(f"  10. Partial profit taking on ATR trailing")


if __name__ == "__main__":
    print("🔍 CRYPTO AI SIGNAL QUALITY ANALYSIS")
    print("=" * 60)
    print(f"Analysis time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    
    analyze_recent_signals()
    analyze_trade_performance()
    analyze_current_positions()
    suggest_improvements()
    
    print(f"\n✅ Analysis completed at {datetime.utcnow().strftime('%H:%M:%S')} UTC")