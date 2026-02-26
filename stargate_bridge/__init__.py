"""
Stargate Bridge Integration (LayerZero-powered)
Direct smart contract bridging for Rumi Rouge

Supports: Arbitrum → Polygon (for Polymarket funding)
Docs: https://stargateprotocol.gitbook.io/stargate
"""

import os
import json
from typing import Dict
from web3 import Web3
from decimal import Decimal

class StargateBridge:
    """Stargate Protocol bridge client for automated cross-chain transfers"""
    
    # Stargate Router addresses
    ARBITRUM_ROUTER = "0x53Bf833A5d6c4ddA888F69c22C88C9f356a41614"
    
    # LayerZero chain IDs (different from standard chain IDs)
    LZ_ARBITRUM = 110
    LZ_POLYGON = 109
    
    # Pool IDs (USDC)
    USDC_POOL_ID = 1
    
    # Token addresses
    USDC_ARBITRUM = "0xaf88d065e77c8cC2239327C5EDb3A432268e5831"
    
    # Stargate Router ABI (minimal for swap function)
    ROUTER_ABI = [
        {
            "inputs": [
                {"internalType": "uint16", "name": "_dstChainId", "type": "uint16"},
                {"internalType": "uint256", "name": "_srcPoolId", "type": "uint256"},
                {"internalType": "uint256", "name": "_dstPoolId", "type": "uint256"},
                {"internalType": "address payable", "name": "_refundAddress", "type": "address"},
                {"internalType": "uint256", "name": "_amountLD", "type": "uint256"},
                {"internalType": "uint256", "name": "_minAmountLD", "type": "uint256"},
                {
                    "components": [
                        {"internalType": "uint256", "name": "dstGasForCall", "type": "uint256"},
                        {"internalType": "uint256", "name": "dstNativeAmount", "type": "uint256"},
                        {"internalType": "bytes", "name": "dstNativeAddr", "type": "bytes"}
                    ],
                    "internalType": "struct IStargateRouter.lzTxObj",
                    "name": "_lzTxParams",
                    "type": "tuple"
                },
                {"internalType": "bytes", "name": "_to", "type": "bytes"},
                {"internalType": "bytes", "name": "_payload", "type": "bytes"}
            ],
            "name": "swap",
            "outputs": [],
            "stateMutability": "payable",
            "type": "function"
        },
        {
            "inputs": [
                {"internalType": "uint16", "name": "_dstChainId", "type": "uint16"},
                {"internalType": "uint8", "name": "_functionType", "type": "uint8"},
                {"internalType": "bytes", "name": "_toAddress", "type": "bytes"},
                {"internalType": "bytes", "name": "_transferAndCallPayload", "type": "bytes"},
                {
                    "components": [
                        {"internalType": "uint256", "name": "dstGasForCall", "type": "uint256"},
                        {"internalType": "uint256", "name": "dstNativeAmount", "type": "uint256"},
                        {"internalType": "bytes", "name": "dstNativeAddr", "type": "bytes"}
                    ],
                    "internalType": "struct IStargateRouter.lzTxObj",
                    "name": "_lzTxParams",
                    "type": "tuple"
                }
            ],
            "name": "quoteLayerZeroFee",
            "outputs": [
                {"internalType": "uint256", "name": "", "type": "uint256"},
                {"internalType": "uint256", "name": "", "type": "uint256"}
            ],
            "stateMutability": "view",
            "type": "function"
        }
    ]
    
    # ERC20 ABI (for approval)
    ERC20_ABI = [
        {
            "constant": False,
            "inputs": [
                {"name": "_spender", "type": "address"},
                {"name": "_value", "type": "uint256"}
            ],
            "name": "approve",
            "outputs": [{"name": "", "type": "bool"}],
            "type": "function"
        },
        {
            "constant": True,
            "inputs": [
                {"name": "_owner", "type": "address"},
                {"name": "_spender", "type": "address"}
            ],
            "name": "allowance",
            "outputs": [{"name": "", "type": "uint256"}],
            "type": "function"
        }
    ]
    
    def __init__(self, web3_arb: Web3, private_key: str):
        """
        Initialize Stargate bridge client
        
        Args:
            web3_arb: Web3 instance connected to Arbitrum
            private_key: Private key for signing transactions
        """
        self.web3 = web3_arb
        self.private_key = private_key
        self.account = self.web3.eth.account.from_key(private_key)
        
        # Initialize contracts
        self.router = self.web3.eth.contract(
            address=Web3.to_checksum_address(self.ARBITRUM_ROUTER),
            abi=self.ROUTER_ABI
        )
        
        self.usdc = self.web3.eth.contract(
            address=Web3.to_checksum_address(self.USDC_ARBITRUM),
            abi=self.ERC20_ABI
        )
    
    def estimate_bridge_fee(self, amount_usdc: float) -> Dict:
        """
        Estimate LayerZero messaging fee for bridge
        
        Args:
            amount_usdc: Amount of USDC to bridge
            
        Returns:
            Dict containing fee estimates
        """
        # LayerZero transaction params (no gas on destination, no native refuel)
        lz_tx_params = (200000, 0, b'')  # dstGasForCall, dstNativeAmount, dstNativeAddr
        
        # Quote fee
        native_fee, zro_fee = self.router.functions.quoteLayerZeroFee(
            self.LZ_POLYGON,  # Destination: Polygon
            1,  # Function type: swap
            self.account.address.encode(),  # Recipient address (bytes)
            b'',  # No payload
            lz_tx_params
        ).call()
        
        # Convert to ETH
        native_fee_eth = native_fee / 1e18
        
        return {
            "native_fee_wei": native_fee,
            "native_fee_eth": native_fee_eth,
            "zro_fee": zro_fee
        }
    
    def bridge_usdc_to_polygon(
        self,
        amount_usdc: float,
        slippage_percent: float = 0.5,
        dry_run: bool = True
    ) -> Dict:
        """
        Bridge USDC from Arbitrum to Polygon via Stargate
        
        Args:
            amount_usdc: Amount of USDC to bridge (e.g., 100.0)
            slippage_percent: Maximum slippage tolerance (default: 0.5%)
            dry_run: If True, simulate only (don't execute)
            
        Returns:
            Dict containing bridge result
        """
        # Convert to USDC decimals (6 decimals)
        amount_raw = int(amount_usdc * 1e6)
        min_amount_raw = int(amount_raw * (1 - slippage_percent / 100))
        
        print(f"🌉 Stargate Bridge: {amount_usdc} USDC (Arbitrum → Polygon)")
        print(f"   Wallet: {self.account.address}")
        
        # Step 1: Estimate fees
        print("   Estimating bridge fees...")
        fees = self.estimate_bridge_fee(amount_usdc)
        print(f"   LayerZero fee: {fees['native_fee_eth']:.6f} ETH")
        
        if dry_run:
            expected_output = amount_usdc * (1 - slippage_percent / 100)
            return {
                "success": True,
                "dry_run": True,
                "bridge": "Stargate",
                "amount_sent": amount_usdc,
                "amount_min_received": expected_output,
                "fee_eth": fees['native_fee_eth'],
                "slippage": slippage_percent
            }
        
        # Step 2: Check and approve USDC
        print("   Checking USDC approval...")
        current_allowance = self.usdc.functions.allowance(
            self.account.address,
            self.ARBITRUM_ROUTER
        ).call()
        
        if current_allowance < amount_raw:
            print(f"   Approving {amount_usdc} USDC...")
            
            approve_tx = self.usdc.functions.approve(
                self.ARBITRUM_ROUTER,
                amount_raw
            ).build_transaction({
                "from": self.account.address,
                "gas": 100000,
                "gasPrice": self.web3.eth.gas_price,
                "nonce": self.web3.eth.get_transaction_count(self.account.address)
            })
            
            signed_approve = self.web3.eth.account.sign_transaction(approve_tx, self.private_key)
            approve_hash = self.web3.eth.send_raw_transaction(signed_approve.rawTransaction)
            
            print(f"   Approval TX: {approve_hash.hex()}")
            self.web3.eth.wait_for_transaction_receipt(approve_hash)
            print("   ✅ Approval confirmed")
        else:
            print("   ✅ Already approved")
        
        # Step 3: Execute bridge
        print("   Executing bridge...")
        
        # LayerZero transaction params
        lz_tx_params = (200000, 0, b'')  # No destination gas refuel
        
        # Build swap transaction
        swap_tx = self.router.functions.swap(
            self.LZ_POLYGON,  # Destination chain
            self.USDC_POOL_ID,  # Source pool (USDC)
            self.USDC_POOL_ID,  # Destination pool (USDC)
            self.account.address,  # Refund address
            amount_raw,  # Amount to bridge
            min_amount_raw,  # Minimum amount (with slippage)
            lz_tx_params,  # LayerZero params
            self.account.address.encode(),  # Recipient (bytes)
            b''  # No payload
        ).build_transaction({
            "from": self.account.address,
            "value": fees['native_fee_wei'],  # LayerZero fee in ETH
            "gas": 500000,
            "gasPrice": self.web3.eth.gas_price,
            "nonce": self.web3.eth.get_transaction_count(self.account.address)
        })
        
        # Sign and send
        signed_swap = self.web3.eth.account.sign_transaction(swap_tx, self.private_key)
        swap_hash = self.web3.eth.send_raw_transaction(signed_swap.rawTransaction)
        swap_hash_hex = swap_hash.hex()
        
        print(f"   Bridge TX: {swap_hash_hex}")
        
        # Wait for confirmation
        print("   Waiting for confirmation...")
        receipt = self.web3.eth.wait_for_transaction_receipt(swap_hash)
        
        if receipt["status"] != 1:
            raise Exception(f"Bridge transaction failed: {swap_hash_hex}")
        
        print(f"   ✅ Bridge initiated on Arbitrum")
        print(f"   ⏳ Waiting for LayerZero delivery (5-10 minutes)...")
        print(f"   Track: https://layerzeroscan.com/tx/{swap_hash_hex}")
        
        return {
            "success": True,
            "dry_run": False,
            "bridge": "Stargate",
            "amount_sent": amount_usdc,
            "amount_min_received": min_amount_raw / 1e6,
            "fee_eth": fees['native_fee_eth'],
            "slippage": slippage_percent,
            "arb_tx": swap_hash_hex,
            "layerzero_scan": f"https://layerzeroscan.com/tx/{swap_hash_hex}"
        }


