#!/usr/bin/env python3
"""QuantumAI Arena — Arena Shop.

Sells Arena edition skins as Cardano NFTs and takes the QAI fee for turning a
player's own NFT into a skin. The game's wallet page (data/arena/web/link.html)
talks to this server; the player's wallet signs in their browser.

How a purchase works (one transaction, nothing held in between):
  1. The page sends the buyer's UTxOs and change address (CIP-30 getUtxos /
     getChangeAddress) to POST /api/buy.
  2. The shop builds a transaction: buyer pays <price> QAI to the treasury,
     and an "ARENA-<fighter>-<edition>-<serial>" NFT is minted to the buyer,
     with CIP-25 metadata. The shop signs it with the minting policy key.
  3. The buyer's wallet adds its signature (signTx partial), POST /api/submit
     merges the witnesses and submits it. Either both happen or neither.

The import fee works the same way (POST /api/import-fee: <fee> QAI to the
treasury, with the NFT's id in the transaction message); after submitting,
the shop returns a receipt signed with its Ed25519 receipt key, which the game
checks against receipt_pubkey in data/arena/chain.json.

Commands
  python3 shop.py setup               create keys for shop.json's network and write the
                                      policy id / receipt key into data/arena/chain.json
  python3 shop.py images              render the edition pictures (editions/*.png)
  python3 shop.py images --ipfs       … and upload them to IPFS (Blockfrost IPFS)
  python3 shop.py test-qai --to ADDR --amount N
                                      preprod only: mint a test "QAI" token to ADDR,
                                      paid from the shop wallet (fund it from the faucet)
  python3 shop.py serve               run the HTTP API (default 127.0.0.1:8787)
  python3 shop.py info                print addresses, policy ids and counters
  python3 shop.py price               fetch the live QAI price now and show what each
                                      dollar-priced item costs in QAI (see pricefeed.py)

Environment
  BLOCKFROST_PROJECT_ID        Blockfrost Cardano project id for the network
  BLOCKFROST_IPFS_PROJECT_ID   Blockfrost IPFS project id (only for images --ipfs)
  DEXHUNTER_PARTNER_ID         optional: adds DexHunter as a QAI price source

Keys live in keys/<network>/ next to this file. Keep them secret and backed up:
the policy key is the only way to mint more Arena editions under this policy.
"""
import argparse
import json
import logging
import os
import secrets
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

# The real $QAI token (Cardano mainnet). Fingerprint asset1nylmp38l5uq2szj6kguellahjvpsj6a7uhwxzs
MAINNET_QAI_POLICY = "354a6c0acd846b195768ead31c92693ad26d82ba013e7df5d9777081"
MAINNET_QAI_NAME = "514149"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CHAIN_JSON = os.path.join(ROOT, "data", "arena", "chain.json")

FIGHTER_NAMES = {"axis": "AXIS", "bulwark": "Bulwark", "cipher": "Cipher", "volt": "Volt",
                 "yosef": "Yosef ben Ephraim", "lior": "Lior ben Iftah", "israel": "Israel", "stuntz": "Super Stuntz", "rossella": "Rossella", "sitra": "The Sitra Achra", "satan": "The Satan", "nephilim": "Nephilim", "angel": "Angel of Death", "theodore": "General Theodore", "michael": "Archangel Michael", "gabriel": "Archangel Gabriel", "raphael": "Archangel Raphael", "uriel": "Archangel Uriel", "metatron": "Metatron", "lilith": "Lilith", "cain": "Cain", "noah": "Noah", "ramses": "Pharaoh Ramses", "titus": "General Titus", "nimrod": "King Nimrod", "moses": "Moses", "david": "King David", "goliath": "Goliath The Philistine", "samael": "Samael The Fallen Angel", "shemyaza": "Shemyaza The Fallen Angel", "kokabiel": "Kokabiel", "azazel": "Azazel The Fallen Angel", "armilus": "Armilus", "makeda": "Queen Makeda", "samson": "Samson", "jeroboam": "King Jeroboam", "cush": "King of Cush", "achish": "King Achish", "shaul": "King Shaul", "maccabee": "Yehuda Maccabee", "antiochus": "King Antiochus IV Epiphanes", "solomon": "King Solomon", "ashmedai": "Ashmedai", "agag": "King Agag", "lot": "Lot", "delilah": "Delilah", "shoshana": "Shoshana"}

