"""QuantumAI Arena — Arena Shop live QAI price feed.

Shop prices can be set in US dollars ("usd" in shop.json). The shop converts
them to whole QAI at the current market price, which it reads from Cardano
DEXes and refreshes in the background:

  QAI per ADA   Minswap aggregator API, DexHunter (needs DEXHUNTER_PARTNER_ID),
                and an optional extra JSON source you configure
  ADA in USD    CoinGecko, Minswap aggregator API

The quotes from every source that answered are combined with the median, so one
bad or stale source cannot move the price on its own. A move of more than
`max_jump` (50 %) since the last price is only taken once the next refresh
confirms it. If the sources disagree by
more than `max_spread` the shop keeps the last good price. If there has been no
good price for `max_age_seconds`, quotes stop (an error asks the player to try
again later) unless `fallback_qai_usd` is set.

Every converted amount is clamped to the min / max QAI you set per item, so a
broken feed can never charge 0 or a fortune. The amount is fixed when the
transaction is built: the player signs exactly the QAI shown.

    "pricing": {
      "currency": "usd",
      "refresh_seconds": 300,
      "max_age_seconds": 1800,
      "max_spread": 0.25,
      "max_jump": 0.5,
      "round_to": 1,
      "sources": ["minswap", "dexhunter"],
      "fallback_qai_usd": null,
      "extra_source": null
    }

An extra source is {"url": "...", "path": "data.price", "unit": "ada" | "usd",
"headers": {...}}: the value at `path` is the QAI price in ADA or in USD.
"""
import json
import math
import os
import statistics
import threading
import time
import urllib.request

UA = "QuantumAI-Arena-Shop/1"


def _http(url, body=None, headers=None, timeout=12):
    h = {"User-Agent": UA, "Accept": "application/json"}
    if body is not None:
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=h, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _dig(obj, path):
    for part in [p for p in path.split(".") if p]:
        if isinstance(obj, list):
            obj = obj[int(part)]
        else:
            obj = obj[part]
    return obj


def _find_number(obj, keys):
    """first positive number under one of `keys`, searching nested dicts/lists"""
    stack = [obj]
    while stack:
        o = stack.pop(0)
        if isinstance(o, dict):
            for k in keys:
                v = o.get(k)
                try:
                    f = float(v)
                    if f > 0 and math.isfinite(f):
                        return f
                except (TypeError, ValueError):
                    pass
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)
    return None


