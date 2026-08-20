"""G021 direct COIN-M forced-flow transmission into USD-M.

All thresholds and policy choices are causal. Only B33 DEVELOPMENT through 2023
is accepted. The module deliberately exposes intermediate event tables so tests
can verify timestamp, deduplication and training-cutoff invariants.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Iterable, Mapping

import numpy as np
import pandas as pd


BAR_MS = 300_000
DAY_MS = 86_400_000
SYMBOLS_CM = (
    "BTCUSD_PERP", "ETHUSD_PERP", "BNBUSD_PERP", "SOLUSD_PERP", "XRPUSD_PERP",
    "ADAUSD_PERP", "DOGEUSD_PERP", "LINKUSD_PERP", "AVAXUSD_PERP", "LTCUSD_PERP",
)
SYMBOLS_UM = tuple(symbol.replace("USD_PERP", "USDT") for symbol in SYMBOLS_CM)
BROAD_SYMBOLS_UM = (
    "AAVEUSDT", "ADAUSDT", "ALGOUSDT", "APEUSDT", "APTUSDT", "ATOMUSDT",
    "AVAXUSDT", "AXSUSDT", "BCHUSDT", "BNBUSDT", "BTCUSDT", "DOGEUSDT",
    "DOTUSDT", "EGLDUSDT", "EOSUSDT", "ETCUSDT", "ETHUSDT", "FILUSDT",
    "FTMUSDT", "GMTUSDT", "LINKUSDT", "LTCUSDT", "MANAUSDT", "MATICUSDT",
    "NEARUSDT", "OPUSDT", "ROSEUSDT", "RUNEUSDT", "SANDUSDT", "SOLUSDT",
    "UNIUSDT", "XLMUSDT", "XRPUSDT",
)


@dataclass(frozen=True)
class Config:
    history_bars: int = 30 * 288
    minimum_history_fraction: float = 0.70
    impulse_bars: int = 12
    liquidation_quantile: float = 0.99
    price_quantile: float = 0.95
    volume_quantile: float = 0.90
    oi_quantile: float = 0.20
    cooldown_bars: int = 12 * 12
    purge_bars: int = 3 * 288
    minimum_training_bars: int = 60 * 288
    test_bars: int = 30 * 288
    minimum_policy_trades: int = 20
    holding_bars: tuple[int, ...] = (4 * 12, 12 * 12, 24 * 12, 72 * 12)
    stop_fraction: float = 0.15
    cost_round_trip: float = 42e-4
    stress_round_trip: float = 84e-4
    slice_fraction: float = 0.10
    max_gross: float = 0.40
    seed: int = 20260807


def _guard_development(root: Path) -> Path:
    resolved = Path(root).resolve()
    if resolved.name.lower() != "development":
        raise ValueError("G021 accepts only the B33 DEVELOPMENT directory")
    return resolved


def load_usdm_panel(root: Path) -> dict[str, np.ndarray]:
    root = _guard_development(root)
    files = {path.stem: path for path in root.glob("*.npz")}
    if set(files) != set(SYMBOLS_UM):
        raise ValueError("G021 expected the frozen ten-symbol DEVELOPMENT intersection")
    first_ms = np.datetime64("2023-06-25T00:00:00", "ms").astype(np.int64)
    last_ms = np.datetime64("2024-01-01T00:00:00", "ms").astype(np.int64)
    fields = {name: [] for name in ("open", "high", "low", "close", "quote_volume", "open_interest", "mark")}
    funding = []
    grid = None
    for symbol in SYMBOLS_UM:
        with np.load(files[symbol], allow_pickle=False) as z:
            if grid is None:
                full_grid = np.asarray(z["grid_ms"], np.int64)
                keep = (full_grid >= first_ms) & (full_grid < last_ms)
                grid = full_grid[keep]
            elif not np.array_equal(np.asarray(z["grid_ms"], np.int64)[keep], grid):
                raise ValueError("B33 symbol grids differ")
            for name in fields:
                fields[name].append(np.asarray(z[name], float)[keep])
            f = np.zeros(len(grid), float)
            times = np.asarray(z["funding_time_ms"], np.int64)
            rates = np.asarray(z["funding_rate"], float)
            chosen = (times >= first_ms) & (times < last_ms)
            indices = np.searchsorted(grid, times[chosen], side="right") - 1
            valid = (indices >= 0) & (indices < len(grid))
            np.add.at(f, indices[valid], rates[chosen][valid])
            funding.append(f)
    assert grid is not None and int(grid[-1]) < last_ms
    return {
        "grid_ms": grid,
        "symbols": np.array(SYMBOLS_UM),
        **{name: np.column_stack(values) for name, values in fields.items()},
        "funding": np.column_stack(funding),
    }


def _map_rows(grid: np.ndarray, event_ms: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    indices = np.searchsorted(grid, event_ms)
    valid = (indices >= 0) & (indices < len(grid))
    exact = np.zeros(len(indices), bool)
    exact[valid] = grid[indices[valid]] == event_ms[valid]
    return indices, valid & exact


def _utc_milliseconds(values: pd.Series) -> np.ndarray:
    """Normalize pandas 2/3 datetime units explicitly instead of assuming ns."""
    parsed = pd.to_datetime(values, utc=True)
    return parsed.to_numpy(dtype="datetime64[ms]").astype(np.int64)


def _broad_kind_root(broad_root: Path | Mapping[str, Path], kind: str) -> Path:
    if isinstance(broad_root, Mapping):
        return Path(broad_root[kind])
    return Path(broad_root) / kind


def load_broad_usdm_panel(
    b33_root: Path, broad_root: Path | Mapping[str, Path]
) -> dict[str, np.ndarray]:
    base = load_usdm_panel(b33_root)
    grid = np.asarray(base["grid_ms"], np.int64)
    shape = (len(grid), len(BROAD_SYMBOLS_UM))
    fields = {name: np.full(shape, np.nan) for name in ("open", "high", "low", "close", "quote_volume", "open_interest")}
    funding = np.zeros(shape, float)
    base_lookup = {str(symbol): index for index, symbol in enumerate(base["symbols"])}
    for destination, symbol in enumerate(BROAD_SYMBOLS_UM):
        if symbol in base_lookup:
            source = base_lookup[symbol]
            for name in fields:
                fields[name][:, destination] = base[name][:, source]
            funding[:, destination] = base["funding"][:, source]
            continue
        for path in sorted((_broad_kind_root(broad_root, "klines") / symbol).glob("2023-*.csv")):
            frame = pd.read_csv(path).drop_duplicates(subset=["open_time"], keep="last")
            event_ms = frame["open_time"].to_numpy(np.int64)
            indices, valid = _map_rows(grid, event_ms)
            for name, column in (("open", "open"), ("high", "high"), ("low", "low"), ("close", "close"), ("quote_volume", "quote_volume")):
                fields[name][indices[valid], destination] = frame[column].to_numpy(float)[valid]
        for path in sorted((_broad_kind_root(broad_root, "metrics") / symbol).glob("2023-*.csv")):
            frame = pd.read_csv(path).drop_duplicates(subset=["create_time"], keep="last")
            event_ms = _utc_milliseconds(frame["create_time"])
            indices, valid = _map_rows(grid, event_ms)
            fields["open_interest"][indices[valid], destination] = frame["sum_open_interest"].to_numpy(float)[valid]
        for path in sorted((_broad_kind_root(broad_root, "funding") / symbol).glob("2023-*.csv")):
            frame = pd.read_csv(path).drop_duplicates(subset=["calc_time"], keep="last")
            event_ms = frame["calc_time"].to_numpy(np.int64)
            indices = np.searchsorted(grid, event_ms, side="right") - 1
            valid = (indices >= 0) & (indices < len(grid))
            np.add.at(funding[:, destination], indices[valid], frame["last_funding_rate"].to_numpy(float)[valid])
    if not np.array_equal(np.asarray(BROAD_SYMBOLS_UM), np.asarray(sorted(BROAD_SYMBOLS_UM))):
        raise ValueError("broad symbols must remain in frozen sorted order")
    coverage = np.isfinite(fields["close"]).mean(axis=0)
    if np.any(coverage < 0.95):
        missing = [BROAD_SYMBOLS_UM[i] for i in np.flatnonzero(coverage < 0.95)]
        raise ValueError(f"unexpected broad price coverage below 95%: {missing}")
    return {"grid_ms": grid, "symbols": np.array(BROAD_SYMBOLS_UM), **fields, "funding": funding}


def load_liquidations(raw_root: Path, manifest: dict, grid_ms: np.ndarray) -> dict[str, np.ndarray | int]:
    raw_root = Path(raw_root)
    n_bars, n_symbols = len(grid_ms), len(SYMBOLS_CM)
    quantity = np.full((n_bars, n_symbols, 2), np.nan, float)  # BUY, SELL
    available = np.zeros((n_bars, n_symbols), bool)
    duplicates = rows = 0
    first = int(grid_ms[0])
    for item in manifest["objects"]:
        if item["status"] != "VERIFIED":
            continue
        symbol = str(item["symbol"])
        if symbol not in SYMBOLS_CM:
            raise ValueError("manifest symbol outside frozen contract")
        day = np.datetime64(item["date"], "D")
        if day >= np.datetime64("2024-01-01"):
            raise ValueError("manifest attempts to open 2024+")
        symbol_index = SYMBOLS_CM.index(symbol)
        start_ms = day.astype("datetime64[ms]").astype(np.int64)
        lo = int(np.searchsorted(grid_ms, start_ms))
        hi = int(np.searchsorted(grid_ms, start_ms + DAY_MS))
        if lo >= hi:
            continue
        available[lo:hi, symbol_index] = True
        quantity[lo:hi, symbol_index, :] = 0.0
        path = raw_root / symbol / f"{item['date']}.csv"
        frame = pd.read_csv(path)
        before = len(frame)
        frame = frame.drop_duplicates()
        duplicates += before - len(frame)
        rows += len(frame)
        if frame.empty:
            continue
        event_ms = frame["time"].to_numpy(np.int64)
        bucket = (event_ms - first) // BAR_MS
        side = frame["side"].map({"BUY": 0, "SELL": 1}).to_numpy()
        fill = frame["last_fill_quantity"].to_numpy(float)
        valid = (bucket >= lo) & (bucket < hi) & np.isfinite(fill) & pd.notna(side)
        np.add.at(quantity, (bucket[valid].astype(int), np.full(valid.sum(), symbol_index), side[valid].astype(int)), fill[valid])
    return {"quantity": quantity, "available": available, "duplicates_removed": duplicates, "rows_kept": rows}


def load_broad_liquidations(g021_root: Path, g021_manifest: dict,
                            broad_root: Path | Mapping[str, Path],
                            broad_manifest: dict, panel: dict[str, np.ndarray]) -> dict[str, np.ndarray | int]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    symbols = tuple(map(str, panel["symbols"]))
    quantity = np.full((len(grid), len(symbols), 2), np.nan, float)
    available = np.zeros((len(grid), len(symbols)), bool)
    duplicates = rows = 0
    first = int(grid[0])

    sources = []
    for item in g021_manifest["objects"]:
        if item["status"] == "VERIFIED":
            um_symbol = str(item["symbol"]).replace("USD_PERP", "USDT")
            sources.append((um_symbol, str(item["date"]), Path(g021_root) / item["symbol"] / f"{item['date']}.csv"))
    for item in broad_manifest["objects"]:
        if item["kind"] == "liquidation" and item["status"] == "VERIFIED":
            sources.append((str(item["symbol"]), str(item["period"]),
                            _broad_kind_root(broad_root, "liquidation") /
                            item["symbol"] / f"{item['period']}.csv"))

    for symbol, day_text, path in sources:
        if symbol not in symbols:
            continue
        day = np.datetime64(day_text, "D")
        if day >= np.datetime64("2024-01-01"):
            raise ValueError("broad liquidation attempted 2024+")
        symbol_index = symbols.index(symbol)
        start_ms = day.astype("datetime64[ms]").astype(np.int64)
        lo, hi = int(np.searchsorted(grid, start_ms)), int(np.searchsorted(grid, start_ms + DAY_MS))
        if lo >= hi:
            continue
        available[lo:hi, symbol_index] = True
        quantity[lo:hi, symbol_index, :] = 0.0
        frame = pd.read_csv(path)
        before = len(frame)
        frame = frame.drop_duplicates()
        duplicates += before - len(frame)
        rows += len(frame)
        if frame.empty:
            continue
        bucket = (frame["time"].to_numpy(np.int64) - first) // BAR_MS
        side = frame["side"].map({"BUY": 0, "SELL": 1}).to_numpy()
        fill = frame["last_fill_quantity"].to_numpy(float)
        valid = (bucket >= lo) & (bucket < hi) & np.isfinite(fill) & pd.notna(side)
        np.add.at(quantity, (bucket[valid].astype(int), np.full(valid.sum(), symbol_index), side[valid].astype(int)), fill[valid])
    return {"quantity": quantity, "available": available, "duplicates_removed": duplicates, "rows_kept": rows}


def _rolling_sum(values: np.ndarray, window: int, minimum: int | None = None) -> np.ndarray:
    return pd.Series(values).rolling(window, min_periods=minimum or window).sum().to_numpy()


def _past_quantile(values: np.ndarray, window: int, minimum: int, quantile: float) -> np.ndarray:
    return pd.Series(values).shift(1).rolling(window, min_periods=minimum).quantile(quantile).to_numpy()


def build_events(panel: dict[str, np.ndarray], liquidation: dict[str, np.ndarray | int], config: Config) -> tuple[list[dict], list[dict], dict]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    close, open_, high, low = (np.asarray(panel[name], float) for name in ("close", "open", "high", "low"))
    volume, oi = np.asarray(panel["quote_volume"], float), np.asarray(panel["open_interest"], float)
    quantity = np.asarray(liquidation["quantity"], float)
    bars, names = close.shape
    raw = []
    price_raw = []
    min_history = int(config.history_bars * config.minimum_history_fraction)
    price_pulse = np.zeros((bars, names, 2), bool)

    for symbol in range(names):
        with np.errstate(divide="ignore", invalid="ignore"):
            ret = np.full(bars, np.nan)
            ret[config.impulse_bars - 1:] = close[config.impulse_bars - 1:, symbol] / open_[:bars - config.impulse_bars + 1, symbol] - 1
            log_oi = np.where(oi[:, symbol] > 0, np.log(oi[:, symbol]), np.nan)
            oi_change = np.full(bars, np.nan)
            oi_change[config.impulse_bars:] = log_oi[config.impulse_bars:] - log_oi[:-config.impulse_bars]
        vol = _rolling_sum(volume[:, symbol], config.impulse_bars)
        abs_ret = np.abs(ret)
        ret_threshold = _past_quantile(abs_ret, config.history_bars, min_history, config.price_quantile)
        vol_threshold = _past_quantile(vol, config.history_bars, min_history, config.volume_quantile)
        oi_threshold = _past_quantile(oi_change, config.history_bars, min_history, config.oi_quantile)
        range_high = pd.Series(high[:, symbol]).rolling(config.impulse_bars, min_periods=config.impulse_bars).max().to_numpy()
        range_low = pd.Series(low[:, symbol]).rolling(config.impulse_bars, min_periods=config.impulse_bars).min().to_numpy()
        for side_index, forced_direction in ((0, 1), (1, -1)):
            liq = _rolling_sum(quantity[:, symbol, side_index], config.impulse_bars)
            liq_threshold = _past_quantile(liq, config.history_bars, min_history, config.liquidation_quantile)
            price_mask = (
                (forced_direction * ret > 0) & (abs_ret >= ret_threshold) & (vol >= vol_threshold)
                & np.isfinite(ret_threshold) & np.isfinite(vol_threshold)
            )
            price_pulse[:, symbol, side_index] = price_mask
            forced_mask = (
                price_mask & (liq > np.maximum(liq_threshold, 0)) & (oi_change <= oi_threshold)
                & np.isfinite(liq_threshold) & np.isfinite(oi_threshold)
            )
            for t in np.flatnonzero(price_mask):
                if t + 2 >= bars:
                    continue
                price_raw.append({
                    "bar": int(t), "entry_bar": int(t + 2), "symbol": symbol,
                    "forced_direction": forced_direction, "side_index": side_index,
                    "intensity": float(abs_ret[t] / max(ret_threshold[t], 1e-12) * vol[t] / max(vol_threshold[t], 1e-12)),
                    "range_high": float(range_high[t]), "range_low": float(range_low[t]),
                })
            for t in np.flatnonzero(forced_mask):
                if t + 2 >= bars:
                    continue
                raw.append({
                    "bar": int(t), "entry_bar": int(t + 2), "symbol": symbol,
                    "forced_direction": forced_direction, "side_index": side_index,
                    "intensity": float(
                        liq[t] / max(liq_threshold[t], 1e-12)
                        * abs_ret[t] / max(ret_threshold[t], 1e-12)
                        * vol[t] / max(vol_threshold[t], 1e-12)
                    ),
                    "range_high": float(range_high[t]), "range_low": float(range_low[t]),
                })

    def decorate(events: list[dict], pulse: np.ndarray) -> list[dict]:
        decorated = []
        last_seen: dict[tuple[int, int], int] = {}
        for event in sorted(events, key=lambda item: (item["bar"], item["symbol"], item["side_index"])):
            key = (event["symbol"], event["side_index"])
            if event["bar"] - last_seen.get(key, -10**9) < config.cooldown_bars:
                continue
            last_seen[key] = event["bar"]
            t, symbol, side_index = event["bar"], event["symbol"], event["side_index"]
            lo_bar = max(0, t - config.impulse_bars + 1)
            systemic = int(np.any(pulse[lo_bar:t + 1, :, side_index], axis=0).sum())
            direction = event["forced_direction"]
            counter = direction * (close[t + 1, symbol] / open_[t + 1, symbol] - 1) < 0
            span = event["range_high"] - event["range_low"]
            if direction > 0:
                displaced = (event["range_high"] - close[t + 1, symbol]) / max(span, 1e-12) >= 0.25
            else:
                displaced = (close[t + 1, symbol] - event["range_low"]) / max(span, 1e-12) >= 0.25
            absorption = bool(counter and displaced)
            event = dict(event)
            event["systemic"] = systemic
            event["absorption"] = absorption
            event["morphology"] = f"{'SYSTEMIC' if systemic >= 2 else 'IDIO'}_{'ABSORB' if absorption else 'FLOW'}"
            event["day_ms"] = int((grid[event["entry_bar"]] // DAY_MS) * DAY_MS)
            decorated.append(event)
        return decorated

    forced_events = decorate(raw, price_pulse)
    price_events = decorate(price_raw, price_pulse)
    diagnostic = {
        "forced_events_after_cooldown": len(forced_events),
        "price_events_after_cooldown": len(price_events),
        "duplicates_removed": int(liquidation["duplicates_removed"]),
        "liquidation_rows_kept": int(liquidation["rows_kept"]),
    }
    return forced_events, price_events, diagnostic


def event_return(event: dict, action: str, holding_bars: int, panel: dict[str, np.ndarray], cost: float, config: Config) -> float:
    symbol, entry = int(event["symbol"]), int(event["entry_bar"])
    side = int(event["forced_direction"]) * (1 if action == "FOLLOW" else -1)
    open_, high, low = (np.asarray(panel[name], float) for name in ("open", "high", "low"))
    funding = np.asarray(panel["funding"], float)
    exit_bar = entry + holding_bars
    if exit_bar >= len(open_) or not np.isfinite(open_[entry, symbol]) or open_[entry, symbol] <= 0:
        return -1.0
    entry_price = float(open_[entry, symbol])
    stop = entry_price * (1 - config.stop_fraction if side > 0 else 1 + config.stop_fraction)
    exit_price = float(open_[exit_bar, symbol]) if np.isfinite(open_[exit_bar, symbol]) else np.nan
    resolved = exit_bar
    for bar in range(entry, exit_bar):
        if not np.isfinite((open_[bar, symbol], high[bar, symbol], low[bar, symbol])).all():
            return -1.0
        if side > 0 and low[bar, symbol] <= stop:
            exit_price = min(stop, float(open_[bar, symbol]))
            resolved = bar
            break
        if side < 0 and high[bar, symbol] >= stop:
            exit_price = max(stop, float(open_[bar, symbol]))
            resolved = bar
            break
    if not np.isfinite(exit_price) or exit_price <= 0:
        return -1.0
    funding_cost = side * float(np.nansum(funding[entry:resolved + 1, symbol]))
    return float(side * (exit_price / entry_price - 1) - cost - funding_cost)


def _nonoverlap_returns(events: Iterable[dict], action: str, holding: int, panel: dict[str, np.ndarray], cost: float, config: Config, resolved_before: int) -> np.ndarray:
    out = []
    last_exit: dict[int, int] = {}
    for event in sorted(events, key=lambda item: item["entry_bar"]):
        symbol, entry = int(event["symbol"]), int(event["entry_bar"])
        if entry <= last_exit.get(symbol, -1) or entry + holding >= resolved_before:
            continue
        out.append(event_return(event, action, holding, panel, cost, config))
        last_exit[symbol] = entry + holding
    return np.asarray(out, float)


def _bootstrap_lower_mean_log(returns: np.ndarray, seed: int) -> float:
    values = np.log(np.maximum(1 + np.asarray(returns, float), 1e-12))
    if len(values) < 2:
        return -np.inf
    rng = np.random.default_rng(seed)
    block = min(5, len(values))
    means = np.empty(1000)
    for i in range(len(means)):
        sample = []
        while len(sample) < len(values):
            start = int(rng.integers(0, max(1, len(values) - block + 1)))
            sample.extend(values[start:start + block])
        means[i] = np.mean(sample[:len(values)])
    return float(np.quantile(means, 0.20))


def learn_schedule(forced_events: list[dict], price_events: list[dict], panel: dict[str, np.ndarray], config: Config) -> tuple[list[dict], list[dict], list[dict]]:
    bars = len(panel["grid_ms"])
    first_test = config.minimum_training_bars + config.purge_bars
    schedule: list[dict] = []
    price_schedule: list[dict] = []
    windows = []
    for window_id, start in enumerate(range(first_test, bars, config.test_bars)):
        stop = min(start + config.test_bars, bars)
        train_stop = start - config.purge_bars
        training = [event for event in forced_events if event["entry_bar"] < train_stop]
        mapping = {}
        for morphology in ("SYSTEMIC_ABSORB", "SYSTEMIC_FLOW", "IDIO_ABSORB", "IDIO_FLOW"):
            group = [event for event in training if event["morphology"] == morphology]
            choices = []
            for action in ("FOLLOW", "FADE"):
                for holding in config.holding_bars:
                    returns = _nonoverlap_returns(group, action, holding, panel, config.cost_round_trip, config, train_stop)
                    lower = _bootstrap_lower_mean_log(returns, config.seed + window_id * 101 + holding + (0 if action == "FOLLOW" else 1))
                    mean_log = float(np.mean(np.log(np.maximum(1 + returns, 1e-12)))) if len(returns) else -np.inf
                    choices.append({"action": action, "holding_bars": holding, "trades": len(returns), "mean_log": mean_log, "lower80": lower})
            eligible = [choice for choice in choices if choice["trades"] >= config.minimum_policy_trades and choice["lower80"] > 0]
            mapping[morphology] = max(eligible, key=lambda item: item["mean_log"]) if eligible else None

        intensity_thresholds = {}
        for symbol in range(len(panel["symbols"])):
            values = [event["intensity"] for event in training if event["symbol"] == symbol]
            intensity_thresholds[symbol] = float(np.quantile(values, 0.90)) if len(values) >= 5 else np.inf
        test_events = [event for event in forced_events if start <= event["entry_bar"] < stop]
        for event in test_events:
            policy = mapping[event["morphology"]]
            if policy is None or event["entry_bar"] + policy["holding_bars"] >= bars:
                continue
            schedule.append({
                **event, "window_id": window_id, "action": policy["action"],
                "holding_bars": policy["holding_bars"],
                "side": event["forced_direction"] * (1 if policy["action"] == "FOLLOW" else -1),
                "aggressive": bool(event["intensity"] >= intensity_thresholds[event["symbol"]]),
            })

        train_price = [event for event in price_events if event["entry_bar"] < train_stop]
        forced_rate = min(1.0, len(training) / max(len(train_price), 1))
        for event in [item for item in price_events if start <= item["entry_bar"] < stop]:
            digest = sha256(f"{config.seed}:{event['entry_bar']}:{event['symbol']}:{event['side_index']}".encode()).digest()
            uniform = int.from_bytes(digest[:8], "big") / 2**64
            policy = mapping[event["morphology"]]
            if uniform >= forced_rate or policy is None or event["entry_bar"] + policy["holding_bars"] >= bars:
                continue
            price_schedule.append({
                **event, "window_id": window_id, "action": policy["action"],
                "holding_bars": policy["holding_bars"],
                "side": event["forced_direction"] * (1 if policy["action"] == "FOLLOW" else -1),
                "aggressive": False,
            })
        windows.append({
            "window_id": window_id, "start_bar": start, "stop_bar": stop,
            "start_ms": int(panel["grid_ms"][start]), "stop_ms": int(panel["grid_ms"][stop - 1]),
            "training_events": len(training), "test_events": len(test_events),
            "selected_events": sum(item["window_id"] == window_id for item in schedule),
            "price_control_events": sum(item["window_id"] == window_id for item in price_schedule),
            "mapping": mapping,
        })
    return schedule, price_schedule, windows


def replay(schedule: list[dict], panel: dict[str, np.ndarray], config: Config, round_trip_cost: float, delay_bars: int = 0, invert: bool = False) -> dict[str, object]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    open_, high, low, close = (np.asarray(panel[name], float) for name in ("open", "high", "low", "close"))
    funding = np.asarray(panel["funding"], float)
    by_entry: dict[int, list[dict]] = {}
    for original in schedule:
        event = dict(original)
        event["entry_bar"] += delay_bars
        event["side"] *= -1 if invert else 1
        if event["entry_bar"] + event["holding_bars"] < len(grid):
            by_entry.setdefault(event["entry_bar"], []).append(event)
    equity = 1.0
    curve = np.ones(len(grid), float)
    active: list[dict] = []
    trades = []
    missed = 0
    one_way = round_trip_cost / 2
    first_signal = min(by_entry, default=len(grid) - 1)
    for bar in range(first_signal, len(grid)):
        # Time exits occur at the open before new entries.
        remaining = []
        for position in active:
            symbol = position["symbol"]
            if bar >= position["exit_bar"]:
                px = open_[bar, symbol]
                if not np.isfinite(px) or px <= 0:
                    pnl = -position["notional"]
                    reason = "MISSING"
                else:
                    pnl = position["side"] * position["quantity"] * (px - position["mark"]) - one_way * position["notional"]
                    reason = "TIME"
                equity += pnl
                position["pnl"] += pnl
                position["exit_reason"] = reason
                position["net_return"] = position["pnl"] / position["notional"]
                trades.append(position)
            else:
                remaining.append(position)
        active = remaining

        for event in by_entry.get(bar, []):
            if any(position["symbol"] == event["symbol"] for position in active):
                missed += 1
                continue
            gross = sum(position["notional"] for position in active)
            room = max(0.0, config.max_gross * equity - gross)
            notional = min(config.slice_fraction * equity, room)
            px = open_[bar, event["symbol"]]
            if notional <= 0 or not np.isfinite(px) or px <= 0:
                missed += 1
                continue
            entry_cost = one_way * notional
            equity -= entry_cost
            side = int(event["side"])
            active.append({
                **event, "notional": notional, "quantity": notional / px,
                "entry_price": float(px), "mark": float(px), "pnl": -entry_cost,
                "exit_bar": bar + int(event["holding_bars"]),
                "stop_price": float(px * (1 - config.stop_fraction if side > 0 else 1 + config.stop_fraction)),
            })

        remaining = []
        for position in active:
            symbol, side = position["symbol"], position["side"]
            values = (open_[bar, symbol], high[bar, symbol], low[bar, symbol], close[bar, symbol])
            if not np.isfinite(values).all():
                pnl = -position["notional"]
                equity += pnl
                position["pnl"] += pnl
                position["exit_reason"] = "MISSING"
                position["net_return"] = position["pnl"] / position["notional"]
                trades.append(position)
                continue
            stopped = (side > 0 and low[bar, symbol] <= position["stop_price"]) or (side < 0 and high[bar, symbol] >= position["stop_price"])
            if stopped:
                fill = min(position["stop_price"], open_[bar, symbol]) if side > 0 else max(position["stop_price"], open_[bar, symbol])
                pnl = side * position["quantity"] * (fill - position["mark"]) - one_way * position["notional"]
                equity += pnl
                position["pnl"] += pnl
                position["exit_reason"] = "CATASTROPHIC_STOP"
                position["net_return"] = position["pnl"] / position["notional"]
                trades.append(position)
                continue
            pnl = side * position["quantity"] * (close[bar, symbol] - position["mark"])
            funding_pnl = -side * position["notional"] * funding[bar, symbol]
            equity += pnl + funding_pnl
            position["pnl"] += pnl + funding_pnl
            position["mark"] = float(close[bar, symbol])
            remaining.append(position)
        active = remaining
        curve[bar] = equity
        if equity <= 0:
            curve[bar:] = equity
            break
    if active:
        bar = len(grid) - 1
        for position in active:
            symbol, side = position["symbol"], position["side"]
            px = close[bar, symbol]
            pnl = -position["notional"] if not np.isfinite(px) else side * position["quantity"] * (px - position["mark"]) - one_way * position["notional"]
            equity += pnl
            position["pnl"] += pnl
            position["exit_reason"] = "END_OF_DATA"
            position["net_return"] = position["pnl"] / position["notional"]
            trades.append(position)
        curve[-1] = equity
    return {"equity_5m": curve, "trades": trades, "missed_signals": missed, "first_signal_bar": first_signal}


def daily_returns(result: dict[str, object], panel: dict[str, np.ndarray], start_bar: int) -> tuple[np.ndarray, np.ndarray]:
    grid = np.asarray(panel["grid_ms"], np.int64)
    curve = np.asarray(result["equity_5m"], float)
    days = (grid // DAY_MS) * DAY_MS
    unique, indices = np.unique(days, return_index=True)
    ends = np.r_[indices[1:] - 1, len(days) - 1]
    daily_equity = curve[ends]
    start_day = int((grid[start_bar] // DAY_MS) * DAY_MS)
    chosen = unique >= start_day
    daily_equity = daily_equity[chosen]
    unique = unique[chosen]
    returns = np.zeros(len(daily_equity), float)
    if len(returns) > 1:
        returns[1:] = daily_equity[1:] / daily_equity[:-1] - 1
    return unique.astype(np.int64), returns


def metrics(returns: np.ndarray, trades: list[dict] | None = None) -> dict[str, object]:
    values = np.asarray(returns, float)
    equity = np.cumprod(np.maximum(1 + values, 1e-12))
    peak = np.maximum.accumulate(equity)
    years = len(values) / 365
    tail = np.sort(values)[:max(1, int(np.ceil(0.05 * len(values))))]
    half = len(values) // 2
    trade_returns = np.array([item["net_return"] for item in trades or []], float)
    aggressive = np.array([item["net_return"] for item in trades or [] if item.get("aggressive")], float)
    positive = values[values > 0].sum()
    negative = -values[values < 0].sum()
    return {
        "days": len(values), "final_equity_multiple": float(equity[-1]) if len(equity) else 1.0,
        "geometric_annual_pct": float((equity[-1] ** (1 / years) - 1) * 100) if years > 0 and equity[-1] > 0 else -100.0,
        "arithmetic_annual_pct": float(values.mean() * 365 * 100) if len(values) else 0.0,
        "sharpe": float(values.mean() / values.std() * np.sqrt(365)) if len(values) and values.std() else 0.0,
        "max_drawdown_pct": float(np.max(1 - equity / peak) * 100) if len(equity) else 0.0,
        "es95_daily_pct": float(tail.mean() * 100) if len(tail) else 0.0,
        "worst_day_pct": float(values.min() * 100) if len(values) else 0.0,
        "profit_factor": float(positive / negative) if negative > 0 else None,
        "first_half_multiple": float(np.prod(np.maximum(1 + values[:half], 1e-12))) if half else 1.0,
        "second_half_multiple": float(np.prod(np.maximum(1 + values[half:], 1e-12))) if len(values) - half else 1.0,
        "trades": len(trade_returns),
        "mean_trade_net_pct": float(trade_returns.mean() * 100) if len(trade_returns) else None,
        "median_trade_net_pct": float(np.median(trade_returns) * 100) if len(trade_returns) else None,
        "win_rate": float(np.mean(trade_returns > 0)) if len(trade_returns) else None,
        "aggressive_trades": len(aggressive),
        "aggressive_mean_net_pct": float(aggressive.mean() * 100) if len(aggressive) else None,
    }
