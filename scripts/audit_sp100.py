"""Kiểm tra nhanh chất lượng dữ liệu S&P 100 vừa cào trong data/raw_sp100/.

Cách chạy:
    python scripts/audit_sp100.py
Kết quả in ra: số file, số phiên trung bình/min/max, các mã thiếu dữ liệu nghiêm trọng,
và thông tin chi tiết của vài mã đại diện (kể cả mã tên đặc biệt BRK.B).

Lưu ý mục tiêu: tương đồng với tiêu chuẩn VN100, mỗi cổ phiếu cần phủ >= 90%
số phiên giao dịch chung của toàn bộ 101 mã trong cửa sổ 2022-01-01 đến 2026-10-23.
"""

import statistics
import sys
from pathlib import Path

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw_sp100"


def main():
    files = sorted(RAW_DIR.glob("*.csv"))
    print(f"SỐ FILE: {len(files)}")

    if not files:
        print("Chưa có dữ liệu nào trong data/raw_sp100/. Hãy chạy python scripts/crawl_sp100.py trước.")
        return

    info = []
    for f in files:
        try:
            df = pd.read_csv(f)
            info.append({"symbol": f.stem, "n": len(df),
                         "min": df["date"].min() if "date" in df.columns else None,
                         "max": df["date"].max() if "date" in df.columns else None,
                         "has_adj": "adj_close" in df.columns})
        except Exception:
            info.append({"symbol": f.stem, "n": 0, "min": None, "max": None, "has_adj": False})

    n_list = [r["n"] for r in info]
    print(f"Số phiên trung bình: {statistics.mean(n_list):.1f} | min: {min(n_list)} | max: {max(n_list)}")

    weak = [r for r in info if r["n"] < 100]
    print(f"Mã có ít hơn 100 phiên ({len(weak)} mã): {[r['symbol'] for r in weak]}")

    missing_adj = [r["symbol"] for r in info if not r["has_adj"]]
    print(f"Mã thiếu cột adj_close: {missing_adj if missing_adj else 'không có, tất cả đều đủ'}")

    print("\n--- Kiểm tra vài mã đại diện (kể cả tên đặc biệt) ---")
    for s in ["AAPL", "BRK.B", "GOOGL", "TSLA", "SNDK", "BNY", "PLTR", "UBER"]:
        p = RAW_DIR / f"{s}.csv"
        if p.exists():
            df = pd.read_csv(p)
            print(f"{s}: {len(df)} phiên | {df['date'].min()} -> {df['date'].max()} | adj_close: {'adj_close' in df.columns}")
        else:
            print(f"{s}: KHÔNG CÓ FILE -> cần cào lại mã này")

    # Ước lượng số phiên giao dịch chung (giao của lịch các mã, lấy mốc 70% mã có giao dịch)
    try:
        dates = [set(pd.read_csv(f)["date"].astype(str)) for f in files]
        common = set.intersection(*dates)
        print(f"\nSố phiên giao dịch chung của toàn bộ {len(files)} mã: {len(common)}")
        if common:
            print(f"Phạm vi lịch chung: {min(common)} -> {max(common)}")
    except Exception as e:
        print(f"\nKhông tính được lịch chung: {e}")


if __name__ == "__main__":
    main()