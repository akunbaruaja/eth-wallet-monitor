#!/usr/bin/env python3
"""
Ethereum wallet transaction monitor.
Polls Etherscan API for new transactions on watched addresses.
"""

import os
import sys
import json
import time
import csv
import argparse
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv
from colorama import init, Fore, Style

init(autoreset=True)
load_dotenv()

ETHERSCAN_API = "https://api.etherscan.io/api"
DEFAULT_POLL_INTERVAL = 30
DEFAULT_MIN_VALUE = 0.0


class WalletMonitor:
    """Monitor Ethereum wallet transactions."""

    def __init__(self, api_key, poll_interval=DEFAULT_POLL_INTERVAL,
                 min_value_eth=DEFAULT_MIN_VALUE):
        self.api_key = api_key
        self.poll_interval = poll_interval
        self.min_value_eth = min_value_eth
        self.seen_tx_hashes = set()
        self.running = False

    def get_transactions(self, address, start_block=0):
        """Fetch latest transactions for an address."""
        params = {
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": start_block,
            "endblock": 99999999,
            "sort": "desc",
            "apikey": self.api_key,
        }
        try:
            resp = requests.get(ETHERSCAN_API, params=params, timeout=10)
            data = resp.json()
            if data.get("status") == "1":
                return data.get("result", [])
            return []
        except requests.RequestException as e:
            print(f"{Fore.RED}API error: {e}")
            return []

    def get_balance(self, address):
        """Get ETH balance for an address."""
        params = {
            "module": "account",
            "action": "balance",
            "address": address,
            "tag": "latest",
            "apikey": self.api_key,
        }
        try:
            resp = requests.get(ETHERSCAN_API, params=params, timeout=10)
            data = resp.json()
            if data.get("status") == "1":
                return int(data["result"]) / 10**18
            return 0.0
        except requests.RequestException:
            return 0.0

    def format_tx(self, tx):
        """Format a transaction for display."""
        value_eth = int(tx.get("value", 0)) / 10**18
        direction = "IN " if tx.get("to", "").lower() == tx.get("to", "").lower() else "OUT"
        ts = datetime.fromtimestamp(int(tx.get("timeStamp", 0)))

        if value_eth >= 1.0:
            color = Fore.GREEN
        elif value_eth >= 0.1:
            color = Fore.YELLOW
        else:
            color = Fore.WHITE

        return (
            f"{color}[{ts.strftime('%Y-%m-%d %H:%M:%S')}] "
            f"{direction} {value_eth:.6f} ETH | "
            f"From: {tx.get('from', '?')[:10]}... "
            f"To: {tx.get('to', '?')[:10]}... | "
            f"Tx: {tx.get('hash', '?')[:16]}..."
        )

    def watch(self, address, label=None):
        """Monitor a single address for new transactions."""
        display_name = label or f"{address[:10]}..."
        balance = self.get_balance(address)
        print(f"\n{Fore.CYAN}Watching: {display_name}")
        print(f"{Fore.CYAN}Balance: {balance:.6f} ETH")
        print(f"{Fore.CYAN}Poll interval: {self.poll_interval}s")
        print(f"{Fore.CYAN}Min value: {self.min_value_eth} ETH")
        print("-" * 60)

        # Seed seen hashes with current transactions
        txs = self.get_transactions(address)
        for tx in txs[:10]:
            self.seen_tx_hashes.add(tx.get("hash", ""))

        self.running = True
        while self.running:
            try:
                new_txs = self.get_transactions(address)
                for tx in new_txs:
                    tx_hash = tx.get("hash", "")
                    if tx_hash in self.seen_tx_hashes:
                        continue

                    value_eth = int(tx.get("value", 0)) / 10**18
                    if value_eth < self.min_value_eth:
                        continue

                    self.seen_tx_hashes.add(tx_hash)
                    print(self.format_tx(tx))

                time.sleep(self.poll_interval)

            except KeyboardInterrupt:
                print(f"\n{Fore.YELLOW}Stopped monitoring {display_name}")
                self.running = False
                break


def load_config(config_path):
    """Load wallet configuration from JSON file."""
    with open(config_path) as f:
        return json.load(f)


def export_history(monitor, address, output_path):
    """Export transaction history to CSV."""
    txs = monitor.get_transactions(address)
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "hash", "from", "to", "value_eth", "gas_used", "status"])
        for tx in txs:
            writer.writerow([
                datetime.fromtimestamp(int(tx.get("timeStamp", 0))).isoformat(),
                tx.get("hash", ""),
                tx.get("from", ""),
                tx.get("to", ""),
                int(tx.get("value", 0)) / 10**18,
                tx.get("gasUsed", ""),
                "success" if tx.get("txreceipt_status") == "1" else "failed",
            ])
    print(f"{Fore.GREEN}Exported {len(txs)} transactions to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Monitor Ethereum wallet transactions")
    parser.add_argument("--wallet", help="Single wallet address to monitor")
    parser.add_argument("--config", help="Path to wallets.json config file")
    parser.add_argument("--interval", type=int, default=DEFAULT_POLL_INTERVAL,
                        help="Poll interval in seconds (default: 30)")
    parser.add_argument("--min-value", type=float, default=0.0,
                        help="Minimum ETH value to display (default: 0)")
    parser.add_argument("--export", help="Export history to CSV file")
    args = parser.parse_args()

    api_key = os.getenv("ETHERSCAN_API_KEY")
    if not api_key:
        print(f"{Fore.RED}Error: ETHERSCAN_API_KEY not set in .env")
        sys.exit(1)

    monitor = WalletMonitor(api_key, args.interval, args.min_value)

    if args.export:
        if not args.wallet:
            print(f"{Fore.RED}Error: --wallet required with --export")
            sys.exit(1)
        export_history(monitor, args.wallet, args.export)
        return

    if args.wallet:
        monitor.watch(args.wallet)
    elif args.config:
        config = load_config(args.config)
        if len(config.get("wallets", [])) == 1:
            w = config["wallets"][0]
            monitor.watch(w["address"], w.get("label"))
        else:
            print(f"{Fore.YELLOW}Multi-watch mode: {len(config['wallets'])} wallets")
            for w in config["wallets"]:
                print(f"  - {w.get('label', w['address'][:10])}")
            # For simplicity, watch the first one (multi-threading can be added)
            w = config["wallets"][0]
            monitor.watch(w["address"], w.get("label"))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
