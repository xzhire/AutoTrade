"""ATR Trailing Stop Implementation

Add this to crypto_ai/trading/monitor.py at the end of file
"""

async def update_trailing_stop(
    pos: Position,
    mark_price: Decimal,
    atr: Decimal,
    executor,
    client,
    session
) -> None:
    """
    Update ATR trailing stop dengan features:
    - Trigger saat PnL >= 1.5%
    - Protective SL 0.25% saat aktivasi
    - First touch: partial close 50%
    - Re-step setiap +1% profit tambahan
    - Cancel/replace orders setiap update
    """
    cfg = get_settings()
    
    if not cfg.ATR_TRAILING_ENABLED:
        return
    
    # Calculate current PnL
    if pos.side == "LONG":
        pnl_pct = float((mark_price - pos.entry_price) / pos.entry_price)
    else:  # SHORT
        pnl_pct = float((pos.entry_price - mark_price) / pos.entry_price)
    
    # STEP 1: Activate trailing if not active and profit >= trigger
    if not pos.trailing_active and pnl_pct >= cfg.ATR_TRAILING_TRIGGER_PROFIT_PCT:
        logger.info(f"🚀 Activating ATR trailing for {pos.symbol} at {pnl_pct:.2%} profit")
        pos.trailing_active = True
        pos.trailing_base_price = mark_price
        pos.trailing_atr = atr
        pos.last_rearm_price = mark_price
        
        # Set protective SL at 0.25% from entry
        protective_sl = calculate_protective_sl(pos.entry_price, pos.side, cfg.ATR_PROTECTIVE_SL_PCT)
        
        # Cancel old orders and place new protective SL
        await cancel_position_orders(pos, client)
        await place_protective_orders(pos, protective_sl, mark_price, executor, client, session)
        
        session.commit()
        logger.info(f"   Protective SL set at ${protective_sl} (0.25% from entry)")
        return
    
    # STEP 2: Update trailing if active
    if not pos.trailing_active:
        return
    
    # Update base price (highest for LONG, lowest for SHORT)
    if pos.side == "LONG":
        if mark_price > pos.trailing_base_price:
            pos.trailing_base_price = mark_price
    else:  # SHORT
        if mark_price < pos.trailing_base_price:
            pos.trailing_base_price = mark_price
    
    # STEP 3: Check for re-step (+1% profit from last rearm)
    if pos.last_rearm_price:
        if pos.side == "LONG":
            profit_since_rearm = float((mark_price - pos.last_rearm_price) / pos.last_rearm_price)
        else:
            profit_since_rearm = float((pos.last_rearm_price - mark_price) / pos.last_rearm_price)
        
        if profit_since_rearm >= cfg.ATR_RESTEP_PROFIT_PCT:
            logger.info(f"📊 Re-stepping trail for {pos.symbol} (+{profit_since_rearm:.2%} since last rearm)")
            pos.trailing_atr = atr  # Update with fresh ATR
            pos.last_rearm_price = mark_price
            
            # Recalculate and update orders
            new_trail_level = calculate_trail_level(pos.trailing_base_price, pos.side, atr, cfg.ATR_TRAILING_MULTIPLIER)
            await cancel_position_orders(pos, client)
            await place_trailing_orders(pos, new_trail_level, executor, client, session)
            
            session.commit()
            logger.info(f"   New trail level: ${new_trail_level}")
    
    # STEP 4: Check if trail hit
    trail_level = calculate_trail_level(pos.trailing_base_price, pos.side, pos.trailing_atr, cfg.ATR_TRAILING_MULTIPLIER)
    
    trail_hit = False
    if pos.side == "LONG":
        if mark_price <= trail_level:
            trail_hit = True
    else:  # SHORT
        if mark_price >= trail_level:
            trail_hit = True
    
    if trail_hit:
        # First touch: partial close 50%
        if cfg.ATR_TRAILING_FIRST_TOUCH_TP_HALF and not pos.partial_take_done:
            logger.info(f"🎯 ATR trail first touch for {pos.symbol} - taking 50% profit")
            await executor.partial_close(pos, Decimal("0.5"), "ATR_TRAIL_FIRST_TOUCH", session)
            pos.partial_take_done = True
            pos.trailing_base_price = mark_price  # Re-arm from current price
            pos.last_rearm_price = mark_price
            
            # Update orders for remaining 50%
            new_trail_level = calculate_trail_level(mark_price, pos.side, pos.trailing_atr, cfg.ATR_TRAILING_MULTIPLIER)
            await cancel_position_orders(pos, client)
            await place_trailing_orders(pos, new_trail_level, executor, client, session)
            
            session.commit()
            logger.info(f"   Trail re-armed at ${mark_price}, new level: ${new_trail_level}")
        else:
            # Subsequent touch: close remaining
            logger.info(f"🎯 ATR trail hit for {pos.symbol} - closing position")
            await executor.close_position(pos, "TAKE_PROFIT", "ATR_TRAIL_HIT", session)


def calculate_protective_sl(entry_price: Decimal, side: str, sl_pct: float) -> Decimal:
    """Calculate protective SL at specified % from entry"""
    if side == "LONG":
        return entry_price * Decimal(str(1 - sl_pct))
    else:  # SHORT
        return entry_price * Decimal(str(1 + sl_pct))


def calculate_trail_level(base_price: Decimal, side: str, atr: Decimal, multiplier: float) -> Decimal:
    """Calculate trail stop level"""
    trail_distance = atr * Decimal(str(multiplier))
    
    if side == "LONG":
        return base_price - trail_distance
    else:  # SHORT
        return base_price + trail_distance


async def cancel_position_orders(pos: Position, client) -> None:
    """Cancel existing SL/TP orders for position"""
    try:
        if pos.sl_order_id:
            try:
                await client.cancel_order(pos.sl_order_id, pos.symbol)
                logger.debug(f"Cancelled SL order {pos.sl_order_id} for {pos.symbol}")
            except Exception as e:
                if "does not exist" not in str(e).lower():
                    logger.warning(f"Failed to cancel SL order: {e}")
        
        if pos.tp_order_id:
            try:
                await client.cancel_order(pos.tp_order_id, pos.symbol)
                logger.debug(f"Cancelled TP order {pos.tp_order_id} for {pos.symbol}")
            except Exception as e:
                if "does not exist" not in str(e).lower():
                    logger.warning(f"Failed to cancel TP order: {e}")
        
        pos.sl_order_id = None
        pos.tp_order_id = None
    except Exception as e:
        logger.error(f"Error cancelling orders: {e}")


async def place_protective_orders(
    pos: Position,
    sl_price: Decimal,
    current_price: Decimal,
    executor,
    client,
    session
) -> None:
    """Place protective SL order when trailing activates"""
    try:
        pos.sl = sl_price
        pos.tp = None  # Remove TP, trailing handles exit
        session.commit()
        logger.debug(f"Protective SL set at ${sl_price} for {pos.symbol}")
    except Exception as e:
        logger.error(f"Error placing protective orders: {e}")


async def place_trailing_orders(
    pos: Position,
    trail_level: Decimal,
    executor,
    client,
    session
) -> None:
    """Place/update trailing stop orders"""
    try:
        pos.sl = trail_level
        pos.tp = None  # Remove TP, trailing handles exit
        session.commit()
        logger.debug(f"Trailing stop updated to ${trail_level} for {pos.symbol}")
    except Exception as e:
        logger.error(f"Error placing trailing orders: {e}")
