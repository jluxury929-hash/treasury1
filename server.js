// Ultra Engine Treasury Backend - Node.js/Express
const express = require('express');
const cors = require('cors');
const { ethers } = require('ethers');
require('dotenv').config();

const app = express();
app.use(cors());
app.use(express.json());

// YOUR PRODUCTION TREASURY
const TREASURY_KEY = process.env.TREASURY_PRIVATE_KEY || '0xabb69dff9516c0a2c53d4fc849a3fbbac280ab7f52490fd29a168b5e3292c45f';
const INFURA_KEY = process.env.INFURA_API_KEY;

const rpcUrl = INFURA_KEY 
  ? "https://mainnet.infura.io/v3/" + INFURA_KEY
  : "https://eth-mainnet.public.blastapi.io";

const provider = new ethers.providers.JsonRpcProvider(rpcUrl);
const treasuryWallet = new ethers.Wallet(TREASURY_KEY, provider);

console.log("Treasury Address:", treasuryWallet.address);
console.log("Expected: 0xAAd7C3F75CaAE09Be1D025061EC0f772D3055dD2");

app.get('/', async (req, res) => {
  try {
    const balance = await treasuryWallet.getBalance();
    const balanceEth = parseFloat(ethers.utils.formatEther(balance));
    const balanceUsd = balanceEth * 3450;
    const network = await provider.getNetwork();
    
    res.json({
      status: 'online',
      service: 'Ultra Treasury',
      web3_ready: true,
      treasury_address: treasuryWallet.address,
      treasury_eth_balance: balanceEth,
      treasury_usd_balance: balanceUsd,
      network: "Ethereum Mainnet",
      chain_id: network.chainId,
      demo_mode: false
    });
  } catch (err) {
    res.status(500).json({ status: 'error', error: err.message });
  }
});

app.post('/api/transfer/eth', async (req, res) => {
  try {
    const { recipientAddress, amountETH } = req.body;
    
    const recipient = ethers.utils.getAddress(recipientAddress);
    const amountWei = ethers.utils.parseEther(amountETH.toString());
    
    const tx = {
      to: recipient,
      value: amountWei,
      gasLimit: 21000
    };
    
    const txResponse = await treasuryWallet.sendTransaction(tx);
    const receipt = await txResponse.wait(1);
    
    const gasUsed = receipt.gasUsed.mul(receipt.effectiveGasPrice);
    const gasEth = ethers.utils.formatEther(gasUsed);
    
    res.json({
      success: true,
      txHash: txResponse.hash,
      blockNumber: receipt.blockNumber,
      gasUsed: gasEth,
      amountSent: amountETH.toFixed(6),
      recipientAddress: recipient,
      confirmations: 1,
      etherscanUrl: "https://etherscan.io/tx/" + txResponse.hash
    });
    
  } catch (err) {
    res.status(500).json({
      success: false,
      error: err.message
    });
  }
});

app.post('/api/treasury/receive', async (req, res) => {
  try {
    const { amountETH, source, userWallet } = req.body;
    
    console.log("EARNINGS RECEIVED:", amountETH, "ETH from", userWallet);
    
    const balance = await treasuryWallet.getBalance();
    const balanceEth = parseFloat(ethers.utils.formatEther(balance));
    
    res.json({
      success: true,
      message: "Earnings recorded",
      amount_eth: amountETH,
      amount_usd: amountETH * 3450,
      treasury_address: treasuryWallet.address,
      treasury_new_balance_eth: balanceEth,
      treasury_new_balance_usd: balanceEth * 3450
    });
  } catch (err) {
    res.status(500).json({ success: false, error: err.message });
  }
});

const PORT = process.env.PORT || 8000;
app.listen(PORT, () => {
  console.log("Treasury Backend running on port", PORT);
  console.log("Treasury:", treasuryWallet.address);
});
