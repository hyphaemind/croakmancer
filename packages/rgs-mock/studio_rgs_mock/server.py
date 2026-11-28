"""Local mock RGS for development (never used by production builds).

Serves the documented wallet API (https://stake-engine.com/docs/rgs/wallet) and the replay endpoint from a
game's real publish files: /wallet/play draws a lookup-table row by weight (as the RGS does) and returns
that row's book. Only loopback addresses are bound. Request logs never include session IDs.

    studio rgs-mock <id> [--port 8787] [--balance 1000]
    then open: http://localhost:5173/?sessionID=dev&rgs_url=127.0.0.1:8787&lang=en&currency=USD
    (use 127.0.0.1, not localhost: browsers may resolve localhost to ::1 while the mock binds IPv4)

Special session IDs for testing error paths:
    expired   -> /wallet/authenticate returns 400 ERR_VAL
    broke     -> balance starts at 0.20
    paused    -> /wallet/play returns 423
    social    -> currency XSC with socialCasino=true
Unfinished rounds: reload the page during a winning round; /wallet/authenticate then returns it (resume).
"""

from __future__ import annotations

import bisect
import json
import random
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from studio_math.publish_validator import iter_jsonl_zst

API = 1_000_000
BET_LEVELS = [int(x * API) for x in (0.1, 0.2, 0.4, 0.6, 0.8, 1, 1.2, 1.6, 2, 2.4, 3, 4, 5, 6, 8, 10, 12, 14, 16,
                                       18, 20, 25, 30, 35, 40, 45, 50, 75, 100)]
CACHE = Path(__file__).resolve().parents[3] / ".cache" / "rgs-mock"


class ModeBooks:
    """Random access to a mode's books via an uncompressed cache file and line offsets."""

    def __init__(self, game_id: str, publish: Path, mode: dict):
        self.name = mode["name"]
        self.cost = float(mode["cost"])
        rows = [tuple(int(x) for x in line.split(",")) for line in
                (publish / mode["weights"]).read_text(encoding="utf-8").splitlines() if line.strip()]
        self.ids = [r[0] for r in rows]
        self.cumulative = []
        total = 0
        for _, weight, _ in rows:
            total += weight
            self.cumulative.append(total)
        self.total = total
        cache = CACHE / game_id / f"{self.name}.jsonl"
        cache.parent.mkdir(parents=True, exist_ok=True)
        self.offsets: list[int] = []
        with cache.open("wb") as fh:
            for raw in iter_jsonl_zst(publish / mode["events"]):
                if raw.strip():
                    self.offsets.append(fh.tell())
                    fh.write(raw.rstrip(b"\r\n") + b"\n")
        self.cache = cache
        self.by_id = {}
        self.lock = threading.Lock()

    def book_at(self, i: int) -> dict:
        with self.lock, self.cache.open("rb") as fh:
            fh.seek(self.offsets[i])
            return json.loads(fh.readline())

    def draw(self, rng: random.Random) -> dict:
        i = bisect.bisect_right(self.cumulative, rng.randrange(self.total))
        return self.book_at(i)

    def by_event_id(self, event_id: int) -> dict | None:
        try:
            return self.book_at(self.ids.index(event_id))
        except ValueError:
            return None


class MockState:
    def __init__(self, spec, balance: float, seed: int | None = None):
        publish = spec.sdk_game_dir / "library" / "publish_files"
        index = json.loads((publish / "index.json").read_text(encoding="utf-8"))
        self.game_id = spec.id
        self.modes = {m["name"].lower(): ModeBooks(spec.id, publish, m) for m in index["modes"]}
        self.start_balance = int(balance * API)
        self.sessions: dict[str, dict] = {}
        self.rng = random.Random(seed)
        self.lock = threading.Lock()

    def session(self, sid: str) -> dict:
        if sid not in self.sessions:
            social = sid == "social"
            self.sessions[sid] = {
                "balance": int(0.2 * API) if sid == "broke" else self.start_balance,
                "currency": "XSC" if social else "USD",
                "social": social,
                "authenticated": False,
                "round": None,
                "pending_payout": 0,
                "next_bet": 1,
            }
        return self.sessions[sid]


