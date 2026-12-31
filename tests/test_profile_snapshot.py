"""Kiểm thử snapshot bằng dữ liệu giả, không cần bộ H&M."""

import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.types import DateType, LongType, StringType, StructField, StructType
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    from profile_snapshot import create_snapshot
finally:
    sys.path.pop(0)


class TestSnapshotLifecycle(unittest.TestCase):
    def test_failed_read_is_recorded_and_existing_snapshot_is_not_overwritten(self):
        class FailingReader:
            def parquet(self, path):
                raise RuntimeError("test input read failure")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "output"
            metadata_dir = root / "metadata"
            paths = {"nbp": "nbp", "nbc": "nbc", "nbt": "nbt"}
            spark = SimpleNamespace(read=FailingReader())
            cutoff = date(2020, 7, 28)
            destination = output / f"cutoff_date={cutoff}"

            with self.assertRaisesRegex(RuntimeError, "input read failure"):
                create_snapshot(spark, cutoff, "customers", paths, output, metadata_dir)
            record = json.loads(next(metadata_dir.glob("*.json")).read_text(encoding="utf-8"))
            self.assertEqual(record["pipeline_run"]["status"], "FAILED")
            self.assertEqual(record["pipeline_run"]["cutoff_date"], str(cutoff))
            self.assertIn("input read failure", record["pipeline_run"]["error_message"])
            self.assertFalse((destination / "_SNAPSHOT_READY.json").exists())

            sentinel = destination / "keep.txt"
            sentinel.write_text("original", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                create_snapshot(spark, cutoff, "customers", paths, output, metadata_dir)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "original")
            records = [json.loads(p.read_text(encoding="utf-8")) for p in metadata_dir.glob("*.json")]
            self.assertEqual(len(records), 2)
            self.assertTrue(all(item["pipeline_run"]["status"] == "FAILED" for item in records))


class TestProfileSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="hm-snapshot-test-")
        cls.root = Path(cls.temp.name)
        os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
        cls.spark = (
            SparkSession.builder.master("local[2]").appName("test-profile-snapshot")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "2")
            .config("spark.local.dir", str(cls.root / "spark-tmp"))
            .getOrCreate()
        )
        cls.spark.sparkContext.setLogLevel("ERROR")

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()
        cls.temp.cleanup()

    def make_table(self, name, ids, cutoff=None, feature=None):
        fields = [StructField("customer_id", StringType(), True)]
        if cutoff is not None:
            fields.append(StructField("cutoff_date", DateType(), True))
        if feature:
            fields.append(StructField(feature, LongType(), True))
        rows = [
            tuple([customer_id] + ([cutoff] if cutoff is not None else []) +
                  ([index] if feature else []))
            for index, customer_id in enumerate(ids)
        ]
        path = self.root / name
        self.spark.createDataFrame(rows, StructType(fields)).coalesce(1).write.parquet(str(path))
        return str(path)

    def test_two_cutoffs_and_no_overwrite(self):
        customers = str(self.root / "customers.parquet")
        self.spark.createDataFrame(
            [("a", 34, False), ("b", None, True)],
            "customer_id STRING, age INT, age_missing BOOLEAN",
        ).coalesce(1).write.parquet(customers)
        output = self.root / "snapshot-test"
        metadata_dir = self.root / "metadata-test"
        for cutoff, options in ((date(2020, 5, 28), {"include_age": True}),
                                (date(2020, 6, 28), {})):
            paths = {
                name: self.make_table(f"{name}-{cutoff}.parquet", ["a", "b"], cutoff, f"{name}_value")
                for name in ("nbp", "nbc", "nbt")
            }
            result = create_snapshot(self.spark, cutoff, customers, paths, output, metadata_dir, **options)
            self.assertEqual(result, output / f"cutoff_date={cutoff}" / "data")
            saved = self.spark.read.parquet(str(result))
            rows = saved.orderBy("customer_id").collect()
            self.assertEqual([r.customer_id for r in rows], ["a", "b"])
            self.assertTrue(all(r.cutoff_date == cutoff for r in rows))
            if options:
                self.assertEqual([(r.age, r.age_missing) for r in rows], [(34, False), (None, True)])
                self.assertEqual(saved.schema["age"].dataType.simpleString(), "int")
                self.assertEqual(saved.schema["age_missing"].dataType.simpleString(), "boolean")
            else:
                self.assertNotIn("age", saved.columns)
                self.assertNotIn("age_missing", saved.columns)
            marker = json.loads((result.parent / "_SNAPSHOT_READY.json").read_text(encoding="utf-8"))
            self.assertEqual(marker["rows"], 2)
            self.assertEqual(marker["cutoff_date"], str(cutoff))
            record = json.loads((metadata_dir / f"{marker['run_id']}.json").read_text(encoding="utf-8"))
            self.assertEqual(record["pipeline_run"]["status"], "SUCCESS")
            self.assertEqual(record["pipeline_run"]["cutoff_date"], str(cutoff))
            self.assertEqual(record["pipeline_run"]["customer_source"], customers)
            self.assertEqual(record["pipeline_run"]["profile_sources"], paths)
            self.assertEqual(
                [(entry["observed"], entry["status"]) for entry in record["data_quality_results"]
                 if entry["table_name"] == "snapshot" and entry["check_name"] == "invalid_age_missing_flags"],
                [(0, "PASS")] if options else [],
            )
        with self.assertRaises(FileExistsError):
            create_snapshot(self.spark, cutoff, customers, paths, output, metadata_dir)
        failed = [
            json.loads(p.read_text(encoding="utf-8"))
            for p in metadata_dir.glob("*.json")
        ]
        self.assertEqual(sum(r["pipeline_run"]["status"] == "FAILED" for r in failed), 1)
        self.assertEqual(self.spark.read.parquet(str(result)).count(), 2)

    def test_wrong_cutoff_rejected(self):
        cutoff = date(2020, 7, 28)
        customers = self.make_table("bad-date-customers.parquet", ["a", "b"])
        paths = {
            name: self.make_table(f"bad-date-{name}.parquet", ["a", "b"], date(2020, 6, 28), f"{name}_value")
            for name in ("nbp", "nbc", "nbt")
        }
        metadata_dir = self.root / "bad-date-metadata"
        output = self.root / "bad-date-output"
        with self.assertRaisesRegex(ValueError, "wrong_cutoff_date"):
            create_snapshot(self.spark, cutoff, customers, paths, output, metadata_dir)
        self.assertFalse((output / f"cutoff_date={cutoff}" / "_SNAPSHOT_READY.json").exists())
        record = json.loads(next(metadata_dir.glob("*.json")).read_text(encoding="utf-8"))
        self.assertEqual(record["pipeline_run"]["status"], "FAILED")
        self.assertTrue(any(c["check_name"] == "wrong_cutoff_date" and c["status"] == "FAIL"
                            for c in record["data_quality_results"]))

    def test_common_missing_customer_rejected(self):
        cutoff = date(2020, 7, 28)
        customers = self.make_table("missing-customers.parquet", ["a", "b"])
        paths = {
            name: self.make_table(f"missing-{name}.parquet", ["a"], cutoff, f"{name}_value")
            for name in ("nbp", "nbc", "nbt")
        }
        with self.assertRaisesRegex(ValueError, "missing_reference_customers"):
            create_snapshot(self.spark, cutoff, customers, paths, self.root / "missing-output",
                            self.root / "missing-metadata")

    def test_duplicate_customer_and_column_collision_rejected(self):
        cutoff = date(2020, 7, 28)
        customers = self.make_table("duplicates-customers.parquet", ["a", "b"])
        paths = {
            name: self.make_table(f"duplicate-{name}.parquet", ["a", "b"], cutoff, f"{name}_value")
            for name in ("nbp", "nbc", "nbt")
        }
        paths["nbp"] = self.make_table("duplicate-nbp-values.parquet", ["a", "a"], cutoff, "nbp_value")
        with self.assertRaisesRegex(ValueError, "duplicate_customer_id"):
            create_snapshot(self.spark, cutoff, customers, paths, self.root / "dup-output",
                            self.root / "dup-metadata")
        paths["nbp"] = self.make_table("collision-nbp.parquet", ["a", "b"], cutoff, "same")
        paths["nbc"] = self.make_table("collision-nbc.parquet", ["a", "b"], cutoff, "SAME")
        with self.assertRaisesRegex(ValueError, "Duplicate non-key column"):
            create_snapshot(self.spark, cutoff, customers, paths, self.root / "collision-output",
                            self.root / "collision-metadata")


if __name__ == "__main__":
    unittest.main()