# ── config / state ────────────────────────────────────────────────────────

def load_cfg():
    with open(os.path.join(HERE, "shop.json")) as f:
        return json.load(f)

def chain_cfg():
    with open(CHAIN_JSON) as f:
        return json.load(f)

def keys_dir(net):
    d = os.path.join(HERE, "keys", net)
    os.makedirs(d, exist_ok=True)
    return d

class State:
    """minted counters, pending orders, issued receipts (state-<network>.json)"""
    def __init__(self, net):
        self.path = os.path.join(HERE, f"state-{net}.json")
        self.lock = threading.Lock()
        self.data = {"minted": {}, "orders": {}, "receipts": []}
        if os.path.exists(self.path):
            with open(self.path) as f:
                self.data.update(json.load(f))

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

# ── Cardano helpers (PyCardano) ───────────────────────────────────────────

def pc():
    import pycardano
    logging.getLogger("PyCardano").setLevel(logging.ERROR)
    return pycardano

def network_of(net):
    return pc().Network.MAINNET if net == "mainnet" else pc().Network.TESTNET

def make_context(net):
    P = pc()
    pid = os.environ.get("BLOCKFROST_PROJECT_ID", "")
    if not pid:
        sys.exit("Set BLOCKFROST_PROJECT_ID (a Blockfrost project id for %s)." % net)
    base = {"mainnet": P.backend.blockfrost.ApiUrls.mainnet.value,
            "preprod": P.backend.blockfrost.ApiUrls.preprod.value,
            "preview": P.backend.blockfrost.ApiUrls.preview.value}[net]
    return P.BlockFrostChainContext(pid, base_url=base)

def load_or_make_skey(path, kind="payment"):
    P = pc()
    cls = P.PaymentSigningKey
    if os.path.exists(path):
        return cls.load(path)
    sk = cls.generate()
    sk.save(path)
    P.PaymentVerificationKey.from_signing_key(sk).save(path.replace(".skey", ".vkey"))
    os.chmod(path, 0o600)
    return sk

def policy(net):
    """(signing key, native script, policy id) of the Arena skins policy"""
    P = pc()
    sk = load_or_make_skey(os.path.join(keys_dir(net), "policy.skey"))
    script = P.ScriptPubkey(P.PaymentVerificationKey.from_signing_key(sk).hash())
    return sk, script, script.hash()