def make_handler(state: MockState, origin_re: re.Pattern):
    class Handler(BaseHTTPRequestHandler):
        server_version = "studio-rgs-mock"

        def log_message(self, fmt, *args):  # never log query strings or bodies (session IDs)
            # Malformed requests are logged before `command`/`path` exist; never echo the raw request line.
            path = (getattr(self, "path", None) or "<unparsed>").split("?")[0]
            print(f"[rgs-mock] {getattr(self, 'command', None) or '-'} {path} -> {args[1] if len(args) > 1 else ''}")

        def _cors(self):
            origin = self.headers.get("Origin", "")
            if origin_re.match(origin):
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

        def _send(self, status: int, body: dict | None):
            payload = b"" if body is None else json.dumps(body).encode()
            self.send_response(status)
            self._cors()
            if body is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _err(self, status: int, code: str, message: str):
            self._send(status, {"error": code, "message": message})

        def do_OPTIONS(self):
            self._send(204, None)

        def do_GET(self):
            m = re.match(r"^/bet/replay/([^/]+)/([^/]+)/([^/]+)/([^/?]+)$", self.path)
            if not m:
                return self._send(404, None)
            mode = state.modes.get(m.group(3).lower())
            book = mode.by_event_id(int(m.group(4))) if mode and m.group(4).isdigit() else None
            if not book:
                return self._send(404, None)
            self._send(200, {"payoutMultiplier": book["payoutMultiplier"] / 100, "costMultiplier": mode.cost,
                             "state": book["events"]})

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, None)
            sid = body.get("sessionID")
            if not isinstance(sid, str) or not sid:
                return self._send(400, None)
            with state.lock:
                return self._route(sid, body)

        def _round_view(self, rnd):
            return {k: rnd[k] for k in ("betID", "amount", "payout", "payoutMultiplier", "active", "mode", "state")} | (
                {"event": rnd["event"]} if rnd.get("event") else {})

        def _route(self, sid: str, body: dict):
            s = state.session(sid)
            bal = lambda: {"amount": s["balance"], "currency": s["currency"]}  # noqa: E731
            if self.path == "/wallet/authenticate":
                if sid == "expired":
                    return self._err(400, "ERR_VAL", "session expired")
                s["authenticated"] = True
                resp = {
                    "balance": bal(),
                    "config": {
                        "minBet": BET_LEVELS[0], "maxBet": BET_LEVELS[-1], "stepBet": BET_LEVELS[0],
                        "defaultBetLevel": 1 * API, "betLevels": BET_LEVELS,
                        "gameModes": [{"mode": m.name, "costMultiplier": m.cost, "maxBet": BET_LEVELS[-1]}
                                      for m in state.modes.values()],
                        "user": {"id": "local-dev"},
                        "jurisdiction": {"socialCasino": s["social"], "disabledFullscreen": False,
                                         "disabledTurbo": False, "disabledSuperTurbo": False,
                                         "disabledAutoplay": False, "disabledSlamstop": False,
                                         "disabledSpacebar": False, "disabledBuyFeature": False,
                                         "displayNetPosition": False, "displayRTP": False,
                                         "displaySessionTimer": False, "minimumRoundDuration": 0},
                    },
                }
                if s["round"] and s["round"]["active"]:
                    resp["round"] = self._round_view(s["round"])
                return self._send(200, resp)
            if not s["authenticated"]:
                return self._err(400, "ERR_VAL", "session not authenticated")
            if self.path == "/wallet/balance":
                return self._send(200, {"balance": bal()})
            if self.path == "/wallet/play":
                if sid == "paused":
                    return self._send(423, None)
                amount, mode_name = body.get("amount"), str(body.get("mode", ""))
                mode = state.modes.get(mode_name.lower())
                if s["round"] and s["round"]["active"]:
                    return self._err(400, "ERR_VAL", "round already active")
                if not mode or not isinstance(amount, int) or amount not in BET_LEVELS:
                    return self._err(400, "ERR_VAL", "invalid amount or mode")
                debit = int(round(amount * mode.cost))
                if debit > s["balance"]:
                    return self._err(400, "ERR_IPB", "insufficient balance")
                book = mode.draw(state.rng)
                s["balance"] -= debit
                payout = amount * book["payoutMultiplier"] // 100
                rnd = {"betID": s["next_bet"], "amount": amount, "payout": payout,
                       "payoutMultiplier": book["payoutMultiplier"] / 100, "active": payout > 0,
                       "mode": mode.name, "state": book["events"], "event": None}
                s["next_bet"] += 1
                s["round"] = rnd if rnd["active"] else None
                s["pending_payout"] = payout
                return self._send(200, {"balance": bal(), "round": self._round_view(rnd)})
            if self.path == "/wallet/end-round":
                if not s["round"]:
                    return self._err(400, "ERR_VAL", "no active round")
                s["balance"] += s["pending_payout"]
                s["pending_payout"] = 0
                s["round"] = None
                return self._send(200, {"balance": bal()})
            if self.path == "/bet/event":
                value = body.get("event")
                if not isinstance(value, str) or not value or len(value.encode()) > 32:
                    return self._err(400, "ERR_VAL", "invalid event")
                if s["round"]:
                    s["round"]["event"] = value
                return self._send(200, {"event": value})
            return self._send(404, None)

    return Handler


def serve(spec, port: int = 8787, profile: str = "development", balance: float = 1000.0) -> None:
    publish = spec.sdk_game_dir / "library" / "publish_files"
    if not (publish / "index.json").exists():
        raise SystemExit(f"No publish files for {spec.id}; run `studio math {spec.id} --profile {profile}` first.")
    state = MockState(spec, balance)
    origin_re = re.compile(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state, origin_re))
    modes = ", ".join(f"{m.name} ({len(m.offsets):,} books)" for m in state.modes.values())
    print(f"[rgs-mock] {spec.id}: {modes}")
    print(f"[rgs-mock] listening on http://127.0.0.1:{port}  (launch with rgs_url=127.0.0.1:{port}); Ctrl+C to stop")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
