from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone
from config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Signal(Base):
    __tablename__ = "signals"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    symbol = Column(String, index=True)
    direction = Column(String)          # BUY | SELL | HOLD
    confidence = Column(Float)          # 0-100
    regime = Column(String)             # Bull | Bear | Sideways
    shap_json = Column(Text)            # JSON array of SHAP explanations
    data_hash = Column(String)          # keccak256 for on-chain verification
    on_chain_tx = Column(String, nullable=True)  # Sepolia tx hash


class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True, index=True)
    signal_id = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    symbol = Column(String)
    side = Column(String)               # Buy | Sell
    qty = Column(Float)
    price = Column(Float)
    status = Column(String, default="open")  # open | closed
    pnl = Column(Float, nullable=True)
    reason = Column(Text, nullable=True)


class Position(Base):
    __tablename__ = "positions"
    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, unique=True)
    qty = Column(Float, default=0.0)
    entry_price = Column(Float, default=0.0)
    current_price = Column(Float, default=0.0)
    unrealized_pnl = Column(Float, default=0.0)
    side = Column(String, default="")    # long | short
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
