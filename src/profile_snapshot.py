"""Ghép ba profile thành snapshot theo ngày chốt, kèm kiểm tra và metadata."""

import argparse
import json
from datetime import date
from pathlib import Path

from pyspark.sql import functions as F
from pyspark.sql.types import BooleanType, DateType, IntegerType, StringType

from pipeline_metadata import PipelineMetadata
from spark_session import create_spark

KEYS = ("customer_id", "cutoff_date")


def _record(metadata, table, name, expected, observed):
    status = "PASS" if observed == expected else "FAIL"
    metadata.add_quality_check(table, name, expected, observed, status)
    if status == "FAIL":
        raise ValueError(f"{table}.{name}: expected {expected}, observed {observed}")


def _check_schema(df, name, require_cutoff):
    lowered = [column.casefold() for column in df.columns]
    if len(lowered) != len(set(lowered)):
        raise ValueError(f"{name}: duplicate column names")
    if "customer_id" not in df.columns:
        raise ValueError(f"{name}: missing customer_id")
    if not isinstance(df.schema["customer_id"].dataType, StringType):
        raise ValueError(f"{name}: customer_id must be STRING")
    if require_cutoff:
        if "cutoff_date" not in df.columns:
            raise ValueError(f"{name}: missing cutoff_date")
        if not isinstance(df.schema["cutoff_date"].dataType, DateType):
            raise ValueError(f"{name}: cutoff_date must be DATE")


def _check_keys(df, name, cutoff, metadata):
    _check_schema(df, name, cutoff is not None)
    measures = [
        F.count("*").alias("rows"),
        F.sum(F.when(F.col("customer_id").isNull() |
                     (F.length(F.trim("customer_id")) == 0), 1).otherwise(0)).alias("invalid_id"),
        F.countDistinct("customer_id").alias("unique_id"),
    ]
    if cutoff is not None:
        measures.append(F.sum(F.when(
            F.col("cutoff_date").isNull() | (F.col("cutoff_date") != F.lit(cutoff)),
            1).otherwise(0)).alias("wrong_cutoff"))
    row = df.agg(*measures).first()
    rows = row["rows"]
    _record(metadata, name, "nonempty", True, rows > 0)
    _record(metadata, name, "invalid_customer_id", 0, row["invalid_id"])
    _record(metadata, name, "duplicate_customer_id", 0, rows - row["unique_id"])
    if cutoff is not None:
        _record(metadata, name, "wrong_cutoff_date", 0, row["wrong_cutoff"])
    return rows


def _check_universe(df, reference, name, metadata):
    ids = df.select("customer_id")
    expected_ids = reference.select("customer_id")
    missing = expected_ids.join(ids, "customer_id", "left_anti").count()
    extra = ids.join(expected_ids, "customer_id", "left_anti").count()
    _record(metadata, name, "missing_reference_customers", 0, missing)
    _record(metadata, name, "unexpected_customers", 0, extra)


def _check_column_collisions(profiles):
    seen = {}
    for name, df in profiles.items():
        for column in df.columns:
            folded = column.casefold()
            if folded in KEYS:
                continue
            if folded in seen:
                raise ValueError(
                    f"Duplicate non-key column {column!r} in {seen[folded]} and {name}; "
                    "resolve its meaning before joining"
                )
            seen[folded] = name


