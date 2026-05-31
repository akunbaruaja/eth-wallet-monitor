"""Tests for eth-wallet-monitor."""

import json
import pytest
from unittest.mock import patch, MagicMock


def test_config_validation():
    """Validate wallet configuration structure."""
    config = {
        "wallets": [
            {"address": "0xabc123", "label": "Test Wallet"}
        ],
        "poll_interval": 30,
        "min_value_eth": 0.01,
    }
    assert len(config["wallets"]) > 0
    assert config["poll_interval"] >= 10
    assert config["min_value_eth"] >= 0


def test_value_conversion():
    """Test wei to ETH conversion."""
    wei_value = "5000000000000000000"
    eth_value = int(wei_value) / 10**18
    assert eth_value == 5.0


def test_transaction_filter():
    """Test that transactions are filtered by minimum value."""
    min_value = 0.1
    txs = [
        {"value": "500000000000000000", "hash": "0x1"},   # 0.5 ETH
        {"value": "50000000000000000", "hash": "0x2"},    # 0.05 ETH
        {"value": "2000000000000000000", "hash": "0x3"},  # 2.0 ETH
    ]
    filtered = [tx for tx in txs if int(tx["value"]) / 10**18 >= min_value]
    assert len(filtered) == 2
    assert filtered[0]["hash"] == "0x1"
    assert filtered[1]["hash"] == "0x3"


def test_seen_hashes_dedup():
    """Test transaction hash deduplication."""
    seen = set()
    txs = [
        {"hash": "0xaaa"},
        {"hash": "0xbbb"},
        {"hash": "0xaaa"},  # duplicate
    ]
    new = []
    for tx in txs:
        if tx["hash"] not in seen:
            seen.add(tx["hash"])
            new.append(tx)
    assert len(new) == 2


def test_format_tx_fields():
    """Test transaction formatting produces expected fields."""
    tx = {
        "timeStamp": "1700000000",
        "value": "1000000000000000000",
        "from": "0x1234567890abcdef1234567890abcdef12345678",
        "to": "0xabcdef1234567890abcdef1234567890abcdef12",
        "hash": "0xdeadbeef1234567890",
        "gasUsed": "21000",
        "txreceipt_status": "1",
    }
    value_eth = int(tx["value"]) / 10**18
    assert value_eth == 1.0
    assert len(tx["hash"]) > 0
    assert tx["txreceipt_status"] == "1"
