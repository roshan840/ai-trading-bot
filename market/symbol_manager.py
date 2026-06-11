import logging
from typing import Dict, Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import Symbol

logger = logging.getLogger(__name__)

class SymbolManager:
    def __init__(self):
        # In-memory fast cache lookup mapping: token -> Symbol object
        self._cache: Dict[str, Symbol] = {}

    async def load_symbols_cache(self, db: AsyncSession):
        """Loads all symbols from the database into local memory."""
        try:
            stmt = select(Symbol)
            result = await db.execute(stmt)
            db_symbols = result.scalars().all()
            
            self._cache = {s.token: s for s in db_symbols}
            logger.info(f"Loaded {len(self._cache)} symbols into memory cache.")
            
            # Populate default symbols if database is empty (for testing)
            if not self._cache:
                await self._seed_default_symbols(db)
        except Exception as e:
            logger.error(f"Error loading symbols cache: {e}")

    async def get_symbol(self, token: str) -> Optional[Symbol]:
        """Looks up a symbol object by token."""
        return self._cache.get(token)

    async def get_all_tokens(self) -> List[str]:
        """Returns all tokens in memory."""
        return list(self._cache.keys())

    async def _seed_default_symbols(self, db: AsyncSession):
        """Populates popular Indian trading instruments into the database."""
        defaults = [
            Symbol(token="26000", symbol="NIFTY", trading_symbol="Nifty 50", exchange="NSE", lot_size=75, instrument_type="INDEX"),
            Symbol(token="26001", symbol="BANKNIFTY", trading_symbol="Nifty Bank", exchange="NSE", lot_size=15, instrument_type="INDEX"),
            Symbol(token="3045", symbol="SBIN", trading_symbol="SBIN EQ", exchange="NSE", lot_size=1, instrument_type="EQ"),
            Symbol(token="2885", symbol="RELIANCE", trading_symbol="RELIANCE EQ", exchange="NSE", lot_size=1, instrument_type="EQ"),
            Symbol(token="11536", symbol="TCS", trading_symbol="TCS EQ", exchange="NSE", lot_size=1, instrument_type="EQ"),
            # Futures mock mapping
            Symbol(token="FUT_NIFTY", symbol="NIFTY_FUT", trading_symbol="NIFTY Jun Fut", exchange="NFO", lot_size=75, instrument_type="FUTURES"),
            # Options mock mapping
            Symbol(token="OPT_NIFTY_CE", symbol="NIFTY_22500_CE", trading_symbol="NIFTY Jun 22500 CE", exchange="NFO", lot_size=75, instrument_type="OPTIONS", strike=22500.0, option_type="CE")
        ]
        
        for s in defaults:
            db.add(s)
        await db.commit()
        
        # Reload cache
        stmt = select(Symbol)
        result = await db.execute(stmt)
        db_symbols = result.scalars().all()
        self._cache = {s.token: s for s in db_symbols}
        logger.info(f"Seeded and loaded {len(self._cache)} default symbols.")
