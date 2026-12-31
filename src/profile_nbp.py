"""Dựng bảng hồ sơ NBP từ Silver: mỗi khách hay mua nhóm hàng nào và màu gì."""

import argparse
from datetime import date

from pyspark.sql import Window
from pyspark.sql import functions as F

from data_paths import SILVER
from pipeline_metadata import PipelineMetadata
from spark_session import create_spark

TABLE = "profile_nbp"
CUTOFF = date(2020, 7, 28)

# Tên trong hồ sơ và cột nguồn trong articles
LABELS = {
    "garment_group": "garment_group_name",
    "colour": "colour_group_name",
}


def item_labels(articles):
    """Nhãn của từng món. Bảng articles nhỏ nên broadcast khi ghép."""
    return F.broadcast(articles.select(
        "article_id", *[F.col(source).alias(name) for name, source in LABELS.items()]
    ))


def build_purchases(transactions, articles):
    """Mỗi khách, mỗi món, mỗi ngày là một lượt, kèm nhãn của món."""
    return (
        transactions.select("customer_id", "article_id", "t_dat")
        .repartition("customer_id")  # gom theo khách một lần, các bước sau không phải shuffle lại
        .groupBy("customer_id", "article_id", "t_dat")
        .agg(F.count("*").alias("items"))
        .join(item_labels(articles), "article_id")
    )


def rank_labels(purchases):
    """Ba nhãn đầu của từng thuộc tính, mỗi khách một dòng.

    Hòa thì chọn nhãn bán chạy hơn trên toàn bộ khách, vẫn hòa thì theo chữ cái.
    Tỷ trọng chia cho mọi lượt của khách, kể cả lượt Unknown, nhưng Unknown không được xếp hạng.
    """
    pairs = [column for name in LABELS for column in (F.lit(name), F.col(name))]
    counts = (
        purchases.select("customer_id", F.explode(F.create_map(*pairs)).alias("attribute", "label"))
        .groupBy("customer_id", "attribute", "label")
        .agg(F.count("*").alias("n"))
    )
    popularity = counts.groupBy("attribute", "label").agg(F.sum("n").alias("total"))

    per_attribute = Window.partitionBy("customer_id", "attribute")
    order = per_attribute.orderBy(F.desc("n"), F.desc("total"), "label")
    return (
        counts.withColumn("share", F.col("n") / F.sum("n").over(per_attribute))
        .where(F.col("label") != "Unknown")
        .join(F.broadcast(popularity), ["attribute", "label"])
        .withColumn("rank", F.row_number().over(order))
        .where(F.col("rank") <= 3)
        .groupBy("customer_id")
        .pivot("attribute", list(LABELS))
        .agg(F.sort_array(F.collect_list(F.struct("rank", "label", "share"))))
    )


def label_columns(name):
    """Danh sách tối đa ba nhãn và danh sách tỷ trọng cùng thứ tự. Không có nhãn nào thì cả hai để trống."""
    has_label = F.size(name) > 0
    return [
        F.when(has_label, F.col(name)["label"]).alias(f"top3_{name}"),
        F.when(has_label, F.col(name)["share"]).alias(f"top3_{name}_share"),
    ]


def build_preferences(transactions, articles):
    """Hồ sơ của những khách có mua trong đúng các giao dịch được đưa vào.

    Độ bán chạy cũng tính lại từ các giao dịch đó, nên dùng được cho phép kiểm tra 4.
    """
    purchases = build_purchases(transactions, articles)
    totals = purchases.groupBy("customer_id").agg(
        F.count("*").alias("purchase_count"),
        F.sum("items").alias("items_purchased"),
    )
    return totals.join(rank_labels(purchases), "customer_id", "left").select(
        "customer_id",
        "purchase_count",
        "items_purchased",
        *[column for name in LABELS for column in label_columns(name)],
    )


def build_profile(customers, articles, transactions, cutoff=CUTOFF):
    """Đủ mọi khách trong customers. Khách chưa mua đến ngày chốt có cột đếm bằng 0, cột sở thích trống."""
    history = transactions.where(F.col("t_dat") <= F.lit(cutoff))
    preferences = build_preferences(history, articles)
    details = [name for name in preferences.columns
               if name not in ("customer_id", "purchase_count", "items_purchased")]
    return customers.select("customer_id").join(preferences, "customer_id", "left").select(
        "customer_id",
        F.lit(cutoff).alias("cutoff_date"),
        F.col("purchase_count").isNull().alias("is_cold_start"),
        F.coalesce("purchase_count", F.lit(0)).alias("purchase_count"),
        F.coalesce("items_purchased", F.lit(0)).alias("items_purchased"),
        *details,
    )