# Convenience functions for Rumi Rouge integration

def bridge_to_polygon(amount_usdc: float, dry_run: bool = True) -> Dict:
    """
    Bridge USDC from Arbitrum to Polygon for Polymarket
    
    Args:
        amount_usdc: Amount of USDC to bridge
        dry_run: If True, simulate only
        
    Returns:
        Dict containing bridge result
    """
    from dotenv import load_dotenv
    load_dotenv()
    
    # Setup Web3
    arbitrum_rpc = os.getenv("ARBITRUM_RPC_URL", "https://arb1.arbitrum.io/rpc")
    private_key = os.getenv("PRIVATE_KEY")
    
    if not private_key:
        raise ValueError("PRIVATE_KEY not set in .env")
    
    web3 = Web3(Web3.HTTPProvider(arbitrum_rpc))
    
    if not web3.is_connected():
        raise Exception("Failed to connect to Arbitrum RPC")
    
    # Create bridge client
    bridge = StargateBridge(web3, private_key)
    
    # Execute bridge
    return bridge.bridge_usdc_to_polygon(amount_usdc, dry_run)


if __name__ == "__main__":
    # Test bridge with $10 USDC
    result = bridge_to_polygon(10.0, dry_run=True)
    print("\nBridge simulation result:")
    print(result)
