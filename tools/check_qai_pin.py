#!/usr/bin/env python3
"""Fails if data/arena/chain.json does not point mainnet at the real $QAI token,
or the pinned values in patch 0004 / shop.py drift. Run before a release."""
import hashlib, json, re, sys, pathlib
POLICY = "354a6c0acd846b195768ead31c92693ad26d82ba013e7df5d9777081"
NAME = "514149"
FP = "asset1nylmp38l5uq2szj6kguellahjvpsj6a7uhwxzs"
root = pathlib.Path(__file__).resolve().parent.parent
CH = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
def polymod(v):
    G = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]; c = 1
    for x in v:
        b = c >> 25; c = (c & 0x1ffffff) << 5 ^ x
        for i in range(5): c ^= G[i] if (b >> i) & 1 else 0
    return c
def fingerprint(policy, name):   # CIP-14
    h = hashlib.blake2b(bytes.fromhex(policy + name), digest_size=20).digest()
    acc = bits = 0; d = []
    for b in h:
        acc = acc << 8 | b; bits += 8
        while bits >= 5: bits -= 5; d.append(acc >> bits & 31)
    if bits: d.append(acc << (5 - bits) & 31)
    hrp = "asset"; hv = [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]
    p = polymod(hv + d + [0] * 6) ^ 1
    return hrp + "1" + "".join(CH[x] for x in d + [(p >> 5 * (5 - i)) & 31 for i in range(6)])
errs = []
if fingerprint(POLICY, NAME) != FP: errs.append("fingerprint does not match policy + name")
mn = json.loads((root / "data/arena/chain.json").read_text())["networks"]["mainnet"]
if mn["qai_policy"] != POLICY or mn["qai_name"].lower() != NAME: errs.append("chain.json mainnet token is not the real QAI")
for f, needle in (("patches/0004-wallet-link.patch", POLICY), ("tools/arena-shop/shop.py", POLICY)):
    if needle not in (root / f).read_text(): errs.append(f + " is missing the pinned policy id")
print("\n".join("FAIL: " + e for e in errs) or "QAI token pin OK (" + FP + ")")
sys.exit(1 if errs else 0)