def create_snapshot(spark, cutoff, customer_path, profile_paths, output_root, metadata_dir, *, include_age=False):
    """Ghi snapshot mới. Kết quả chỉ sẵn sàng khi có _SNAPSHOT_READY.json."""
    if isinstance(cutoff, str):
        cutoff = date.fromisoformat(cutoff)
    if not isinstance(cutoff, date):
        raise ValueError("cutoff must be an ISO date")
    if set(profile_paths) != {"nbp", "nbc", "nbt"}:
        raise ValueError("profile_paths must include nbp, nbc and nbt")
    output_root = Path(output_root)
    destination = output_root / f"cutoff_date={cutoff.isoformat()}"
    data_path = destination / "data"
    metadata = PipelineMetadata("customer-preference-snapshot", metadata_dir=metadata_dir)
    metadata.data["pipeline_run"].update({
        "cutoff_date": cutoff.isoformat(),
        "customer_source": str(customer_path),
        "profile_sources": {name: str(path) for name, path in profile_paths.items()},
        "snapshot_path": str(data_path),
        "include_age": include_age,
    })
    metadata.save()

    try:
        # Atomic local reservation prevents a second run from reusing this cutoff.
        # Failed runs remain available for diagnosis and are never overwritten.
        output_root.mkdir(parents=True, exist_ok=True)
        destination.mkdir(exist_ok=False)
        reference = spark.read.parquet(str(customer_path))
        expected_rows = _check_keys(reference, "customers", None, metadata)
        profiles = {name: spark.read.parquet(str(path)) for name, path in profile_paths.items()}
        sources = profiles
        if include_age:
            for column, data_type in (("age", IntegerType()), ("age_missing", BooleanType())):
                if column not in reference.columns or reference.schema[column].dataType != data_type:
                    raise ValueError(f"customers: {column} must be {data_type.simpleString().upper()}")
            customer_age = reference.select("customer_id", "age", "age_missing")
            sources = {**profiles, "customers": customer_age}
        _check_column_collisions(sources)
        rows = {}
        for name, frame in profiles.items():
            rows[name] = _check_keys(frame, name, cutoff, metadata)
            _check_universe(frame, reference, name, metadata)

        joined = profiles["nbp"].join(profiles["nbc"], list(KEYS), "inner")
        joined = joined.join(profiles["nbt"], list(KEYS), "inner")
        if include_age:
            joined = joined.join(customer_age, "customer_id", "left")
        joined.write.mode("errorifexists").parquet(str(data_path))

        saved = spark.read.parquet(str(data_path))
        saved_rows = _check_keys(saved, "snapshot", cutoff, metadata)
        _record(metadata, "snapshot", "row_count_preserved", expected_rows, saved_rows)
        _check_universe(saved, reference, "snapshot", metadata)
        if include_age:
            age_checks = saved.agg(
                F.count_if(F.col("age").isNull()).alias("missing_ages"),
                F.count_if(~F.col("age_missing").eqNullSafe(F.col("age").isNull())).alias("invalid_flags"),
            ).first()
            _record(metadata, "snapshot", "invalid_age_missing_flags", 0, age_checks.invalid_flags)
            metadata.data["pipeline_run"]["missing_ages"] = age_checks.missing_ages
        for name in ("nbp", "nbc", "nbt"):
            metadata.add_table_metrics(name, str(profile_paths[name]), str(data_path), rows[name], saved_rows)
        metadata.add_table_metrics("customers", str(customer_path), str(data_path), expected_rows, saved_rows)

        ready = {
            "cutoff_date": cutoff.isoformat(),
            "run_id": metadata.data["pipeline_run"]["run_id"],
            "rows": saved_rows,
            "data_path": str(data_path),
        }
        ready_tmp = destination / "_SNAPSHOT_READY.tmp"
        ready_tmp.write_text(json.dumps(ready, indent=2, ensure_ascii=False), encoding="utf-8")
        metadata.finish("SUCCESS")
        ready_tmp.replace(destination / "_SNAPSHOT_READY.json")
        return data_path
    except Exception as exc:
        metadata.finish("FAILED", str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff", required=True, type=date.fromisoformat, help="Ngày chốt YYYY-MM-DD")
    parser.add_argument("--customers", required=True, help="Bảng customers làm danh sách chuẩn")
    for name in ("nbp", "nbc", "nbt"):
        parser.add_argument(f"--{name}", required=True, help=f"Đường dẫn profile_{name}")
    parser.add_argument("--output-root", default="/output/gold/customer_preference_profile")
    parser.add_argument("--metadata-dir", default="/output/metadata")
    parser.add_argument("--include-age", action="store_true", help="Lấy age và age_missing từ customers")
    args = parser.parse_args()
    spark = create_spark("customer-preference-snapshot")
    try:
        path = create_snapshot(
            spark, args.cutoff, args.customers,
            {"nbp": args.nbp, "nbc": args.nbc, "nbt": args.nbt},
            args.output_root, args.metadata_dir,
            include_age=args.include_age,
        )
        print(f"SNAPSHOT_COMPLETED: {path}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
