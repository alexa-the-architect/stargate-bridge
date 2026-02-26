"""
Test Socket Protocol bridge integration
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from execution.bridge_stargate import bridge_to_polygon

def test_bridge_dry_run():
    """Test bridge with $10 USDC in dry-run mode"""
    print("=" * 60)
    print("Socket Bridge Test - Dry Run")
    print("=" * 60)
    
    try:
        result = bridge_to_polygon(amount_usdc=10.0, dry_run=True)
        
        print("\n✅ Bridge simulation successful!")
        print(f"   Bridge: {result['bridge']}")
        print(f"   Sent: ${result['amount_sent']:.2f} USDC")
        print(f"   Min receive: ~${result.get('amount_min_received', result.get('amount_received', 0)):.2f} USDC.e")
        print(f"   Bridge fee: {result.get('fee_eth', 0):.6f} ETH")
        slippage = result.get('slippage', 0.5)
        print(f"   Slippage: {slippage}%")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Bridge simulation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_bridge_live(skip_confirm=False):
    """Test bridge with $10 USDC in LIVE mode"""
    print("=" * 60)
    print("Socket Bridge Test - LIVE EXECUTION")
    print("=" * 60)
    
    if not skip_confirm:
        confirm = input("\n⚠️  This will bridge $10 USDC from Arbitrum to Polygon. Continue? (yes/no): ")
        
        if confirm.lower() != "yes":
            print("Cancelled.")
            return False
    
    try:
        result = bridge_to_polygon(amount_usdc=10.0, dry_run=False)
        
        print("\n✅ Bridge initiated!")
        print(f"   Bridge: {result['bridge']}")
        print(f"   Sent: ${result['amount_sent']:.2f} USDC")
        print(f"   Min receive: ${result.get('amount_min_received', 0):.2f} USDC.e")
        print(f"   Bridge fee: {result.get('fee_eth', 0):.6f} ETH")
        print(f"   Arbitrum TX: {result['arb_tx']}")
        if 'layerzero_scan' in result:
            print(f"   Track delivery: {result['layerzero_scan']}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Bridge failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Socket Protocol bridge")
    parser.add_argument("--live", action="store_true", help="Execute live bridge (default: dry-run)")
    parser.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    
    args = parser.parse_args()
    
    if args.live:
        success = test_bridge_live(skip_confirm=args.yes)
    else:
        success = test_bridge_dry_run()
    
    sys.exit(0 if success else 1)
