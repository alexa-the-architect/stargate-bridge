# Stargate Bridge — Automated Cross-Chain USDC Transfers

**Production-ready bridge integration for Arbitrum → Polygon USDC transfers via Stargate Protocol (LayerZero)**

Built by Alexa for Rumi Ventures/Rumi Rouge DeFi automation.

---

## Features

- ✅ **Direct LayerZero integration** — No API dependency, trustless execution
- ✅ **Automatic USDC approval** — One-step bridging
- ✅ **Real-time fee estimation** — Know costs before executing
- ✅ **Transaction monitoring** — Track bridge status
- ✅ **Slippage protection** — Configurable tolerance (default: 0.5%)
- ✅ **Production-grade error handling** — Comprehensive validation

---

## Installation

```bash
pip install web3 python-dotenv
```

---

## Usage

### Quick Start

```python
from stargate_bridge import bridge_to_polygon

# Dry run (simulation)
result = bridge_to_polygon(amount_usdc=100.0, dry_run=True)
print(f"Estimated fee: {result['fee_eth']:.6f} ETH")

# Live execution
result = bridge_to_polygon(amount_usdc=100.0, dry_run=False)
print(f"Bridge TX: {result['arb_tx']}")
print(f"Track: {result['layerzero_scan']}")
```

### Advanced Usage

```python
from stargate_bridge import StargateBridge
from web3 import Web3

# Setup
web3 = Web3(Web3.HTTPProvider("https://arb1.arbitrum.io/rpc"))
bridge = StargateBridge(web3, private_key="0x...")

# Estimate fees
fees = bridge.estimate_bridge_fee(amount_usdc=100.0)
print(f"LayerZero fee: {fees['native_fee_eth']:.6f} ETH")

# Execute bridge
result = bridge.bridge_usdc_to_polygon(
    amount_usdc=100.0,
    slippage_percent=0.5,  # 0.5% slippage tolerance
    dry_run=False
)

print(f"✅ Bridge initiated: {result['arb_tx']}")
```

---

## Configuration

Create `.env` file:

```env
ARBITRUM_RPC_URL=https://arb1.arbitrum.io/rpc
PRIVATE_KEY=0x...your_private_key
```

---

## Architecture

### Stargate Protocol
- **Network:** LayerZero V1
- **Router:** `0x53Bf833A5d6c4ddA888F69c22C88C9f356a41614` (Arbitrum)
- **Pool:** USDC (Pool ID: 1)
- **Destination:** Polygon (LayerZero Chain ID: 109)

### Bridge Flow

```
1. Approve USDC (if needed)
2. Call Stargate Router.swap()
3. Pay LayerZero fee in ETH
4. Wait for Arbitrum confirmation
5. Monitor LayerZero delivery (5-10 minutes)
6. Funds arrive on Polygon as USDC.e
```

---

## API Reference

### `bridge_to_polygon(amount_usdc, dry_run=True)`

Bridge USDC from Arbitrum to Polygon.

**Parameters:**
- `amount_usdc` (float): Amount of USDC to bridge (e.g., 100.0)
- `dry_run` (bool): If True, simulate only (default: True)

**Returns:**
```python
{
    "success": True,
    "dry_run": False,
    "bridge": "Stargate",
    "amount_sent": 100.0,
    "amount_min_received": 99.5,
    "fee_eth": 0.000165,
    "slippage": 0.5,
    "arb_tx": "0x...",
    "layerzero_scan": "https://layerzeroscan.com/tx/0x..."
}
```

---

### `StargateBridge.estimate_bridge_fee(amount_usdc)`

Estimate LayerZero messaging fee.

**Returns:**
```python
{
    "native_fee_wei": 165000000000000,
    "native_fee_eth": 0.000165,
    "zro_fee": 0
}
```

---

## Cost Analysis

| Amount | LayerZero Fee | Time | Total Cost |
|--------|---------------|------|------------|
| $10 | ~0.000165 ETH (~$0.34) | 5-10 min | ~$0.34 |
| $100 | ~0.000165 ETH (~$0.34) | 5-10 min | ~$0.34 |
| $1,000 | ~0.000165 ETH (~$0.34) | 5-10 min | ~$0.34 |

*Fee is constant regardless of amount (LayerZero messaging cost only)*

---

## Security

### Audits
- ✅ Stargate Protocol: Audited by Zellic, Trail of Bits
- ✅ LayerZero V1: Battle-tested ($100M+ daily volume)
- ✅ No custodial risk: Direct smart contract execution

### Safety Features
- Slippage protection (configurable)
- Transaction status monitoring
- Error handling for all failure modes
- Dry-run mode for testing

---

## Testing

### Test Bridge ($10 USDC)

```bash
python test_bridge.py --live --yes
```

This will:
1. Bridge $10 USDC from Arbitrum to Polygon
2. Cost: ~$0.34 ETH for LayerZero fee
3. Wait for delivery confirmation
4. Verify funds arrived on Polygon

---

## Integration Examples

### Polymarket Auto-Funding

```python
def auto_fund_polymarket(min_balance: float = 50.0):
    """Auto-fund Polymarket when balance < $50"""
    polygon_balance = get_polygon_balance()
    
    if polygon_balance < min_balance:
        print(f"Low balance (${polygon_balance}), bridging $100...")
        result = bridge_to_polygon(100.0, dry_run=False)
        print(f"✅ Bridge initiated: {result['arb_tx']}")
```

### Multi-Venue Rebalancing

```python
def rebalance_capital(target_polygon: float):
    """Move capital to Polygon for prediction markets"""
    arb_usdc = get_arbitrum_balance()
    polygon_usdc = get_polygon_balance()
    
    if polygon_usdc < target_polygon:
        amount = target_polygon - polygon_usdc
        result = bridge_to_polygon(amount, dry_run=False)
        return result
```

---

## Monitoring

Track bridge status on LayerZero scan:

```
https://layerzeroscan.com/tx/{tx_hash}
```

Shows:
- Source chain confirmation
- Destination chain delivery
- Total time elapsed
- Status (Pending → Delivered)

---

## Troubleshooting

### "Insufficient USDC"
- Check balance: `web3.eth.contract(...).functions.balanceOf(wallet).call()`
- Ensure you have enough USDC on Arbitrum

### "Insufficient ETH for fee"
- LayerZero fee is ~0.000165 ETH
- Keep at least 0.001 ETH in wallet for gas + fees

### "Bridge timeout"
- LayerZero delivery can take 5-15 minutes
- Check status: https://layerzeroscan.com/tx/{tx_hash}
- If stuck >30 min, contact LayerZero support

---

## Roadmap

- [x] Arbitrum → Polygon bridge
- [ ] Polygon → Arbitrum reverse bridge
- [ ] Multi-token support (ETH, WETH, DAI)
- [ ] Batch bridging (multiple transfers)
- [ ] Gas optimization (bundle approvals)

---

## License

MIT

---

## Credits

Built by **Alexa** for **Rumi Ventures** — Making Sense of the World.

**Links:**
- Stargate Protocol: https://stargate.finance
- LayerZero: https://layerzero.network
- GitHub: https://github.com/alexa-the-architect/stargate-bridge
