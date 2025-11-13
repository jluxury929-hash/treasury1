# Ultra Engine Treasury Backend - Python/FastAPI
# Complete production-ready backend for ETH transfers

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from web3 import Web3
from eth_account import Account
import os

app = FastAPI(title="Ultra Engine Treasury", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔑 YOUR PRODUCTION TREASURY CONFIGURATION
TREASURY_KEY = os.getenv('TREASURY_PRIVATE_KEY', '0xabb69dff9516c0a2c53d4fc849a3fbbac280ab7f52490fd29a168b5e3292c45f')
INFURA_KEY = os.getenv('INFURA_API_KEY', 'da4d2c950f0c42f3a69e344fb954a84f')
NETWORK = 'mainnet'

# Initialize Web3 - Ethereum Mainnet
if INFURA_KEY:
    rpc_url = f"https://mainnet.infura.io/v3/{INFURA_KEY}"
else:
    rpc_url = "https://eth-mainnet.public.blastapi.io"

web3 = Web3(Web3.HTTPProvider(rpc_url))
treasury = Account.from_key(TREASURY_KEY)

print(f"Treasury Address: {treasury.address}")
print(f"Expected: 0xAAd7C3F75CaAE09Be1D025061EC0f772D3055dD2")

class TransferRequest(BaseModel):
    recipientAddress: str
    amountETH: float
    network: str = "mainnet"

@app.get("/")
async def health():
    balance = web3.eth.get_balance(treasury.address)
    balance_eth = float(web3.from_wei(balance, 'ether'))
    balance_usd = balance_eth * 3450
    
    return {
        "status": "online",
        "service": "Ultra Treasury",
        "web3_ready": web3.is_connected(),
        "treasury_address": treasury.address,
        "treasury_eth_balance": balance_eth,
        "treasury_usd_balance": balance_usd,
        "network": "Ethereum Mainnet",
        "chain_id": web3.eth.chain_id,
        "demo_mode": False
    }

@app.post("/api/transfer/eth")
async def transfer_eth(req: TransferRequest):
    try:
        recipient = Web3.to_checksum_address(req.recipientAddress)
        amount_wei = web3.to_wei(req.amountETH, 'ether')
        
        # Check balance
        balance = web3.eth.get_balance(treasury.address)
        balance_eth = web3.from_wei(balance, 'ether')
        
        if balance_eth < req.amountETH + 0.002:
            raise HTTPException(400, f"Insufficient! Need {req.amountETH + 0.002}, have {balance_eth}")
        
        # Build transaction
        nonce = web3.eth.get_transaction_count(treasury.address)
        gas_price = web3.eth.gas_price
        
        tx = {
            'nonce': nonce,
            'to': recipient,
            'value': amount_wei,
            'gas': 21000,
            'gasPrice': int(gas_price * 1.1),
            'chainId': 1
        }
        
        # Sign and send
        signed = web3.eth.account.sign_transaction(tx, TREASURY_KEY)
        tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
        
        # Wait for confirmation
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        gas_used = receipt['gasUsed'] * receipt.get('effectiveGasPrice', gas_price)
        gas_eth = web3.from_wei(gas_used, 'ether')
        
        return {
            "success": True,
            "txHash": web3.to_hex(tx_hash),
            "blockNumber": receipt['blockNumber'],
            "gasUsed": str(gas_eth),
            "amountSent": str(req.amountETH),
            "recipientAddress": recipient,
            "etherscanUrl": f"https://etherscan.io/tx/{web3.to_hex(tx_hash)}"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

@app.post("/api/treasury/receive")
async def receive_earnings(data: dict):
    try:
        amount_eth = float(data.get("amountETH", 0))
        source = data.get("source", "site_earnings")
        user_wallet = data.get("userWallet", "unknown")
        
        if amount_eth <= 0:
            raise HTTPException(400, "Amount must be > 0")
        
        amount_usd = amount_eth * 3450
        
        print(f"EARNINGS RECEIVED: {amount_eth} ETH from {user_wallet}")
        
        # Get updated balance
        balance_wei = web3.eth.get_balance(treasury.address)
        balance_eth = float(web3.from_wei(balance_wei, 'ether'))
        balance_usd = balance_eth * 3450
        
        return {
            "success": True,
            "message": "Earnings recorded",
            "amount_eth": amount_eth,
            "amount_usd": amount_usd,
            "treasury_address": treasury.address,
            "treasury_new_balance_eth": balance_eth,
            "treasury_new_balance_usd": balance_usd
        }
        
    except Exception as e:
        raise HTTPException(500, str(e))

# Run: uvicorn main:app --host 0.0.0.0 --port 8000