def receipt_key(net):
    from nacl.signing import SigningKey
    path = os.path.join(keys_dir(net), "receipt.key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
        os.chmod(path, 0o600)
    with open(path) as f:
        return SigningKey(bytes.fromhex(f.read().strip()))

def meta_str(s):
    """CIP-25: metadata strings are at most 64 bytes; longer ones become a list"""
    b = s.encode()
    if len(b) <= 64:
        return s
    out, cur = [], b""
    for ch in s:
        e = ch.encode()
        if len(cur) + len(e) > 64:
            out.append(cur.decode()); cur = b""
        cur += e
    out.append(cur.decode())
    return out

def stake_of(addr):
    """bech32 reward address for an Address (None if it has no stake part)"""
    P = pc()
    if addr.staking_part is None:
        return None
    if isinstance(addr.staking_part, (P.VerificationKeyHash, P.ScriptHash)):
        return str(P.Address(staking_part=addr.staking_part, network=addr.network))
    return None

class ShopError(Exception):
    pass

class Shop:
    def __init__(self, cfg, context=None):
        self.cfg = cfg
        self.net = cfg["network"]
        self.chain = chain_cfg()
        self.ncfg = self.chain["networks"][self.net]
        self.ctx = context or make_context(self.net)
        self.state = State(self.net)
        self.policy_sk, self.script, self.policy_id = policy(self.net)
        self.receipt_sk = receipt_key(self.net)
        P = pc()
        if not cfg.get("treasury_address"):
            raise SystemExit("Set treasury_address in shop.json (the wallet that receives QAI).")
        self.treasury = P.Address.from_primitive(cfg["treasury_address"])
        if self.net == "mainnet" and (self.ncfg.get("qai_policy") != MAINNET_QAI_POLICY or self.ncfg.get("qai_name", "514149").lower() != MAINNET_QAI_NAME):
            raise SystemExit("chain.json mainnet qai_policy/qai_name is not the real QAI token (%s.%s). Refusing to sell against another token." % (MAINNET_QAI_POLICY, MAINNET_QAI_NAME))
        if not self.ncfg.get("qai_policy"):
            raise SystemExit("data/arena/chain.json has no qai_policy for %s (preprod: run `shop.py test-qai`)." % self.net)
        self.qai_policy = P.ScriptHash(bytes.fromhex(self.ncfg["qai_policy"]))
        self.qai_name = P.AssetName(bytes.fromhex(self.ncfg.get("qai_name", "514149")))
        self.decimals = int(self.ncfg.get("qai_decimals", 0))
        # prices in US dollars, converted to QAI at the live market price (pricefeed.py)
        self.feed = None
        if self.cfg.get("usd"):
            from pricefeed import PriceFeed
            # the market price is always the real (mainnet) QAI's, also while testing on preprod
            mn = self.chain["networks"].get("mainnet", self.ncfg)
            asset = MAINNET_QAI_POLICY + MAINNET_QAI_NAME
            self.feed = PriceFeed(self.cfg.get("pricing", {}), asset, log=lambda m: print(m, flush=True))
        self.images = {}
        ip = os.path.join(HERE, "editions", "images.json")
        if os.path.exists(ip):
            with open(ip) as f:
                self.images = json.load(f)

    # ── catalog ──
    def editions(self):
        return {e["id"]: e for e in self.chain["editions"]}

    def catalog(self):
        items = []
        for f in self.chain["fighters"]:
            for eid, e in self.editions().items():
                key = f"{f}:{eid}"
                img = self.images.get(f"{f}-{eid}", {})
                items.append({
                    "fighter": f, "edition": eid, "edition_name": e["name"],
                    "price": self._price_or_none(eid), "supply": self.cfg.get("supply", {}).get(eid, 0),
                    "minted": self.state.data["minted"].get(key, 0),
                    "image": img.get("gateway") or (self.cfg.get("public_url", "").rstrip("/") + f"/editions/{f}-{eid}.png"
                                                     if self.cfg.get("public_url") else ""),
                })
        out = {"network": self.net, "policy_id": self.policy_id.payload.hex(), "items": items,
               "import_fee": self._price_or_none("import")}
        if self.feed:
            out["price"] = self.feed.status()
            out["usd"] = self.cfg.get("usd")
        return out

    def price_qai(self, key):
        """whole QAI for an item: "import" or an edition id. Items listed under "usd" in
        shop.json are converted at the live QAI price; the rest are fixed QAI amounts."""
        usd = (self.cfg.get("usd") or {}).get(key)
        if usd is None:
            return self.cfg.get("import_fee", 1) if key == "import" else self.cfg["prices"][key]
        rate = self.feed.qai_usd() if self.feed else None
        if not rate:
            raise ShopError("The QAI price is not available right now. Please try again in a few minutes.")
        from pricefeed import to_qai
        lim = (self.cfg.get("limits") or {}).get(key, {})
        return to_qai(float(usd), rate, lim.get("min"), lim.get("max"), self.cfg.get("pricing", {}).get("round_to", 1))

    def _price_or_none(self, key):
        try:
            return self.price_qai(key)
        except ShopError:
            return None

    def qai_units(self, whole):
        return int(round(float(whole) * (10 ** self.decimals)))

    # ── building ──
    def _buyer(self, req):
        P = pc()
        try:
            utxos = [P.UTxO.from_cbor(bytes.fromhex(h)) for h in req["utxos"]]
            change = P.Address.from_primitive(bytes.fromhex(req["change_address"]))
        except Exception:
            raise ShopError("The wallet sent UTxOs or an address the shop could not read.")
        if change.network != network_of(self.net):
            raise ShopError(f"Your wallet is not on {self.net}.")
        if not utxos:
            raise ShopError("Your wallet has no spendable funds.")
        return utxos, change

    def _builder(self, utxos):
        P = pc()
        b = P.TransactionBuilder(self.ctx)
        for u in utxos:
            b.potential_inputs.append(u)
        b.ttl = self.ctx.last_block_slot + 900   # the buyer has 15 minutes to sign
        return b

    def _qai_output(self, addr, units):
        P = pc()
        ma = P.MultiAsset({self.qai_policy: P.Asset({self.qai_name: units})})
        out = P.TransactionOutput(addr, P.Value(0, ma))
        out.amount.coin = P.min_lovelace_post_alonzo(out, self.ctx)
        return out

    def _finish(self, b, change, extra_signers, kind, info):
        P = pc()
        try:
            body = b.build(change_address=change)
        except Exception as e:
            msg = str(e)
            if "insufficient" in msg.lower() or "utxo" in msg.lower():
                raise ShopError("Not enough ADA or QAI in your wallet for this (prices are in QAI, plus about 2 ADA that travels with the NFT and the network fee).")
            raise ShopError("Could not build the transaction: " + msg[:200])
        wits = [P.VerificationKeyWitness(sk.to_verification_key(), sk.sign(body.hash())) for sk in extra_signers]
        ws = P.TransactionWitnessSet(vkey_witnesses=P.NonEmptyOrderedSet(wits) if wits else None,
                                     native_scripts=P.NonEmptyOrderedSet(b.native_scripts) if b.native_scripts else None)
        tx = P.Transaction(body, ws, auxiliary_data=b.auxiliary_data)
        order = secrets.token_hex(12)
        with self.state.lock:
            self.state.data["orders"][order] = dict(info, kind=kind, tx=tx.to_cbor_hex(), created=time.time())
            # forget stale orders
            for k in [k for k, v in self.state.data["orders"].items() if time.time() - v["created"] > 3600]:
                self.state.data["orders"].pop(k, None)
            self.state.save()
        fee_ada = body.fee / 1e6
        return order, tx.to_cbor_hex(), fee_ada

    def quote_buy(self, req):
        P = pc()
        fighter, eid = req.get("fighter", ""), req.get("edition", "")
        eds = self.editions()
        if fighter not in self.chain["fighters"] or eid not in eds:
            raise ShopError("Unknown fighter or edition.")
        key = f"{fighter}:{eid}"
        supply = self.cfg.get("supply", {}).get(eid, 0)
        with self.state.lock:
            minted = self.state.data["minted"].get(key, 0)
            pending = sum(1 for o in self.state.data["orders"].values()
                          if o.get("key") == key and time.time() - o["created"] < 900)
            if supply and minted + pending >= supply:
                raise ShopError("Sold out.")
            serial = self.state.data.setdefault("serial", {}).get(key, 0) + 1
            self.state.data["serial"][key] = serial
            self.state.save()
        try:
            return self._quote_buy(req, fighter, eid, eds, key, serial)
        except Exception:
            with self.state.lock:   # give the serial back if nothing was quoted
                if self.state.data["serial"].get(key) == serial:
                    self.state.data["serial"][key] = serial - 1
                    self.state.save()
            raise

    def _quote_buy(self, req, fighter, eid, eds, key, serial):
        P = pc()
        utxos, change = self._buyer(req)
        name = f"ARENA-{fighter}-{eid}-{serial:05d}"
        an = P.AssetName(name.encode())
        mint = P.MultiAsset({self.policy_id: P.Asset({an: 1})})
        img = self.images.get(f"{fighter}-{eid}", {}).get("uri", "")
        asset_md = {
            "name": f"{FIGHTER_NAMES.get(fighter, fighter)} · {eds[eid]['name']} #{serial}",
            "description": meta_str(f"QuantumAI Arena skin for {FIGHTER_NAMES.get(fighter, fighter)}. Equip it in the game's Vault."),
            "game": "QuantumAI Arena", "fighter": fighter, "edition": eid, "serial": serial,
        }
        if img:
            asset_md["image"] = meta_str(img)
            asset_md["mediaType"] = "image/png"
        md = {721: {self.policy_id.payload.hex(): {name: asset_md}, "version": "1.0"}}
        b = self._builder(utxos)
        b.mint = mint
        b.native_scripts = [self.script]
        b.required_signers = [self.policy_sk.to_verification_key().hash()]
        b.auxiliary_data = P.AuxiliaryData(P.AlonzoMetadata(metadata=P.Metadata(md)))
        price = self.price_qai(eid)
        b.add_output(self._qai_output(self.treasury, self.qai_units(price)))
        nft_out = P.TransactionOutput(change, P.Value(0, mint))
        nft_out.amount.coin = P.min_lovelace_post_alonzo(nft_out, self.ctx)
        b.add_output(nft_out)
        order, tx, fee = self._finish(b, change, [self.policy_sk], "buy", {"key": key, "asset": name})
        return {"order": order, "tx": tx, "asset": name,
                "summary": f"pay {price} QAI, receive {asset_md['name']} (network fee ≈ {fee:.2f} ADA)"}

    def quote_import(self, req):
        P = pc()
        nft = str(req.get("nft", ""))[:200]
        if not (nft.startswith("ada:") or nft.startswith("eth:")):
            raise ShopError("Unknown NFT id.")
        utxos, change = self._buyer(req)
        stake = None
        if req.get("reward_address"):
            try:
                ra = P.Address.from_primitive(bytes.fromhex(req["reward_address"]))
                if change.staking_part is not None and ra.staking_part == change.staking_part:
                    stake = str(ra)
            except Exception:
                pass
        stake = stake or stake_of(change) or str(change)
        fee = self.price_qai("import")
        parts = meta_str(nft)
        md = {674: {"msg": ["QuantumAI Arena NFT import"] + (parts if isinstance(parts, list) else [parts])}}
        b = self._builder(utxos)
        b.auxiliary_data = P.AuxiliaryData(P.AlonzoMetadata(metadata=P.Metadata(md)))
        b.add_output(self._qai_output(self.treasury, self.qai_units(fee)))
        order, tx, fee_ada = self._finish(b, change, [], "import", {"nft": nft, "stake": stake})
        return {"order": order, "tx": tx, "summary": f"pay the {fee} QAI import fee (network fee ≈ {fee_ada:.2f} ADA)"}

    def submit(self, req):
        P = pc()
        with self.state.lock:
            o = self.state.data["orders"].get(req.get("order", ""))
        if not o:
            raise ShopError("That order has expired. Try again.")
        tx = P.Transaction.from_cbor(o["tx"])
        try:
            ws = P.TransactionWitnessSet.from_cbor(bytes.fromhex(req["witness"]))
        except Exception:
            raise ShopError("The wallet returned a signature the shop could not read.")
        mine = list(tx.transaction_witness_set.vkey_witnesses or [])
        theirs = list(ws.vkey_witnesses or [])
        if not theirs:
            raise ShopError("The wallet did not sign.")
        tx.transaction_witness_set.vkey_witnesses = P.NonEmptyOrderedSet(mine + theirs)
        try:
            self.ctx.submit_tx(tx)
        except Exception as e:
            raise ShopError("The network rejected the transaction: " + str(e)[:300])
        txh = str(tx.id)
        out = {"tx_hash": txh}
        with self.state.lock:
            self.state.data["orders"].pop(req["order"], None)
            if o["kind"] == "buy":
                self.state.data["minted"][o["key"]] = self.state.data["minted"].get(o["key"], 0) + 1
                out["asset"] = o["asset"]
            else:
                rc = {"network": self.net, "stake": o["stake"], "nft": o["nft"], "tx": txh}
                msg = f"arena-import|{rc['network']}|{rc['stake']}|{rc['nft']}|{rc['tx']}".encode()
                rc["sig"] = self.receipt_sk.sign(msg).signature.hex()
                self.state.data["receipts"].append(rc)
                out["receipt"] = rc
            self.state.save()
        print(f"[shop] {o['kind']} submitted {txh}", flush=True)
        return out

# ── HTTP API ─────────────────────────────────────────────────────────────

def make_handler(shop):
    allowed = shop.cfg.get("allowed_origins", ["http://localhost", "http://127.0.0.1"])

    class H(BaseHTTPRequestHandler):
        server_version = "ArenaShop/1"

        def _cors(self):
            origin = self.headers.get("Origin", "")
            if any(origin == a or origin.startswith(a + ":") for a in allowed):
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Private-Network", "true")

        def _json(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self):
            p = urlparse(self.path).path
            if p == "/api/catalog":
                return self._json(200, shop.catalog())
            if p == "/api/price":
                return self._json(200, shop.feed.status() if shop.feed else {"currency": "qai"})
            if p.startswith("/editions/") and p.endswith(".png") and "/" not in p[10:] and ".." not in p:
                fp = os.path.join(HERE, "editions", p[10:])
                if os.path.exists(fp):
                    data = open(fp, "rb").read()
                    self.send_response(200); self._cors()
                    self.send_header("Content-Type", "image/png"); self.send_header("Content-Length", str(len(data)))
                    self.end_headers(); self.wfile.write(data); return
            self._json(404, {"error": "not found"})

        def do_POST(self):
            p = urlparse(self.path).path
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if n > 2_000_000:
                    return self._json(413, {"error": "request too large"})
                req = json.loads(self.rfile.read(n) or b"{}")
                if p == "/api/buy":
                    return self._json(200, shop.quote_buy(req))
                if p == "/api/import-fee":
                    return self._json(200, shop.quote_import(req))
                if p == "/api/submit":
                    return self._json(200, shop.submit(req))
                return self._json(404, {"error": "not found"})
            except ShopError as e:
                return self._json(400, {"error": str(e)})
            except Exception as e:
                traceback.print_exc()
                return self._json(500, {"error": "Shop error: " + str(e)[:200]})

        def log_message(self, fmt, *args):
            sys.stderr.write("[shop] %s %s\n" % (self.address_string(), fmt % args))
    return H

# ── commands ─────────────────────────────────────────────────────────────

def write_chain(net, **values):
    with open(CHAIN_JSON) as f:
        data = json.load(f)
    data["networks"][net].update(values)
    with open(CHAIN_JSON, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

def cmd_setup(cfg, args):
    net = cfg["network"]
    _, _, pid = policy(net)
    rk = receipt_key(net)
    shop_sk = load_or_make_skey(os.path.join(keys_dir(net), "shop.skey"))
    shop_addr = pc().Address(pc().PaymentVerificationKey.from_signing_key(shop_sk).hash(), network=network_of(net))
    write_chain(net, skins_policy=pid.payload.hex(), receipt_pubkey=rk.verify_key.encode().hex())
    print(f"network          {net}")
    print(f"skins policy id  {pid.payload.hex()}")
    print(f"receipt pubkey   {rk.verify_key.encode().hex()}")
    print(f"shop wallet      {shop_addr}   (only pays fees for test-qai)")
    print(f"keys             {keys_dir(net)}  ← back these up, keep them private")
    print("data/arena/chain.json updated.")

def cmd_info(cfg, args):
    net = cfg["network"]
    _, _, pid = policy(net)
    st = State(net)
    print(json.dumps({"network": net, "skins_policy": pid.payload.hex(), "treasury": cfg.get("treasury_address"),
                      "minted": st.data["minted"], "receipts": len(st.data["receipts"])}, indent=1))

def cmd_test_qai(cfg, args):
    P = pc()
    net = cfg["network"]
    if net == "mainnet":
        sys.exit("test-qai is for testnets only.")
    ctx = make_context(net)
    sk = load_or_make_skey(os.path.join(keys_dir(net), "testqai.skey"))
    script = P.ScriptPubkey(P.PaymentVerificationKey.from_signing_key(sk).hash())
    pid = script.hash()
    shop_sk = load_or_make_skey(os.path.join(keys_dir(net), "shop.skey"))
    shop_addr = P.Address(P.PaymentVerificationKey.from_signing_key(shop_sk).hash(), network=network_of(net))
    ma = P.MultiAsset({pid: P.Asset({P.AssetName(b"QAI"): int(args.amount)})})
    b = P.TransactionBuilder(ctx)
    b.add_input_address(shop_addr)
    b.mint = ma
    b.native_scripts = [script]
    out = P.TransactionOutput(P.Address.from_primitive(args.to), P.Value(0, ma))
    out.amount.coin = P.min_lovelace_post_alonzo(out, ctx)
    b.add_output(out)
    tx = b.build_and_sign([shop_sk, sk], change_address=shop_addr)
    ctx.submit_tx(tx)
    write_chain(net, qai_policy=pid.payload.hex(), qai_name="514149", qai_decimals=0)
    print(f"minted {args.amount} test QAI (policy {pid.payload.hex()}) to {args.to}: tx {tx.id}")

def cmd_images(cfg, args):
    import editions as E
    out = os.path.join(HERE, "editions")
    os.makedirs(out, exist_ok=True)
    chain = chain_cfg()
    meta = {}
    ip = os.path.join(out, "images.json")
    if os.path.exists(ip):
        meta = json.load(open(ip))
    for f in chain["fighters"]:
        for e in chain["editions"]:
            path = os.path.join(out, f"{f}-{e['id']}.png")
            E.render(ROOT, f, e["id"], FIGHTER_NAMES[f], e["name"]).save(path)
            entry = meta.get(f"{f}-{e['id']}", {})
            if args.ipfs:
                cid = E.ipfs_upload(path)
                entry = {"uri": "ipfs://" + cid, "gateway": chain["ipfs_gateway"] + cid}
            meta[f"{f}-{e['id']}"] = entry
            print(path, entry.get("uri", ""))
    json.dump(meta, open(ip, "w"), indent=1)

def cmd_serve(cfg, args):
    shop = Shop(cfg)
    if shop.feed:
        shop.feed.refresh()          # first price before taking orders
        shop.feed.start()
    host, port = cfg.get("listen", "127.0.0.1:8787").rsplit(":", 1)
    srv = ThreadingHTTPServer((host, int(port)), make_handler(shop))
    print(f"Arena Shop ({shop.net}) on http://{host}:{port} · policy {shop.policy_id.payload.hex()}", flush=True)
    srv.serve_forever()

def cmd_price(cfg, args):
    """fetch the live QAI price now and show what each USD-priced item costs"""
    from pricefeed import PriceFeed, to_qai
    nets = chain_cfg()["networks"]
    nc = nets.get("mainnet", nets[cfg["network"]])
    feed = PriceFeed(cfg.get("pricing", {}), MAINNET_QAI_POLICY + MAINNET_QAI_NAME)
    ok = feed.refresh()
    st = feed.status()
    print(json.dumps(st, indent=2))
    rate = feed.qai_usd()
    if not rate:
        print("No price: check the log lines above (network access, DEXHUNTER_PARTNER_ID).")
        return
    for k, usd in (cfg.get("usd") or {}).items():
        lim = (cfg.get("limits") or {}).get(k, {})
        print(f"{k:10s} ${usd:<8} -> {to_qai(float(usd), rate, lim.get('min'), lim.get('max'), cfg.get('pricing', {}).get('round_to', 1))} QAI")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup"); sub.add_parser("serve"); sub.add_parser("info"); sub.add_parser("price")
    im = sub.add_parser("images"); im.add_argument("--ipfs", action="store_true")
    tq = sub.add_parser("test-qai"); tq.add_argument("--to", required=True); tq.add_argument("--amount", type=int, default=100000)
    args = ap.parse_args()
    cfg = load_cfg()
    {"setup": cmd_setup, "serve": cmd_serve, "info": cmd_info, "images": cmd_images, "test-qai": cmd_test_qai, "price": cmd_price}[args.cmd](cfg, args)

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    main()
