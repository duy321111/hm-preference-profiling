"""Dựng bảng hồ sơ NBP từ Silver: mỗi khách hay mua món gì, màu gì, ở mức giá nào."""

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
    "index_group": "index_group_name",
    "colour": "colour_group_name",
    "product_type": "product_type_name",
}
WITH_TOP3 = ("garment_group", "colour", "product_type")
ATTRIBUTES = [*LABELS, "price_band"]


def build_purchases(transactions, articles):
    """Mỗi khách, mỗi món, mỗi ngày là một lượt, kèm nhãn của món và mức giá."""
    items = F.broadcast(articles.select(
        "article_id", *[F.col(source).alias(name) for name, source in LABELS.items()]
    ))
    # Mốc giá so trong cùng loại món, cắt ở 1/3 và 2/3 số dòng giao dịch xếp theo giá
    thresholds = (
        transactions.join(items.select("article_id", "product_type"), "article_id")
        .groupBy("product_type")
        .agg(
            F.expr("percentile_disc(1/3) WITHIN GROUP (ORDER BY price)").alias("low_max"),
            F.expr("percentile_disc(2/3) WITHIN GROUP (ORDER BY price)").alias("mid_max"),
        )
    )
    return (
        transactions.select("customer_id", "article_id", "t_dat", "price")
        .repartition("customer_id")  # gom theo khách một lần, các bước sau không phải shuffle lại
        .groupBy("customer_id", "article_id", "t_dat")
        .agg(F.count("*").alias("items"), F.min("price").alias("price"))
        .join(items, "article_id")
        .join(F.broadcast(thresholds), "product_type")
        .withColumn(
            "price_band",
            F.when(F.col("price") <= F.col("low_max"), "low")
             .when(F.col("price") <= F.col("mid_max"), "mid")
             .otherwise("high"),
        )
        .withColumn(
            "price_score",
            F.when(F.col("price_band") == "low", 1).when(F.col("price_band") == "mid", 2).otherwise(3),
        )
    )


def rank_labels(purchases):
    """Ba nhãn đầu của từng thuộc tính, mỗi khách một dòng.

    Hòa thì chọn nhãn bán chạy hơn trên toàn bộ khách, vẫn hòa thì theo chữ cái.
    Tỷ trọng chia cho mọi lượt của khách, kể cả lượt Unknown, nhưng Unknown không được xếp hạng.
    """
    pairs = [column for name in ATTRIBUTES for column in (F.lit(name), F.col(name))]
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
        .pivot("attribute", ATTRIBUTES)
        .agg(F.sort_array(F.collect_list(F.struct("rank", "label", "share"))))
    )


def label_columns(name):
    """Nhãn đứng đầu và tỷ trọng, thêm hai danh sách cùng thứ tự nếu cột đó giữ ba nhãn đầu."""
    labels, shares = F.col(name)["label"], F.col(name)["share"]
    columns = [F.get(labels, 0).alias(f"preferred_{name}"), F.get(shares, 0).alias(f"{name}_share")]
    if name in WITH_TOP3:
        has_label = F.size(name) > 0
        columns += [
            F.when(has_label, labels).alias(f"top3_{name}"),
            F.when(has_label, shares).alias(f"top3_{name}_share"),
        ]
    return columns


