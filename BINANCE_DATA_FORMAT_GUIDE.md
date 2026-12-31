# Binance Futures API Data Format Guide

## Critical: All Binance API Parameters Must Be Strings

Binance Futures API requires **STRING** values for all numeric parameters, NOT float or int.

### Wrong ❌
```python
params = {
    "stopPrice": 0.12345,      # float - WILL FAIL
    "quantity": 100,           # int - WILL FAIL
    "price": round(123.45, 2)  # Can return int if result is whole number - WILL FAIL
}
```

### Correct ✅
```python
params = {
    "stopPrice": "0.12345",  # string
    "quantity": "100.0",      # string
    "price": "123.45"         # string
}
```

## CCXT Exchange Data Types (from Binance)

### 1. Market Info (`exchange.load_markets()`)
```python
{
    'symbol': 'BTC/USDT:USDT',
    'precision': {
        'price': 2,        # int - decimal places for price
        'amount': 3,       # int - decimal places for amount
        'base': 8,
        'quote': 8
    },
    'limits': {
        'amount': {'min': 0.001, 'max': 1000},  # float
        'price': {'min': 0.01, 'max': 1000000}, # float
        'cost': {'min': 5, 'max': None}         # float
    }
}
```

### 2. Balance (`fetch_balance()`)
```python
{
    'USDT': {
        'free': 1234.56,    # float - available balance
        'used': 123.45,     # float - in orders
        'total': 1358.01    # float - free + used
    }
}
```

### 3. Position (`fetch_positions()`)
```python
[{
    'symbol': 'BTC/USDT:USDT',
    'contracts': 0.123,           # float - position size
    'contractSize': 1,            # int
    'side': 'long',               # string: 'long' or 'short'
    'entryPrice': 45000.12,       # float
    'markPrice': 45123.45,        # float
    'liquidationPrice': 40000.0,  # float or None
    'unrealizedPnl': 15.18,       # float
    'percentage': 0.274,          # float - PnL %
    'leverage': 5.0,              # float
    'notional': 5538.9            # float - position value
}]
```

### 4. Order Response (`create_order()`)
```python
{
    'id': '123456789',           # string - order ID
    'symbol': 'BTC/USDT:USDT',
    'type': 'market',            # string
    'side': 'buy',               # string
    'price': 45123.45,           # float or None for market
    'amount': 0.123,             # float - requested amount
    'filled': 0.123,             # float - filled amount
    'remaining': 0.0,            # float
    'average': 45125.12,         # float - average fill price
    'status': 'closed',          # string: 'open', 'closed', 'canceled'
    'timestamp': 1705536000000,  # int - milliseconds
    'fee': {
        'cost': 2.71,            # float
        'currency': 'USDT'       # string
    }
}
```

### 5. OHLCV Candles (`fetch_ohlcv()`)
```python
[
    [
        1705536000000,   # timestamp (int milliseconds)
        45123.45,        # open (float)
        45234.56,        # high (float)
        45000.12,        # low (float)
        45123.45,        # close (float)
        123.456          # volume (float)
    ]
]
```

## Conversion Best Practices

### For Order Parameters (Binance API Direct)
```python
from decimal import Decimal

# Get precision from market info
markets = exchange.load_markets()
market = markets['BTC/USDT:USDT']
price_precision = market['precision']['price']  # int: 2
amount_precision = market['precision']['amount']  # int: 3

# Convert to string with proper precision
price = Decimal("45123.456789")
amount = Decimal("0.123456789")

# Format as string, remove trailing zeros
price_str = f"{float(price):.{price_precision}f}".rstrip('0').rstrip('.')
amount_str = f"{float(amount):.{amount_precision}f}".rstrip('0').rstrip('.')

params = {
    "stopPrice": price_str,   # "45123.46"
    "quantity": amount_str    # "0.123"
}
```

### For Internal Calculations (Python)
```python
from decimal import Decimal

# Use Decimal for precision
balance = Decimal("1234.56")
risk_pct = Decimal("0.02")
position_size = balance * risk_pct  # Decimal("24.6912")

# Convert to float only when passing to CCXT
amount_float = float(position_size)  # 24.6912
```

### For Database Storage (SQLAlchemy)
```python
from decimal import Decimal
from sqlalchemy import Numeric

# Model definition
class Trade(Base):
    price = Column(Numeric(20, 8))  # 20 digits, 8 decimals
    
# Usage
trade.price = Decimal("45123.456789")  # Store as Decimal
price_for_api = float(trade.price)     # Convert to float for API
```

## Common Errors and Solutions

### Error: `'float' object cannot be interpreted as an integer`
**Cause**: Using `round()` which can return int
```python
# Wrong
stopPrice = round(45123.456, 2)  # Can return 45123 (int)

# Correct
stopPrice = f"{45123.456:.2f}"  # Always returns "45123.46" (string)
```

### Error: `-1111 Precision is over the maximum defined`
**Cause**: Too many decimal places
```python
# Wrong
quantity = "0.123456789"  # Too precise

# Correct - respect market precision
precision = market['precision']['amount']  # 3
quantity = f"{0.123456789:.{precision}f}"  # "0.123"
```

### Error: `-1013 Filter failure: LOT_SIZE`
**Cause**: Amount below minimum or not respecting step size
```python
# Check limits
min_amount = market['limits']['amount']['min']  # 0.001
if float(amount_str) < min_amount:
    raise ValueError(f"Amount {amount_str} below minimum {min_amount}")
```

### Error: `-1021 Timestamp for this request is outside of the recvWindow`
**Cause**: Local time not synchronized
```python
# Solution: Sync time with Binance server
exchange.sync_time()  # Custom method to sync with server
```

## Summary: Type Conversion Flow

```
User Input (str/int/float)
    ↓
Decimal (for precision calculations)
    ↓
float (for CCXT create_order, fetch_* methods)
    ↓
string (for Binance API direct params: stopPrice, quantity, etc.)
```

**Key Rule**: When calling Binance Futures API directly (fapiPrivatePostOrder), ALL numeric values MUST be strings.