class PriceFeed:
    def __init__(self, cfg, asset_id, log=print):
        self.cfg = cfg or {}
        self.asset = asset_id                  # policy id + hex name
        self.log = log
        self.lock = threading.Lock()
        self.qai_ada = None                    # ADA per 1 QAI
        self.ada_usd = None                    # USD per 1 ADA
        self.updated = 0.0
        self.sources_used = []
        self._stop = False

    # ── sources: ADA per QAI ──
    def _minswap_qai(self):
        j = _http("https://agg-api.minswap.org/aggregator/tokens",
                  {"query": "", "only_verified": False, "assets": [self.asset]})
        items = j.get("tokens") or j.get("items") or j.get("data") or j
        if isinstance(items, list):
            items = [t for t in items if isinstance(t, dict) and
                     (t.get("token_id") or t.get("asset") or t.get("id") or self.asset) == self.asset] or items
        return _find_number(items, ("price_by_ada", "priceByAda", "price_ada", "price"))

    def _dexhunter_qai(self):
        pid = os.environ.get("DEXHUNTER_PARTNER_ID", "")
        if not pid:
            return None
        j = _http(f"https://api-us.dexhunterv3.app/swap/averagePrice/ADA/{self.asset}",
                  headers={"X-Partner-Id": pid})
        # price_ab = tokens per ADA, price_ba = ADA per token
        ba = _find_number(j, ("price_ba", "priceBa"))
        if ba:
            return ba
        ab = _find_number(j, ("price_ab", "priceAb", "averagePrice", "price"))
        return 1.0 / ab if ab else None

    def _extra(self):
        x = self.cfg.get("extra_source")
        if not x or not x.get("url"):
            return None, None
        v = float(_dig(_http(x["url"], headers=x.get("headers")), x.get("path", "")))
        return (v, None) if x.get("unit", "ada") == "ada" else (None, v)

    # ── sources: USD per ADA ──
    def _ada_usd_quotes(self):
        out = []
        for name, fn in (
            ("coingecko", lambda: _http("https://api.coingecko.com/api/v3/simple/price?ids=cardano&vs_currencies=usd")["cardano"]["usd"]),
            ("minswap", lambda: _find_number(_http("https://agg-api.minswap.org/aggregator/ada-price?currency=usd"), ("price", "value", "usd"))),
        ):
            try:
                v = float(fn())
                if v > 0:
                    out.append((name, v))
            except Exception as e:
                self.log(f"[price] ADA/USD from {name} failed: {e}")
        return out

    def refresh(self):
        qai, used = [], []
        srcs = self.cfg.get("sources", ["minswap", "dexhunter"])
        for name in srcs:
            fn = {"minswap": self._minswap_qai, "dexhunter": self._dexhunter_qai}.get(name)
            if not fn:
                continue
            try:
                v = fn()
                if v and v > 0:
                    qai.append(v); used.append(name)
            except Exception as e:
                self.log(f"[price] QAI/ADA from {name} failed: {e}")
        extra_usd = None
        try:
            v_ada, v_usd = self._extra()
            if v_ada:
                qai.append(v_ada); used.append("extra")
            extra_usd = v_usd
        except Exception as e:
            self.log(f"[price] extra source failed: {e}")
        ada = self._ada_usd_quotes()
        if not ada or (not qai and not extra_usd):
            self.log("[price] no usable quotes this round; keeping the last price")
            return False
        spread = float(self.cfg.get("max_spread", 0.25))
        if len(qai) > 1 and (max(qai) - min(qai)) / statistics.median(qai) > spread:
            self.log(f"[price] QAI sources disagree ({qai}); keeping the last price")
            return False
        ada_usd = statistics.median([v for _, v in ada])
        qai_ada = statistics.median(qai) if qai else extra_usd / ada_usd
        # a sudden jump (more than max_jump) is only accepted when the next refresh confirms it
        jump = float(self.cfg.get("max_jump", 0.5))
        if self.qai_ada and abs(qai_ada - self.qai_ada) / self.qai_ada > jump:
            prev = getattr(self, "_pending", None)
            if not prev or abs(qai_ada - prev) / prev > jump / 2:
                self._pending = qai_ada
                self.log(f"[price] QAI moved from {self.qai_ada:.8g} to {qai_ada:.8g} ADA; waiting for the next refresh to confirm")
                return False
        self._pending = None
        with self.lock:
            self.qai_ada, self.ada_usd = qai_ada, ada_usd
            self.updated = time.time()
            self.sources_used = used + ["ADA/USD:" + "+".join(n for n, _ in ada)]
        self.log(f"[price] 1 QAI = {qai_ada:.8g} ADA = ${qai_ada * ada_usd:.8g} ({', '.join(self.sources_used)})")
        return True

    def start(self):
        def loop():
            while not self._stop:
                try:
                    self.refresh()
                except Exception as e:
                    self.log(f"[price] refresh error: {e}")
                time.sleep(max(60, int(self.cfg.get("refresh_seconds", 300))))
        threading.Thread(target=loop, daemon=True).start()

    # ── conversion ──
    def qai_usd(self):
        """USD per QAI, or None if there is no recent price (and no fallback)"""
        with self.lock:
            fresh = self.qai_ada and self.ada_usd and time.time() - self.updated <= int(self.cfg.get("max_age_seconds", 1800))
            if fresh:
                return self.qai_ada * self.ada_usd
        fb = self.cfg.get("fallback_qai_usd")
        return float(fb) if fb else None

    def status(self):
        with self.lock:
            return {"qai_ada": self.qai_ada, "ada_usd": self.ada_usd,
                    "qai_usd": (self.qai_ada * self.ada_usd) if self.qai_ada and self.ada_usd else None,
                    "updated": int(self.updated), "sources": self.sources_used}


def to_qai(usd, qai_usd, lo=None, hi=None, round_to=1):
    """whole QAI for a USD amount, rounded up to `round_to`, clamped to [lo, hi]"""
    q = usd / qai_usd
    r = max(1, int(round_to or 1))
    q = int(math.ceil(q / r) * r)
    if lo is not None:
        q = max(q, int(lo))
    if hi is not None:
        q = min(q, int(hi))
    return max(q, 1)
