"""Check positions and their SL/TP order status."""

import sys
from decimal import Decimal
from sqlalchemy import create_engine, desc, text
from sqlalchemy.orm import sessionmaker

# Database connection
DB_URL = "mysql+pymysql://cryptoai:cryptoai123@localhost:3306/crypto_ai"

try:
    engine = create_engine(DB_URL, echo=False)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Query to check positions
    query = text("""
    SELECT 
        id,
        symbol,
        side,
        state,
        entry_price,
        sl,
        tp,
        sl_order_id,
        tp_order_id,
        opened_at,
        closed_at
    FROM positions
    ORDER BY id DESC
    LIMIT 20
    """)
    
    with engine.connect() as conn:
        result = conn.execute(query)
        rows = result.fetchall()
    
    if not rows:
        print("❌ No positions found in database")
        sys.exit(0)
    
    print(f"\n📊 Recent Positions (Total: {len(rows)})")
    print("=" * 120)
    print(f"{'ID':<5} {'Symbol':<12} {'Side':<6} {'State':<10} {'Entry':<10} {'SL':<10} {'TP':<10} {'SL Order':<12} {'TP Order':<12}")
    print("=" * 120)
    
    positions_without_orders = 0
    
    for row in rows:
        pos_id, symbol, side, state, entry, sl, tp, sl_order, tp_order, opened, closed = row
        
        # Check if SL/TP orders are missing
        missing_orders = []
        if not sl_order:
            missing_orders.append("SL")
            positions_without_orders += 1
        if not tp_order:
            missing_orders.append("TP")
        
        # Format display
        sl_str = f"{sl:.4f}" if sl else "None"
        tp_str = f"{tp:.4f}" if tp else "None"
        sl_order_str = sl_order if sl_order else "❌ MISSING"
        tp_order_str = tp_order if tp_order else "❌ MISSING"
        
        # Color code based on state
        state_icon = "🟢" if state == "OPEN" else "🔴" if state == "STOP_LOSS" else "🟡" if state == "TAKE_PROFIT" else "⚪"
        
        print(f"{pos_id:<5} {symbol:<12} {side:<6} {state_icon} {state:<8} {entry:<10.4f} {sl_str:<10} {tp_str:<10} {sl_order_str:<12} {tp_order_str:<12}")
        
        if missing_orders and state == "OPEN":
            print(f"      ⚠️  WARNING: Missing {', '.join(missing_orders)} order(s) - position not protected!")
    
    print("=" * 120)
    print(f"\n⚠️  Positions without SL/TP orders: {positions_without_orders}")
    
    # Check if there are OPEN positions without orders
    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT COUNT(*) 
            FROM positions 
            WHERE state = 'OPEN' 
            AND (sl_order_id IS NULL OR tp_order_id IS NULL)
        """))
        open_unprotected = result.scalar()
    
    if open_unprotected > 0:
        print(f"🚨 CRITICAL: {open_unprotected} OPEN positions are NOT PROTECTED by exchange orders!")
        print(f"   These positions rely on bot monitoring for SL/TP execution")
        print(f"   Consider manually placing protective orders on Binance")
    else:
        print(f"✅ All OPEN positions are protected by exchange SL/TP orders")
    
    session.close()
    
except Exception as e:
    print(f"❌ Error connecting to database: {e}")
    print(f"   DB_URL: {DB_URL}")
    sys.exit(1)
