"""Load the H&M CSVs into a local DuckDB database."""

import argparse
from datetime import date
from pathlib import Path

import duckdb


def csv_path(data_dir: Path, filename: str) -> Path:
    direct_path = data_dir / filename
    for candidate in (direct_path, direct_path / filename):
        if candidate.is_file():
            return candidate.resolve()
    raise FileNotFoundError(f"Cannot find {filename} in {data_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv-dir", type=Path, required=True)
    parser.add_argument("--db", type=Path, default=Path("data/hm.duckdb"))
    parser.add_argument("--start", type=date.fromisoformat, default=date(2020, 3, 23))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2020, 9, 22))
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start must be on or before --end")
    if args.db.exists():
        parser.error(f"{args.db} already exists. Choose a new output with --db.")

    articles = csv_path(args.csv_dir, "articles.csv")
    customers = csv_path(args.csv_dir, "customers.csv")
    transactions = csv_path(args.csv_dir, "transactions_train.csv")
    sql = Path(__file__).with_name("ingest.sql").read_text(encoding="utf-8")
    args.db.parent.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(args.db)) as connection:
        connection.execute("SET VARIABLE articles_csv = ?", [str(articles)])
        connection.execute("SET VARIABLE customers_csv = ?", [str(customers)])
        connection.execute("SET VARIABLE transactions_csv = ?", [str(transactions)])
        connection.execute("SET VARIABLE start_date = ?", [args.start])
        connection.execute("SET VARIABLE end_date = ?", [args.end])
        connection.execute(sql)
        for table in ("articles", "customers", "transactions"):
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count:,} rows")
        first, last = connection.execute(
            "SELECT MIN(t_dat), MAX(t_dat) FROM transactions"
        ).fetchone()
        print(f"Transaction dates: {first} to {last}")

    print(f"Database: {args.db.resolve()}")


if __name__ == "__main__":
    main()