def invalid_label(name):
    """Điều kiện SQL đúng khi hai danh sách của một thuộc tính sai hoặc mâu thuẫn nhau."""
    top, shares = f"top3_{name}", f"top3_{name}_share"
    rules = [
        f"({top} IS NULL) <> ({shares} IS NULL)",
        f"{top} IS NOT NULL AND SIZE({top}) NOT BETWEEN 1 AND 3",  # Spark 3.5: SIZE(NULL) = -1
        f"SIZE({top}) <> SIZE({shares})",
        f"SIZE(ARRAY_DISTINCT({top})) <> SIZE({top})",
        f"EXISTS({top}, x -> x IS NULL OR x = 'Unknown')",
        f"EXISTS({shares}, x -> x IS NULL OR x <= 0 OR x > 1)",
        f"{shares} <> SORT_ARRAY({shares}, false)",
        f"AGGREGATE({shares}, 0D, (total, x) -> total + x) > 1 + 1e-9",
    ]
    return " OR ".join(f"COALESCE({rule}, false)" for rule in rules)


def validate_profile(profile, customers, articles, transactions, cutoff=CUTOFF, metadata=None):
    """Đối chiếu bảng với customers và giao dịch đến ngày chốt. Sai một mục thì dừng job."""
    # Ghép left để món thiếu trong articles vẫn được đếm. Khách chỉ mua Unknown thì không có nhãn để xếp hạng
    history = (
        transactions.where(F.col("t_dat") <= F.lit(cutoff))
        .join(item_labels(articles), "article_id", "left")
        .groupBy("customer_id")
        .agg(F.count("*").alias("items"), *[F.max(F.col(name) != "Unknown").alias(name) for name in LABELS])
        .agg(
            F.count("*").alias("buyers"),
            F.sum("items").alias("items"),
            *[F.count_if(name).alias(name) for name in LABELS],
        )
        .first()
    )
    total = customers.count()
    expected = {
        "row_count": total,
        "unique_customers": total,
        "customers_outside_source": 0,
        "cold_customers": total - history["buyers"],
        "items_purchased": history["items"],
        **{f"customers_with_{name}": history[name] for name in LABELS},
    }

    preferences = [column for name in LABELS for column in (f"top3_{name}", f"top3_{name}_share")]
    has_preference = " OR ".join(f"{name} IS NOT NULL" for name in preferences)
    invalid = {
        "missing_key_or_count": "customer_id IS NULL OR is_cold_start IS NULL"
                                " OR purchase_count IS NULL OR items_purchased IS NULL",
        "wrong_cutoff_date": f"NOT (cutoff_date <=> DATE '{cutoff}')",
        "cold_flag_mismatch": "is_cold_start <> (purchase_count = 0)",
        "cold_with_values": f"is_cold_start AND (items_purchased <> 0 OR {has_preference})",
        "items_below_purchases": "purchase_count < 0 OR items_purchased < purchase_count",
        **{f"invalid_{name}": invalid_label(name) for name in LABELS},
    }
    expected.update(dict.fromkeys(invalid, 0))

    observed = profile.agg(
        F.count("*").alias("row_count"),
        F.countDistinct("customer_id").alias("unique_customers"),
        F.count_if("is_cold_start").alias("cold_customers"),
        F.sum("items_purchased").alias("items_purchased"),
        *[F.count(f"top3_{name}").alias(f"customers_with_{name}") for name in LABELS],
        *[F.count_if(F.expr(rule)).alias(name) for name, rule in invalid.items()],
    ).first().asDict()
    observed["customers_outside_source"] = profile.join(customers, "customer_id", "left_anti").count()

    errors = []
    for name, value in expected.items():
        status = "PASS" if observed[name] == value else "FAIL"
        print(f"{status} {TABLE}.{name} expected={value} observed={observed[name]}", flush=True)
        if metadata is not None:
            metadata.add_quality_check(TABLE, name, value, observed[name], status)
        if status == "FAIL":
            errors.append(f"{TABLE}.{name}={observed[name]} (cần {value})")
    if errors:
        raise ValueError("VALIDATION_FAILED: " + "; ".join(errors))
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default=SILVER, help="Thư mục Silver")
    parser.add_argument("--output", help="Thư mục Parquet mới, mặc định /output/profile_nbp_YYYYMMDD")
    parser.add_argument("--cutoff", default=CUTOFF, type=date.fromisoformat, help="Ngày chốt, YYYY-MM-DD")
    parser.add_argument("--metadata-dir", default="/output/metadata")
    args = parser.parse_args()
    output = args.output or f"/output/{TABLE}_{args.cutoff:%Y%m%d}"

    spark = create_spark("hm-profile-nbp")
    metadata = PipelineMetadata(TABLE, metadata_dir=args.metadata_dir)
    try:
        customers, articles, transactions = [
            spark.read.parquet(f"{args.input}/{name}") for name in ("customers", "articles", "transactions")
        ]
        build_profile(customers, articles, transactions, args.cutoff).write.mode("errorifexists").parquet(output)

        # Kiểm tra trên file đã lưu, đúng thứ sẽ giao cho nhóm
        saved = spark.read.parquet(output)
        checked = validate_profile(saved, customers, articles, transactions, args.cutoff, metadata)
        metadata.add_table_metrics(
            table_name=TABLE,
            source_path=args.input,
            target_path=output,
            input_rows=customers.count(),
            output_rows=checked["row_count"],
        )
        metadata.finish("SUCCESS")
        print(f"PROFILE_NBP_COMPLETED: {output}", flush=True)
    except Exception as e:
        metadata.finish("FAILED", str(e))
        raise
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
