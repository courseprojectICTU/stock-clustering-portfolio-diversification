"""Export processed VN100 & SP100 ML artifacts into compact JSON bundles for Cloudflare Worker."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "webapp" / "src" / "data"

DATASETS = [
    {
        "key": "vn100",
        "label": "VN100 (HOSE)",
        "currency": "VND",
        "risk_free_rate": 0.045,
        "processed_dir": ROOT / "data" / "processed",
        "metadata_file": ROOT / "data" / "metadata" / "vn100_symbols.csv",
        "price_multiplier": 1.0,
    },
    {
        "key": "sp100",
        "label": "S&P 100 (US)",
        "currency": "USD",
        "risk_free_rate": 0.04,
        "processed_dir": ROOT / "data" / "processed_sp100",
        "metadata_file": ROOT / "data" / "metadata" / "sp100_symbols.csv",
        "price_multiplier": 1.0,
    },
]


def round_num(val: Any, digits: int = 4) -> float:
    return round(float(val), digits)


def build_dataset_bundle(cfg: dict[str, Any]) -> dict[str, Any]:
    proc: Path = cfg["processed_dir"]
    train_dir = proc / "train"
    test_dir = proc / "test"

    clusters_df = pd.read_csv(train_dir / "train_clusters_optimal.csv")
    mapping_df = pd.read_csv(train_dir / "cluster_icb_mapping.csv")
    meta_df = pd.read_csv(cfg["metadata_file"])
    corr_df = pd.read_csv(train_dir / "train_correlation_matrix.csv", index_col=0)
    dist_df = pd.read_csv(train_dir / "train_mantegna_distance_matrix.csv", index_col=0)
    test_ret_df = pd.read_csv(test_dir / "test_log_returns.csv", index_col=0)
    test_close_df = pd.read_csv(test_dir / "test_adj_close.csv", index_col=0)
    nb06 = json.loads((train_dir / "nb06_summary.json").read_text(encoding="utf-8"))
    nb07 = json.loads((train_dir / "nb07_stability_summary.json").read_text(encoding="utf-8"))
    nb08 = json.loads((test_dir / "nb08_summary.json").read_text(encoding="utf-8"))
    bt_df = pd.read_csv(test_dir / "nb08_backtest_metrics.csv")

    # Canonical symbol ordering follows correlation matrix
    symbols: list[str] = [str(s) for s in corr_df.columns.tolist()]
    sym_set = set(symbols)

    # Align matrices & test dataframes
    corr_df = corr_df.loc[symbols, symbols]
    dist_df = dist_df.loc[symbols, symbols]
    test_ret_df = test_ret_df[symbols].fillna(0.0)
    test_close_df = test_close_df[symbols]

    # Lookup tables
    cluster_by_sym = clusters_df.set_index("symbol")
    mapping_by_sym = mapping_df.set_index("symbol")
    meta_by_sym = meta_df.drop_duplicates("symbol").set_index("symbol")
    medoid_set = set(str(s) for s in nb08.get("medoid_representatives", []))
    maxsharpe_set = set(str(s) for s in nb08.get("maxsharpe_representatives", []))

    symbol_records: list[dict[str, Any]] = []
    for sym in symbols:
        c_row = cluster_by_sym.loc[sym]
        m_row = mapping_by_sym.loc[sym] if sym in mapping_by_sym.index else None
        meta_row = meta_by_sym.loc[sym] if sym in meta_by_sym.index else None
        last_price = float(test_close_df[sym].dropna().iloc[-1]) * float(cfg["price_multiplier"])
        sector_val = (
            str(m_row["icb_level1"])
            if m_row is not None and pd.notna(m_row["icb_level1"])
            else str(c_row["sector"])
        )
        sub_sector = (
            str(meta_row["sector"])
            if meta_row is not None and pd.notna(meta_row["sector"])
            else str(c_row["sector"])
        )
        symbol_records.append(
            {
                "symbol": sym,
                "clusterId": int(c_row["cluster_id"]),
                "sector": sector_val,
                "subSector": sub_sector,
                "group": str(c_row["group"]),
                "isMedoid": sym in medoid_set,
                "isMaxSharpe": sym in maxsharpe_set,
                "avgCorrToCluster": round_num(c_row["avg_corr_to_cluster"], 4),
                "annReturnTrain": round_num(c_row["ann_return_train"], 4),
                "annVolTrain": round_num(c_row["ann_vol_train"], 4),
                "sharpeTrain": round_num(c_row["sharpe_train"], 4),
                "lastClose": round_num(last_price, 2),
            }
        )

    # Cluster summaries
    cluster_ids = sorted(int(cid) for cid in clusters_df["cluster_id"].unique())
    cluster_info: list[dict[str, Any]] = []
    for cid in cluster_ids:
        sub = mapping_df[mapping_df["cluster_id"] == cid]
        sub_syms = [str(s) for s in sub["symbol"].tolist() if str(s) in sym_set]
        sector_counts = sub["icb_level1"].value_counts()
        dominant_sector = str(sector_counts.index[0]) if len(sector_counts) > 0 else "Khác"
        purity = float(sector_counts.iloc[0] / len(sub)) if len(sub) > 0 else 0.0
        medoid_sym = next((s for s in sub_syms if s in medoid_set), sub_syms[0] if sub_syms else "")
        cluster_info.append(
            {
                "clusterId": cid,
                "size": len(sub_syms),
                "medoid": medoid_sym,
                "dominantSector": dominant_sector,
                "purity": round_num(purity, 4),
                "symbols": sub_syms,
            }
        )

    # Compact matrices (array-of-arrays rounded to 4 decimals)
    corr_matrix = [[round_num(v, 4) for v in row] for row in corr_df.to_numpy()]
    dist_matrix = [[round_num(v, 4) for v in row] for row in dist_df.to_numpy()]

    # Compact test returns matrix: rows = dates, cols = symbols (4 decimals)
    test_dates = [str(d) for d in test_ret_df.index.tolist()]
    test_returns = [[round_num(v, 4) for v in row] for row in test_ret_df.to_numpy()]

    # Benchmark metrics from nb08_backtest_metrics.csv
    benchmarks: list[dict[str, Any]] = []
    for _, row in bt_df.iterrows():
        benchmarks.append(
            {
                "strategy": str(row.iloc[0]),
                "numStocks": int(row.iloc[1]),
                "cumulativeReturnPct": round_num(row.iloc[2], 2),
                "annualizedReturnPct": round_num(row.iloc[3], 2),
                "annualizedVolPct": round_num(row.iloc[4], 2),
                "sharpeRatio": round_num(row.iloc[5], 3),
                "maxDrawdownPct": round_num(row.iloc[6], 2),
            }
        )

    train_close_df = pd.read_csv(train_dir / "train_adj_close.csv", index_col=0)
    train_start = str(train_close_df.index[0])
    train_end = str(train_close_df.index[-1])

    return {
        "market": cfg["key"],
        "label": cfg["label"],
        "currency": cfg["currency"],
        "riskFreeRate": cfg["risk_free_rate"],
        "modelMeta": {
            "linkage": str(nb06.get("best_linkage", "ward")),
            "kOptimal": int(nb06.get("best_k", len(cluster_ids))),
            "silhouette": round_num(nb06["best_config_metrics"]["silhouette"], 4),
            "rhoIntra": round_num(nb06["best_config_metrics"]["rho_intra"], 4),
            "rhoInter": round_num(nb06["best_config_metrics"]["rho_inter"], 4),
            "deltaCorr": round_num(nb06["best_config_metrics"]["delta_corr"], 4),
            "meanInterPhaseAri": round_num(
                nb07["temporal_stability_ari"]["mean_inter_phase_ari"], 4
            ),
            "overallPurity": round_num(nb07["sector_alignment"]["overall_purity"], 4),
            "trainPeriod": f"{train_start} -> {train_end}",
            "testPeriod": f"{test_dates[0]} -> {test_dates[-1]}",
            "trainSessions": int(nb08.get("train_sessions", len(train_close_df))),
            "testSessions": int(nb08.get("test_sessions", len(test_dates))),
        },
        "symbols": symbols,
        "symbolsMeta": symbol_records,
        "clusters": cluster_info,
        "medoidRepresentatives": [str(s) for s in nb08.get("medoid_representatives", [])],
        "benchmarks": benchmarks,
        "corrMatrix": corr_matrix,
        "distMatrix": dist_matrix,
        "testDates": test_dates,
        "testReturns": test_returns,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for cfg in DATASETS:
        bundle = build_dataset_bundle(cfg)
        out_path = OUT_DIR / f"{cfg['key']}.json"
        payload = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
        out_path.write_text(payload, encoding="utf-8")
        size_kb = out_path.stat().st_size / 1024
        print(
            f"[OK] {cfg['key']}: {len(bundle['symbols'])} symbols, "
            f"{len(bundle['clusters'])} clusters, {len(bundle['testDates'])} test days "
            f"-> {out_path.name} ({size_kb:.1f} KB)"
        )


if __name__ == "__main__":
    main()
