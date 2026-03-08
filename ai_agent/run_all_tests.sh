#!/bin/bash
# Comprehensive POISE Adversarial Simulation Test Script

cd /mnt/c/Users/Welcome/Desktop/POISE_Framework/ai-agent/pycrypto

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║     POISE FRAMEWORK - ADVERSARIAL SIMULATION TEST SUITE        ║"
echo "║                    February 7, 2026                            ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "TEST 1: Local ZKP Verification (EdDSA Cryptography)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
python3 adversarial_simulation 2>&1
echo ""

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "TEST 2: Hyperledger Fabric Blockchain Integration"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
timeout 120 python3 adversarial_simulation --fabric 2>&1
echo ""

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    TESTS COMPLETED ✅                          ║"
echo "╚════════════════════════════════════════════════════════════════╝"
