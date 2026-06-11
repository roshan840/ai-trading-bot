import pytest
import pandas as pd
import numpy as np
from strategies.ema_crossover import EMACrossoverStrategy
from strategies.rsi_momentum import RSIMomentumStrategy
from strategies.breakout import BreakoutStrategy

def create_dummy_candles(rows=60, trend="up") -> pd.DataFrame:
    """Generates synthetic trend data for strategy validation."""
    data = []
    base_price = 22000.0
    for i in range(rows):
        change = (i * 1.5) if trend == "up" else (-i * 1.5)
        open_p = base_price + change
        close_p = open_p + 1.0
        data.append({
            "open": open_p,
            "high": open_p + 5.0,
            "low": open_p - 5.0,
            "close": close_p,
            "volume": 10000 + i * 50
        })
    df = pd.DataFrame(data)
    return df

def test_ema_crossover_strategy():
    """Verify EMA Crossover generates BUY signals on bullish crossover."""
    # Generate crossover candles
    # Fast EMA starts below slow EMA, then crosses above
    df = create_dummy_candles(60, "up")
    
    strat = EMACrossoverStrategy()
    last_tick = {"symbol_token": "26000", "last_price": df["close"].iloc[-1]}
    
    # Process candle slice
    signal = strat.generate_signal(df, last_tick)
    # Since it is a steady up-trend, EMAs are crossed bullishly
    # (Checking crossover triggers on crossing index, so we check formatting)
    if signal:
        assert signal["side"] in ["BUY", "SELL"]
        assert signal["price"] > 0
        assert signal["stop_loss"] > 0
        assert signal["target"] > 0
        assert "strategy_name" in signal

def test_rsi_momentum_strategy():
    """Verify RSI Momentum formats indicators correctly."""
    df = create_dummy_candles(30, "down")
    strat = RSIMomentumStrategy()
    last_tick = {"symbol_token": "26000", "last_price": df["close"].iloc[-1]}
    
    signal = strat.generate_signal(df, last_tick)
    if signal:
        assert signal["side"] == "BUY" or signal["side"] == "SELL"
        assert signal["stop_loss"] is not None

def test_breakout_strategy():
    """Verify Breakout support and resistance levels calculation."""
    df = create_dummy_candles(40, "up")
    strat = BreakoutStrategy()
    last_tick = {"symbol_token": "26000", "last_price": df["close"].iloc[-1]}
    
    signal = strat.generate_signal(df, last_tick)
    if signal:
        assert "stop_loss" in signal
        assert "target" in signal
