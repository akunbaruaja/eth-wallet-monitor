"""Tests for config module."""

import json
import os
import tempfile
import pytest
from config import AppConfig, WalletConfig


class TestAppConfig:
    def test_from_json(self):
        data = {
            "wallets": [
                {"address": "0x" + "a" * 40, "label": "Test"},
                "0x" + "b" * 40,
            ],
            "poll_interval": 60,
            "min_value_eth": 0.5,
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            f.flush()
            config = AppConfig.from_json(f.name)

        assert len(config.wallets) == 2
        assert config.wallets[0].label == "Test"
        assert config.wallets[1].label is None
        assert config.poll_interval == 60
        os.unlink(f.name)

    def test_from_env(self):
        os.environ["ETHERSCAN_API_KEY"] = "test_key"
        os.environ["POLL_INTERVAL"] = "45"
        try:
            config = AppConfig.from_env()
            assert config.etherscan_api_key == "test_key"
            assert config.poll_interval == 45
        finally:
            del os.environ["ETHERSCAN_API_KEY"]
            del os.environ["POLL_INTERVAL"]

    def test_validate_valid(self):
        config = AppConfig(
            wallets=[WalletConfig(address="0x" + "a" * 40)],
            etherscan_api_key="test",
            poll_interval=30,
        )
        errors = config.validate()
        assert len(errors) == 0

    def test_validate_missing_key(self):
        config = AppConfig(
            wallets=[WalletConfig(address="0x" + "a" * 40)],
        )
        errors = config.validate()
        assert any("API_KEY" in e for e in errors)

    def test_validate_invalid_address(self):
        config = AppConfig(
            wallets=[WalletConfig(address="not_an_address")],
            etherscan_api_key="test",
        )
        errors = config.validate()
        assert any("Invalid address" in e for e in errors)