def build_preferences(transactions, articles):
    """Hồ sơ của những khách có mua trong đúng các giao dịch được đưa vào.

    Mốc giá và độ bán chạy cũng tính lại từ các giao dịch đó, nên dùng được cho phép kiểm tra 4.
    """
    purchases = build_purchases(transactions, articles)
    totals = purchases.groupBy("customer_id").agg(
        F.count("*").alias("purchase_count"),
        F.sum("items").alias("items_purchased"),
        F.avg("price_score").alias("price_level"),
    )
    band, band_share = F.col("price_band")["label"], F.col("price_band")["share"]
    return totals.join(rank_labels(purchases), "customer_id", "left").select(
        "customer_id",
        "purchase_count",
        "items_purchased",
        *[column for name in LABELS for column in label_columns(name)],
        F.when(F.get(band_share, 0) == F.get(band_share, 1), "mixed")
         .otherwise(F.get(band, 0)).alias("price_band"),
        F.get(band_share, 0).alias("price_band_share"),
        "price_level",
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
    """Điều kiện SQL đúng khi các cột của một nhãn mâu thuẫn nhau."""
    label, share, top, top_share = f"preferred_{name}", f"{name}_share", f"top3_{name}", f"top3_{name}_share"
    rules = [
        f"({label} IS NULL) <> ({share} IS NULL)",
        f"{label} = 'Unknown'",
        f"{share} <= 0 OR {share} > 1",
    ]
    if name in WITH_TOP3:
        rules += [
            f"({label} IS NULL) <> ({top} IS NULL)",
            f"({label} IS NULL) <> ({top_share} IS NULL)",
            f"{top} IS NOT NULL AND SIZE({top}) NOT BETWEEN 1 AND 3",  # Spark 3.5: SIZE(NULL) = -1
            f"SIZE({top}) <> SIZE({top_share})",
            f"SIZE(ARRAY_DISTINCT({top})) <> SIZE({top})",
            f"EXISTS({top}, x -> x IS NULL OR x = 'Unknown')",
            f"EXISTS({top_share}, x -> x IS NULL OR x <= 0)",
            f"{top_share} <> SORT_ARRAY({top_share}, false)",
            f"AGGREGATE({top_share}, 0D, (total, x) -> total + x) > 1 + 1e-9",
            f"GET({top}, 0) <> {label} OR GET({top_share}, 0) <> {share}",
        ]
    return " OR ".join(f"COALESCE({rule}, false)" for rule in rules)


def validate_profile(profile, customers, transactions, cutoff=CUTOFF, metadata=None):
    """Đối chiếu bảng với customers và giao dịch đến ngày chốt. Sai một mục thì dừng job."""
    history = transactions.where(F.col("t_dat") <= F.lit(cutoff)).agg(
        F.count("*").alias("items"), F.countDistinct("customer_id").alias("buyers")
    ).first()
    total = customers.count()
    expected = {
        "row_count": total,
        "unique_customers": total,
        "customers_outside_source": 0,
        "cold_customers": total - history["buyers"],
        "items_purchased": history["items"],
    }

    preferences = [name for name in profile.columns if name not in (
        "customer_id", "cutoff_date", "is_cold_start", "purchase_count", "items_purchased")]
    has_preference = " OR ".join(f"{name} IS NOT NULL" for name in preferences)
    invalid = {
        "missing_key_or_count": "customer_id IS NULL OR is_cold_start IS NULL"
                                " OR purchase_count IS NULL OR items_purchased IS NULL",
        "wrong_cutoff_date": f"NOT (cutoff_date <=> DATE '{cutoff}')",
        "cold_flag_mismatch": "is_cold_start <> (purchase_count = 0)",
        "cold_with_values": f"is_cold_start AND (items_purchased <> 0 OR {has_preference})",
        "items_below_purchases": "purchase_count < 0 OR items_purchased < purchase_count",
        "invalid_price": "NOT is_cold_start AND NOT COALESCE("
                         "price_band IN ('low', 'mid', 'high', 'mixed') AND price_level BETWEEN 1 AND 3"
                         " AND price_band_share > 0 AND price_band_share <= 1, false)",
        **{f"invalid_{name}": invalid_label(name) for name in LABELS},
    }
    expected.update(dict.fromkeys(invalid, 0))

    observed = profile.agg(
        F.count("*").alias("row_count"),
        F.countDistinct("customer_id").alias("unique_customers"),
        F.count_if("is_cold_start").alias("cold_customers"),
        F.sum("items_purchased").alias("items_purchased"),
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
        checked = validate_profile(saved, customers, transactions, args.cutoff, metadata)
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
