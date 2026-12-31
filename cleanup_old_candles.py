#!/usr/bin/env python3
"""
Cleanup old candle data to save disk space.

This script removes candles older than a specified number of days,
keeping only recent data needed for trading analysis.
"""

import sys
from datetime import datetime, timedelta

from sqlalchemy import and_, func

from crypto_ai.config import get_settings
from crypto_ai.db import get_session
from crypto_ai.db.models import Candle
from crypto_ai.logging_conf import get_logger

logger = get_logger(__name__)


def cleanup_old_candles(days_to_keep: int = 30, dry_run: bool = False) -> dict:
    """
    Delete candles older than specified days.
    
    Args:
        days_to_keep: Number of days to keep (default: 30)
        dry_run: If True, only count what would be deleted without deleting
        
    Returns:
        Dictionary with cleanup statistics
    """
    session = get_session()
    cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
    
    try:
        # Count candles to be deleted
        count_query = session.query(func.count(Candle.id)).filter(
            Candle.ts < cutoff_date
        )
        total_to_delete = count_query.scalar()
        
        if total_to_delete == 0:
            total_count = session.query(func.count(Candle.id)).scalar()
            logger.info(f"✅ No candles older than {days_to_keep} days found")
            return {
                "deleted": 0,
                "would_delete": 0,
                "total_before": total_count,
                "total_after": total_count,
                "cutoff_date": cutoff_date.isoformat(),
                "dry_run": dry_run,
            }
        
        # Get total count before deletion
        total_before = session.query(func.count(Candle.id)).scalar()
        
        if dry_run:
            logger.info(
                f"🔍 DRY RUN: Would delete {total_to_delete:,} candles "
                f"older than {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}"
            )
            logger.info(f"📊 Total candles: {total_before:,}")
            logger.info(f"📊 Would remain: {total_before - total_to_delete:,}")
            
            return {
                "deleted": 0,
                "would_delete": total_to_delete,
                "total_before": total_before,
                "total_after": total_before - total_to_delete,
                "cutoff_date": cutoff_date.isoformat(),
                "dry_run": True,
            }
        
        # Delete in batches to avoid locking the table too long
        batch_size = 10000
        total_deleted = 0
        
        logger.info(f"🗑️  Starting deletion of {total_to_delete:,} candles...")
        
        while True:
            # Get batch of IDs to delete (can't use limit with delete)
            ids_to_delete = (
                session.query(Candle.id)
                .filter(Candle.ts < cutoff_date)
                .limit(batch_size)
                .all()
            )
            
            if not ids_to_delete:
                break
            
            # Delete by IDs
            id_list = [row[0] for row in ids_to_delete]
            deleted = (
                session.query(Candle)
                .filter(Candle.id.in_(id_list))
                .delete(synchronize_session=False)
            )
            
            session.commit()
            total_deleted += deleted
            
            logger.info(f"   Deleted {total_deleted:,} / {total_to_delete:,} candles...")
        
        # Get final count
        total_after = session.query(func.count(Candle.id)).scalar()
        
        logger.info(
            f"✅ Cleanup completed: Deleted {total_deleted:,} candles "
            f"older than {cutoff_date.strftime('%Y-%m-%d')}"
        )
        logger.info(f"📊 Total candles: {total_before:,} → {total_after:,}")
        
        return {
            "deleted": total_deleted,
            "total_before": total_before,
            "total_after": total_after,
            "cutoff_date": cutoff_date.isoformat(),
            "dry_run": False,
        }
        
    except Exception as e:
        session.rollback()
        logger.error(f"❌ Failed to cleanup candles: {e}", exc_info=True)
        raise
    finally:
        session.close()


def get_candle_stats() -> dict:
    """Get statistics about candle data storage."""
    session = get_session()
    
    try:
        # Total candles
        total = session.query(func.count(Candle.id)).scalar()
        
        # Oldest candle
        oldest = session.query(func.min(Candle.ts)).scalar()
        
        # Newest candle
        newest = session.query(func.max(Candle.ts)).scalar()
        
        # Count by interval
        by_interval = {}
        for interval in ["1m", "5m", "15m", "1h", "4h", "1d"]:
            count = (
                session.query(func.count(Candle.id))
                .filter(Candle.interval == interval)
                .scalar()
            )
            if count > 0:
                by_interval[interval] = count
        
        # Unique symbols
        unique_symbols = (
            session.query(func.count(func.distinct(Candle.symbol))).scalar()
        )
        
        return {
            "total_candles": total,
            "oldest_candle": oldest.isoformat() if oldest else None,
            "newest_candle": newest.isoformat() if newest else None,
            "by_interval": by_interval,
            "unique_symbols": unique_symbols,
        }
        
    finally:
        session.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Cleanup old candle data to save disk space"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of days to keep (default: 30)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show candle statistics only",
    )
    
    args = parser.parse_args()
    
    if args.stats:
        print("\n📊 Candle Data Statistics")
        print("=" * 60)
        stats = get_candle_stats()
        print(f"Total candles: {stats['total_candles']:,}")
        print(f"Unique symbols: {stats['unique_symbols']}")
        print(f"Oldest candle: {stats['oldest_candle']}")
        print(f"Newest candle: {stats['newest_candle']}")
        print("\nBy interval:")
        for interval, count in stats["by_interval"].items():
            print(f"  {interval:>5}: {count:,} candles")
        print("=" * 60)
        sys.exit(0)
    
    print(f"\n🗑️  Candle Data Cleanup")
    print("=" * 60)
    print(f"Keep last: {args.days} days")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE DELETION'}")
    print("=" * 60)
    
    if not args.dry_run:
        # Check if running in non-interactive mode (cron)
        if not sys.stdin.isatty():
            print("\n⚠️  Running in non-interactive mode (auto-confirmed)")
        else:
            confirm = input("\n⚠️  This will permanently delete old candles. Continue? (yes/no): ")
            if confirm.lower() != "yes":
                print("❌ Cancelled")
                sys.exit(1)
    
    result = cleanup_old_candles(days_to_keep=args.days, dry_run=args.dry_run)
    
    print("\n📋 Results:")
    print("=" * 60)
    if result["dry_run"]:
        print(f"Would delete: {result['would_delete']:,} candles")
        print(f"Total before: {result['total_before']:,}")
        print(f"Would remain: {result['total_after']:,}")
    else:
        print(f"Deleted: {result['deleted']:,} candles")
        print(f"Total before: {result['total_before']:,}")
        print(f"Total after: {result['total_after']:,}")
    print(f"Cutoff date: {result['cutoff_date']}")
    print("=" * 60)
    print("\n✅ Done!")
