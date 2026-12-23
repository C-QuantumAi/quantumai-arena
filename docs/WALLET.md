# Wallet link, $QAI holder skins and NFT skins

> **Changed in the editions update.** Every fighter now has a Plain look, the
> **QuantumAI Edition** (blue power-up aura, free) and the **Divine Edition**
> (gold power-up aura). A linked wallet that holds a $QAI holder tier
> (1,000 QAI or more) unlocks the Divine Edition for every fighter, and an Arena
> edition NFT (Genesis or Quantum, from earlier builds or the Arena Shop)
> unlocks the Divine Edition of its fighter. The old colour tints (Cardano Blue,
> Abyss, Genesis and Quantum) are no longer applied in the game. **Your own NFTs
> as skins work as before:** import them on the wallet page and equip them in the
> Vault. The wallet link and the Arena Shop server are unchanged.

QuantumAI Arena can link a player's own wallet to unlock skins. Everything is
opt-in, the game never sees a key or seed phrase, and the game works fully
without a wallet.

| What | Needs | How it's checked |
|---|---|---|
| **Divine Edition for every fighter**: any $QAI holder tier (hold ≥ 1,000 QAI) | a linked Cardano wallet | the wallet's $QAI balance, read from the chain on link and on Refresh |
| **Divine Edition for one fighter**: that fighter's Arena edition NFT (Genesis or Quantum) | an edition NFT in the linked Cardano wallet | NFTs under the Arena skins policy named `ARENA-<fighter>-<edition>-<serial>` |
| **Your own NFTs as skins**: any Cardano or Ethereum NFT with a PNG / JPEG / GIF / WebP picture | the NFT in a linked wallet. **Free during the beta**; on mainnet, plus the import fee (priced in dollars, $0.75 by default, paid in QAI at the live price) | Cardano: in the linked wallet; Ethereum: `ownerOf` / `balanceOf`; the fee: a receipt signed by the Arena Shop |

Thresholds, edition names and the fee are settings (`data/arena/chain.json`,
`tools/arena-shop/shop.json`).

A skin stops working when the wallet no longer qualifies (NFT sold, QAI below
the tier, wallet unlinked); the fighter then goes back to the QuantumAI Edition.

## For players

1. **Title menu → The Vault → Wallet & NFTs.** The game opens its wallet page in
   your web browser. The page runs on your own computer (`http://localhost:…`)
   and only works while the game is open.
2. **Link Cardano:** pick your wallet extension (Eternl, Lace, Yoroi, Typhon,
   VESPR, Begin, … any CIP-30 wallet). It asks you to *sign a message*: that
   proves you own the wallet. It is not a transaction and costs nothing.
3. **Link Ethereum (optional):** MetaMask, Rabby, Coinbase Wallet, … sign the
   same kind of message. Then add an NFT by pasting its OpenSea / Etherscan link,
   or its contract address and token ID.
4. **Buy an edition:** "Buy · 500 QAI". Your wallet shows one transaction:
   you pay the QAI, and the NFT is minted straight to you in the same
   transaction. It appears in the game once the block is confirmed (about a minute).
5. **Use your own NFT:** "Use as skin". It is free during the beta; when there is a fee,
   your wallet asks you to approve it (shown in QAI) first.
   The game downloads the NFT's picture, picks its two main colours and makes a
   skin; the Vault shows the picture next to it.
6. Back in the Vault, pick a fighter (Left / Right) and equip the skin.

What a personal NFT skin is: the fighter is tinted and powered up (aura, burst,
sparks) in the NFT's colours, and the NFT's art is shown in the Vault. An NFT picture is a single still image, so it
can't become a whole new animated fighter automatically. A full-body character
NFT can be turned into a playable fighter by the art pipeline (`tools/rigforge.py`)
as a separate, hand-checked job.

SVG and video NFTs can't be used yet (the page says so). Ethereum NFTs are read
from Ethereum mainnet; other EVM chains (Polygon, Base, …) and VeVe / Immutable
are not connected yet.

## For the QuantumAI team: running the Arena Shop

The shop is a small Python server (`tools/arena-shop/shop.py`) that builds the
purchase and fee transactions, adds the minting signature, and submits them.
It never holds player funds: payments go straight to the treasury address in the
same transaction that mints the NFT.

### Testnet (preprod) — start here

