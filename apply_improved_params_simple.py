#!/usr/bin/env python3
"""Apply improved risk parameters by updating .env file directly."""

import os
from datetime import datetime

def backup_env_file():
    """Backup current .env file."""
    try:
        if os.path.exists('.env'):
            backup_name = f'.env.backup.{datetime.now().strftime("%Y%m%d_%H%M%S")}'
            with open('.env', 'r') as src, open(backup_name, 'w') as dst:
                dst.write(src.read())
            print(f"✅ Backed up .env to {backup_name}")
        return True
    except Exception as e:
        print(f"❌ Error backing up .env: {e}")
        return False


def update_env_file():
    """Update .env file with improved parameters."""
    
    improved_params = {
        "SL_PCT": "0.025",  # 2.5%
        "TP_PCT": "0.04",   # 4.0% 
        "ATR_TRAILING_MULTIPLIER": "2.0",
        "SIGNAL_LONG_THRESHOLD": "0.70",  # More selective
        "SIGNAL_SHORT_THRESHOLD": "0.30", # Less restrictive
        "MIN_VOLATILITY_PCT": "0.01",     # 1%
        "MAX_VOLATILITY_PCT": "0.06",     # 6%
        "RISK_ATR_MULTIPLIER": "2.5",
        "ATR_TRAILING_TRIGGER_PROFIT_PCT": "0.03",  # 3%
    }
    
    print("🔧 APPLYING IMPROVED RISK PARAMETERS")
    print("=" * 50)
    
    # Read current .env
    env_lines = []
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            env_lines = f.readlines()
    
    # Update parameters
    updated_params = set()
    for i, line in enumerate(env_lines):
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            key = line.split('=')[0]
            if key in improved_params:
                env_lines[i] = f"{key}={improved_params[key]}\n"
                updated_params.add(key)
                print(f"  ✅ Updated {key}={improved_params[key]}")
    
    # Add new parameters
    for key, value in improved_params.items():
        if key not in updated_params:
            env_lines.append(f"{key}={value}\n")
            print(f"  ➕ Added {key}={value}")
    
    # Write updated .env
    try:
        with open('.env', 'w') as f:
            f.writelines(env_lines)
        print(f"\n💾 Updated .env file successfully")
        return True
    except Exception as e:
        print(f"❌ Error writing .env file: {e}")
        return False


def show_improvements():
    """Show expected improvements."""
    print(f"\n🎯 EXPECTED IMPROVEMENTS:")
    print("=" * 50)
    
    print(f"\n1. 📈 Wider TP/SL Ranges:")
    print(f"   • Stop Loss: 0.5% → 2.5% (5x wider)")
    print(f"   • Take Profit: 1.5% → 4.0% (2.7x wider)")
    print(f"   ➜ Should reduce premature exits")
    
    print(f"\n2. ⚖️ Reduced LONG Bias:")
    print(f"   • LONG threshold: dynamic → 0.70 (more selective)")  
    print(f"   • SHORT threshold: dynamic → 0.30 (less restrictive)")
    print(f"   ➜ Should create more balanced signals")
    
    print(f"\n3. 🎲 Better Volatility Filtering:")
    print(f"   • Min volatility: 0.8% → 1.0%")
    print(f"   • Max volatility: 4.5% → 6.0%") 
    print(f"   ➜ Should improve signal quality")
    
    print(f"\n4. 📊 Improved ATR Trailing:")
    print(f"   • ATR multiplier: 0.96 → 2.0")
    print(f"   • Trigger profit: dynamic → 3.0%")
    print(f"   ➜ Should allow better profit capture")
    
    print(f"\n⚠️  NEXT STEPS:")
    print(f"   1. Upload updated .env to VPS")
    print(f"   2. Restart cryptoai service")
    print(f"   3. Monitor performance for 1-2 hours")


if __name__ == "__main__":
    print("🔧 CRYPTO AI RISK PARAMETER IMPROVEMENT")
    print("=" * 50)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Backup and update
    if backup_env_file():
        if update_env_file():
            show_improvements()
        else:
            print("❌ Failed to update .env file")
    else:
        print("❌ Failed to backup .env file")
    
    print(f"\n✅ Process completed at {datetime.now().strftime('%H:%M:%S')}")