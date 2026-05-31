"""Configuration management for eth-wallet-monitor."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class WalletConfig:
    """Single wallet watch configuration."""
    address: str
    label: Optional[str] = None
    min_value_eth: float = 0.0
    alert_webhook: Optional[str] = None


@dataclass
class AppConfig:
    """Application configuration."""
    wallets: List[WalletConfig] = field(default_factory=list)
    poll_interval: int = 30
    min_value_eth: float = 0.0
    etherscan_api_key: str = ""
    log_level: str = "INFO"
    export_path: Optional[str] = None

    @classmethod
    def from_json(cls, path: str) -> "AppConfig":
        """Load config from a JSON file."""
        with open(path) as f:
            data = json.load(f)

        wallets = []
        for w in data.get("wallets", []):
            if isinstance(w, str):
                wallets.append(WalletConfig(address=w))
            else:
                wallets.append(WalletConfig(**w))

        return cls(
            wallets=wallets,
            poll_interval=data.get("poll_interval", 30),
            min_value_eth=data.get("min_value_eth", 0.0),
            etherscan_api_key=data.get("etherscan_api_key", ""),
            log_level=data.get("log_level", "INFO"),
            export_path=data.get("export_path"),
        )

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Load config from environment variables."""
        return cls(
            etherscan_api_key=os.getenv("ETHERSCAN_API_KEY", ""),
            poll_interval=int(os.getenv("POLL_INTERVAL", "30")),
            min_value_eth=float(os.getenv("MIN_VALUE_ETH", "0")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )

    def validate(self) -> List[str]:
        """Validate configuration. Returns list of errors."""
        errors = []
        if not self.etherscan_api_key:
            errors.append("ETHERSCAN_API_KEY is required")
        if self.poll_interval < 10:
            errors.append("poll_interval must be >= 10 seconds")
        if not self.wallets:
            errors.append("At least one wallet address is required")
        for w in self.wallets:
            if not w.address.startswith("0x") or len(w.address) != 42:
                errors.append(f"Invalid address: {w.address}")
        return errors
