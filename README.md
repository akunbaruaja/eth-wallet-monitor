# eth-wallet-monitor

Lightweight Python tool to monitor Ethereum wallet transactions in real-time. Get CLI alerts when new transactions are detected on watched addresses.

## Features

- Real-time monitoring via Etherscan API
- Watch multiple wallet addresses simultaneously
- CLI notifications with transaction details
- Configurable polling intervals
- Transaction filtering by minimum value
- Export transaction history to CSV

## Installation

```bash
git clone https://github.com/akunbaruaja/eth-wallet-monitor.git
cd eth-wallet-monitor
pip install -r requirements.txt
cp .env.example .env
```

## Usage

```bash
# Monitor a single wallet
python monitor.py --wallet 0xYOUR_ADDRESS

# Monitor multiple wallets from config
python monitor.py --config wallets.json

# Custom poll interval (default: 30s)
python monitor.py --wallet 0xADDR --interval 60

# Export history to CSV
python monitor.py --wallet 0xADDR --export tx_history.csv
```

## Configuration

Create a `.env` file:

```env
ETHERSCAN_API_KEY=your_api_key_here
POLL_INTERVAL=30
MIN_VALUE_ETH=0.01
```

## wallets.json format

```json
{
  "wallets": [
    {"address": "0xabc...", "label": "Main Wallet"},
    {"address": "0xdef...", "label": "Cold Storage"}
  ],
  "poll_interval": 30,
  "min_value_eth": 0.01
}
```

## License

MIT
