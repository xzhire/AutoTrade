#!/usr/bin/env python3
"""Apply improved risk parameters and reduce signal bias."""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from crypto_ai.config import get_settings
from crypto_ai.db import get_session
from crypto_ai.db.models import Params
from sqlalchemy import desc
from datetime import datetime

def apply_improved_parameters():
    """Apply improved parameters based on analysis."""
    session = get_session()
    
    try:
        cfg = get_settings()
        
        print("🔧 APPLYING IMPROVED PARAMETERS")
        print("=" * 50)
        
        # Current parameters
        print(f"\n📊 Current Parameters:")
        print(f"  SL_PCT: {cfg.SL_PCT} ({cfg.SL_PCT*100:.1f}%)")
        print(f"  TP_PCT: {cfg.TP_PCT} ({cfg.TP_PCT*100:.1f}%)")
        print(f"  SIGNAL_LONG_THRESHOLD: {cfg.SIGNAL_LONG_THRESHOLD}")
        print(f"  SIGNAL_SHORT_THRESHOLD: {cfg.SIGNAL_SHORT_THRESHOLD}")
        print(f"  ATR_TRAILING_MULTIPLIER: {cfg.ATR_TRAILING_MULTIPLIER}")
        
        # Improved parameters
        improved_params = {
            "SL_PCT": 0.025,  # 2.5% - wider stop loss
            "TP_PCT": 0.04,   # 4.0% - wider take profit  
            "ATR_TRAILING_MULTIPLIER": 2.0,  # More room for trailing
            "SIGNAL_LONG_THRESHOLD": 0.70,   # More selective for LONG
            "SIGNAL_SHORT_THRESHOLD": 0.30,  # Less restrictive for SHORT
            "MIN_VOLATILITY_PCT": 0.01,      # 1% minimum volatility
            "MAX_VOLATILITY_PCT": 0.06,      # 6% maximum volatility
            "RISK_ATR_MULTIPLIER": 2.5,      # Wider ATR-based stops
            "ATR_TRAILING_TRIGGER_PROFIT_PCT": 0.03,  # Trigger at 3% profit
        }
        
        print(f"\n✨ Improved Parameters:")
        for key, value in improved_params.items():
            if key.endswith('_PCT'):
                print(f"  {key}: {value} ({value*100:.1f}%)")
            else:
                print(f"  {key}: {value}")
        
        # Store in database
        param_record = Params(
            mode=cfg.MODE,
            timestamp=datetime.utcnow(),
            param_name="improved_risk_management",
            param_value=str(improved_params),
            reason="Applied improved risk parameters: wider TP/SL, reduced LONG bias, better volatility filters",
            win_rate_1h=0.0,  # Will be updated by optimizer
            win_rate_24h=0.0,
            avg_rr=0.0
        )
        
        session.add(param_record)
        session.commit()
        
        print(f"\n💾 Parameters saved to database")
        print(f"📝 Reason: Improved risk management and bias reduction")
        
        print(f"\n🎯 Expected Improvements:")
        print(f"  1. Fewer premature stop-outs (wider SL: 2.5%)")
        print(f"  2. Better profit capture (wider TP: 4.0%)")
        print(f"  3. Balanced LONG/SHORT signals")
        print(f"  4. Better volatility filtering")
        print(f"  5. More room for ATR trailing stops")
        
        print(f"\n⚠️  Note: These parameters need to be applied to .env file:")
        print(f"  Update your .env file with these values and restart the system")
        
        return improved_params
        
    except Exception as e:
        print(f"❌ Error applying parameters: {e}")
        return None
    finally:
        session.close()


def generate_env_updates():
    """Generate .env file updates."""
    improved_params = {
        "SL_PCT": "0.025",
        "TP_PCT": "0.04", 
        "ATR_TRAILING_MULTIPLIER": "2.0",
        "SIGNAL_LONG_THRESHOLD": "0.70",
        "SIGNAL_SHORT_THRESHOLD": "0.30",
        "MIN_VOLATILITY_PCT": "0.01",
        "MAX_VOLATILITY_PCT": "0.06",
        "RISK_ATR_MULTIPLIER": "2.5",
        "ATR_TRAILING_TRIGGER_PROFIT_PCT": "0.03",
    }
    
    print(f"\n📄 .ENV FILE UPDATES:")
    print("=" * 50)
    print("# Add or update these lines in your .env file:")
    print()
    
    for key, value in improved_params.items():
        print(f"{key}={value}")
    
    print()
    print("# Then restart the trading system:")
    print("# systemctl restart cryptoai")


if __name__ == "__main__":
    print("🔧 CRYPTO AI PARAMETER IMPROVEMENT")
    print("=" * 50)
    print(f"Improvement time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    
    apply_improved_parameters()
    generate_env_updates()
    
    print(f"\n✅ Parameter improvement completed at {datetime.utcnow().strftime('%H:%M:%S')} UTC")