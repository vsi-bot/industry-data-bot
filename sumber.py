"""Pengambil riwayat harian dari sumber gratis. Tiap fungsi mengembalikan {tanggal 'YYYY-MM-DD': nilai}."""
import datetime as dt, json, random, re, string, time
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}


def yahoo(simbol):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{simbol}",
                     params={"period1": 0, "period2": int(time.time()), "interval": "1d"}, headers=UA, timeout=40)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    ts = res.get("timestamp") or []
    cl = (res.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    out = {}
    for t, c in zip(ts, cl):
        d = dt.datetime.utcfromtimestamp(t)
        if c is not None and d.weekday() < 5:  # bar akhir pekan dari Yahoo bukan hari bursa
            out[d.strftime("%Y-%m-%d")] = round(float(c), 4)
    return out


def westmetall(field, dari=2008):
    """LME cash settlement harian; westmetall menampilkan satu tabel per tahun (sejak 2008)."""
    out = {}
    for th in range(dt.date.today().year, dari - 1, -1):
        r = requests.get("https://www.westmetall.com/en/markdaten.php",
                         params={"action": "table", "field": field, "year": th}, headers=UA, timeout=40)
        r.raise_for_status()
        out.update(_westmetall_tabel(r.text))
        time.sleep(0.4)
    return out


def _westmetall_tabel(html):
    out = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        sel = [re.sub(r"<[^>]+>", "", s).strip() for s in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(sel) < 2:
            continue
        try:
            tgl = dt.datetime.strptime(sel[0].rstrip("."), "%d. %B %Y").strftime("%Y-%m-%d")
            out[tgl] = float(sel[1].replace(",", ""))
        except ValueError:
            continue
    return out


def _tv_pesan(obj):
    s = json.dumps(obj, separators=(",", ":"))
    return f"~m~{len(s)}~m~{s}"


def tv(simbol, bar=5000):
    """Riwayat harian dari TradingView lewat websocket (tanpa akun)."""
    import websocket
    ws = websocket.create_connection("wss://data.tradingview.com/socket.io/websocket",
                                     header=["Origin: https://www.tradingview.com"], timeout=30)
    cs = "cs_" + "".join(random.choices(string.ascii_lowercase, k=12))
    kirim = lambda m, p: ws.send(_tv_pesan({"m": m, "p": p}))
    kirim("set_auth_token", ["unauthorized_user_token"])
    kirim("chart_create_session", [cs, ""])
    kirim("resolve_symbol", [cs, "sym_1", "=" + json.dumps({"symbol": simbol, "adjustment": "splits"})])
    kirim("create_series", [cs, "s1", "s1", "sym_1", "1D", bar, ""])
    out, batas = {}, time.time() + 45
    try:
        while time.time() < batas:
            raw = ws.recv()
            for bag in re.split(r"~m~\d+~m~", raw):
                if not bag:
                    continue
                if bag.startswith("~h~"):
                    ws.send(f"~m~{len(bag)}~m~{bag}")
                    continue
                try:
                    msg = json.loads(bag)
                except ValueError:
                    continue
                m = msg.get("m")
                if m in ("timescale_update", "du"):
                    for b in (msg["p"][1].get("s1") or {}).get("s", []):
                        v = b["v"]
                        out[dt.datetime.utcfromtimestamp(v[0]).strftime("%Y-%m-%d")] = round(float(v[4]), 4)
                elif m == "series_completed":
                    return out
                elif m in ("symbol_error", "series_error", "critical_error", "protocol_error"):
                    raise RuntimeError(f"{m}: {msg.get('p')}")
    finally:
        ws.close()
    if not out:
        raise RuntimeError("tidak ada data (waktu habis)")
    return out


AMBIL = {"yahoo": yahoo, "westmetall": westmetall, "tv": tv}
