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
    parser.add_argument("--db", type=Path, help="Output DuckDB file")
    parser.add_argument("--start", type=date.fromisoformat, help="First transaction date to include")
    parser.add_argument("--end", type=date.fromisoformat, help="Last transaction date to include")
    args = parser.parse_args()
    if args.start is not None and args.end is not None and args.start > args.end:
        parser.error("--start must be on or before --end")
    database = args.db
    if database is None:
        if args.start is None and args.end is None:
            database = Path("data/hm_full.duckdb")
        else:
            database = Path("data/hm_sample.duckdb")
    if database.exists():
        parser.error(f"{database} already exists. Choose a new output with --db.")

    articles = csv_path(args.csv_dir, "articles.csv")
    customers = csv_path(args.csv_dir, "customers.csv")
    transactions = csv_path(args.csv_dir, "transactions_train.csv")
    sql = Path(__file__).with_name("ingest.sql").read_text(encoding="utf-8")
    database.parent.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(database)) as connection:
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

    print(f"Database: {database.resolve()}")


if __name__ == "__main__":
    main()
