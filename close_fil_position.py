"""
Emergency script to close FIL position manually using reduceOnly=True
This bypasses the minimum $5 notional requirement for reduce-only orders
"""

import asyncio
from decimal import Decimal
from crypto_ai.config import get_settings
from crypto_ai.exchange import get_exchange_client
from crypto_ai.db import get_session
from crypto_ai.db.models import Position
from sqlalchemy import and_

async def close_fil_manually():
    """Close FIL position using reduceOnly=True to bypass minimum notional"""
    cfg = get_settings()
    client = get_exchange_client()
    session = get_session()
    
    try:
        # Check if FIL position exists on Binance
        print("🔍 Checking for FIL position on Binance...")
        positions = await client.fetch_positions()
        
        fil_pos = None
        for pos in positions:
            if pos['symbol'] == 'FIL/USDT:USDT' and abs(float(pos.get('contracts', 0))) > 0:
                fil_pos = pos
                break
        
        if not fil_pos:
            print("✅ No FIL position found on Binance - already closed!")
            return
        
        contracts = abs(float(fil_pos['contracts']))
        side = 'LONG' if float(fil_pos['contracts']) > 0 else 'SHORT'
        entry_price = float(fil_pos.get('entryPrice', 0))
        mark_price = float(fil_pos.get('markPrice', 0))
        unrealized_pnl = float(fil_pos.get('unrealizedPnl', 0))
        
        print(f"📊 Found FIL position:")
        print(f"   Side: {side}")
        print(f"   Contracts: {contracts}")
        print(f"   Entry: ${entry_price:.4f}")
        print(f"   Mark: ${mark_price:.4f}")
        print(f"   Unrealized PnL: ${unrealized_pnl:.4f}")
        print(f"   Notional: ${contracts * mark_price:.2f}")
        
        # Close with reduceOnly=True (bypasses minimum notional)
        print(f"\n🔨 Closing FIL position with reduceOnly=True...")
        close_side = "sell" if side == "LONG" else "buy"
        
        # Use CCXT exchange directly for create_order with params
        exchange = client._get_exchange()
        
        order = await client._retry_request(
            exchange.create_order,
            'FIL/USDT:USDT',
            'MARKET',
            close_side,
            contracts,
            None,  # price (not needed for market)
            {'reduceOnly': True}
        )
        
        print(f"✅ FIL position closed successfully!")
        print(f"   Order ID: {order.get('id')}")
        print(f"   Filled: {order.get('filled', contracts)} contracts")
        print(f"   Average Price: ${order.get('average', mark_price):.4f}")
        
        # Update database position
        db_pos = session.query(Position).filter(
            and_(
                Position.symbol == "FIL/USDT:USDT",
                Position.mode == cfg.MODE,
                Position.state == "OPEN"
            )
        ).first()
        
        if db_pos:
            print(f"\n💾 Updating database position...")
            db_pos.state = "STOP_LOSS"
            db_pos.closed_at = asyncio.get_event_loop().time()
            session.commit()
            print(f"✅ Database updated - position marked as STOP_LOSS")
        else:
            print(f"⚠️  No database position found for FIL (already synced)")
        
    except Exception as e:
        print(f"❌ Error closing FIL position: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    asyncio.run(close_fil_manually())