1. `pip install pycardano` (Python 3.10+).
2. Create a free [Blockfrost](https://blockfrost.io) project for **Cardano
   preprod**; `export BLOCKFROST_PROJECT_ID=preprod…`.
3. `cd tools/arena-shop && python3 shop.py setup` — makes the keys in
   `keys/preprod/` (policy, receipt, shop wallet) and writes the skins policy id
   and receipt key into `data/arena/chain.json`. **Back up `keys/`.**
4. Fund the shop wallet it prints with test ADA from the
   [Cardano testnet faucet](https://docs.cardano.org/cardano-testnets/tools/faucet).
5. `python3 shop.py test-qai --to <your test wallet address> --amount 100000` —
   mints a test "QAI" token on preprod (real QAI only exists on mainnet) and
   writes its policy into `chain.json`.
6. Put your preprod treasury address in `shop.json` → `treasury_address`.
7. `python3 shop.py images` — renders the edition pictures (`editions/`).
   With a Blockfrost **IPFS** project (`BLOCKFROST_IPFS_PROJECT_ID`),
   `python3 shop.py images --ipfs` uploads and pins them, and the NFTs point at
   `ipfs://…`.
8. `python3 shop.py serve` — the shop on `http://127.0.0.1:8787`. Start the
   game (it reads `chain.json`), open the Vault → Wallet & NFTs with a wallet
   set to preprod, and buy.

### The import fee and the beta

`import_fee_qai` in `data/arena/chain.json` decides whether importing an NFT costs
anything on that network. `"0"` means free: the game asks for no receipt and the
wallet page doesn't contact the shop for it. Preprod is set to `"0"` for the beta, so
testers can import without a running shop. The mainnet block is set to `"1"`, so
the fee comes back when `network` is switched to mainnet (the amount charged is
the shop's price). To test the fee itself on preprod, set preprod back to `"1"`.

While the game is on preprod, Cardano NFTs are read from the preprod testnet;
Ethereum NFTs are always read from Ethereum mainnet.

### Prices in dollars (live QAI price)

Anything listed under `"usd"` in `shop.json` is priced in US dollars and charged
in QAI at the current market price; the rest (`prices`, `import_fee`) stay fixed
QAI amounts. Out of the box the NFT import fee is `$0.75`:

```json
"usd":    { "import": 0.75 },
"limits": { "import": { "min": 1, "max": null } }
```

The edition skins are dollar-priced too: `"usd": { "import": 0.75, "genesis": 15,
"quantum": 45 }`, with `limits` set around the November 2026 price (1 QAI ≈
0.00007 ADA ≈ $0.0000105 on Minswap, so $0.75 ≈ 72,000 QAI; amounts are rounded
up to 1,000 QAI). Revisit the limits when the price moves a lot.

`tools/arena-shop/pricefeed.py` reads the price of the real (mainnet) QAI token,
also while the shop runs on preprod:

- **QAI in ADA** from the Minswap aggregator API, plus DexHunter when
  `DEXHUNTER_PARTNER_ID` is set (a free partner id from DexHunter). A further
  source (SundaeSwap, TapTools, your own) can be added as `pricing.extra_source`:
  `{"url": "…", "path": "data.price", "unit": "ada", "headers": {…}}`.
- **ADA in USD** from CoinGecko and Minswap.
- Every 5 minutes (`refresh_seconds`). The median of the sources is used; if the
  QAI sources disagree by more than 25 % (`max_spread`) the last price is kept;
  a move of more than 50 % (`max_jump`) is only accepted when the next refresh
  confirms it.
- With no good price for 30 minutes (`max_age_seconds`) the shop stops quoting
  (players see "price not available, try again") unless you set
  `fallback_qai_usd`.
- Every amount is rounded up to whole QAI (`round_to`) and clamped to
  `limits` → `min` / `max`. **Set a `max` once you know the price** (for example
  3× today's amount), so even a broken feed cannot overcharge anyone.
- The amount is fixed when the transaction is built: players sign exactly what
  the wallet page shows. The page shows the live fee (and "about $0.75").

`python3 shop.py price` fetches the price now and prints what each dollar-priced
item costs; run it on the server after setting up. `GET /api/price` returns the
current price for monitoring.

### Going to mainnet — checklist

- [ ] Decide prices (fixed QAI or `usd`), supplies and `limits` (`shop.json`)
      and the holder-tier thresholds (`chain.json`); run `shop.py price` and set
      a `max` for every dollar-priced item.
- [ ] Confirm `qai_decimals` for the real QAI token (it is `0` in `chain.json`;
      the shop multiplies prices by `10^decimals`).
- [ ] Set `"network": "mainnet"` in `shop.json`, run `shop.py setup` again
      (new mainnet keys; keep them offline-backed-up), set a mainnet
      `BLOCKFROST_PROJECT_ID`, upload the images to IPFS.
- [ ] Host the shop behind HTTPS (for example `https://shop.quantumai.computer`
      reverse-proxied to `shop.py serve`), and put that URL in `chain.json` →
      `networks.mainnet.shop_url`.
- [ ] Set `"network": "mainnet"` in `chain.json` and ship a game update.
- [ ] Have a lawyer look at selling NFTs for QAI where you sell them, and at
      any tax reporting. The Vault's QAI Credits stay a separate in-game
      currency and can't be exchanged for QAI or NFTs.

The skins policy is a single-key policy with no time lock, so the shop can keep
minting editions; supplies are capped by the shop. If you'd rather freeze the
collection later, mint the remainder and switch to a time-locked policy for any
new editions.

## What the skins do besides colours

| Skin | Extras |
|---|---|
| **Genesis Edition** | Gold-dust entrance, gold aura / burst / ring on the win pose, projectiles, beams and hit bursts in gold, its own victory quote, a gold badge. In Arcade and Training only: +3 % damage and a little extra meter on the first hit of each move. |
| **Quantum Edition** | Blue-lightning entrance, blue win-pose effects and projectiles, its own victory quote, a blue badge. Arcade and Training only: +5 % damage and a little more meter. |
| **Cardano Blue / Abyss** (holder tiers) | A "QAI HOLDER" / "QAI WHALE" badge: in the fight, on the Vault and select screens, and on the Versus screen. |

The combat bonuses are switched off in Versus (and Brawl, Watch and every other mode), so a purchase never
changes a fight between two people. They are small on purpose. Everything else is cosmetic. The victory quote
only shows if the victory screen is on. The badges are plain text and may need nudging once seen in the engine.

## The QAI token is pinned

The game counts only the real $QAI token on Cardano mainnet: policy
`354a6c0acd846b195768ead31c92693ad26d82ba013e7df5d9777081`, asset name `514149`
("QAI"), fingerprint `asset1nylmp38l5uq2szj6kguellahjvpsj6a7uhwxzs`. These are fixed in
the engine patch (`arenaQAIPolicy`) and in `shop.py`; on mainnet a different `qai_policy`
in `chain.json` is ignored (and logged), and the shop refuses to start. The wallet page
shows the policy and fingerprint so players can compare them with Cardanoscan.
About the token itself: $QAI has a fixed supply of 1,000,000,000, no decimals
(1 QAI is the smallest unit and can't be divided) and it can't be burned. Every price,
tier and fee in the game is therefore a whole number of QAI (`qai_decimals` is `0`), and
QAI paid to the Arena Shop goes to the treasury address instead of being destroyed.
Preprod still uses a test token from `chain.json`. Run `python3 tools/check_qai_pin.py`
before a release.

## How it's built

- **Engine patch 0004** (`patches/0004-wallet-link.patch`) adds `src/arena_chain*.go`:
  - a local web server on `127.0.0.1` (random port, random session token, host
    checks) that serves `data/arena/web/link.html`;
  - CIP-8 signature checking (COSE_Sign1, Ed25519, BLAKE2b-224) for Cardano and
    EIP-191 recovery (secp256k1, Keccak-256) for Ethereum, all with Go's
    standard library;
  - reads from [Koios](https://koios.rest) (`account_assets`, `asset_info`) and
    an Ethereum JSON-RPC endpoint (`ownerOf`, `balanceOf`, `tokenURI`, `uri`);
  - fetching NFT pictures (ipfs://, ar://, https://, data:) into
    `save/nft/<id>.png` + a one-sprite `.sff`, and picking their colours;
  - Lua functions `arenaWalletOpen`, `arenaWalletState`, `arenaWalletRefresh`,
    `arenaWalletRemoveNft`.
- `data/arena/vault.lua` shows the wallet rows and new skins, and applies them
  at the start of a match (looks 1, 2 and 7 in `tools/charforge.py` `SKINS`).
- The player's link is saved in `save/arena_wallet.json`; a log is in
  `save/arena_wallet.log`.

**Limits to know about.** The checks run in the player's own copy of the game,
which is open source, so a determined player could unlock skins by modifying
it. That's acceptable for cosmetics in offline play. Anything that pays out
value (tournaments, ranked rewards) must be checked by a server.
