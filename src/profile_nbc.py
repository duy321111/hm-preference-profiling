"""Hồ sơ kênh mua và giá của Phát. Nguồn là hai bảng Silver của H&M."""

from datetime import date, timedelta
from pathlib import Path

from pyspark.sql import Window, functions as F


CUTOFF = date(2020, 7, 28)
KEYS = ["customer_id", "cutoff_date"]
COUNTS = ["store_days", "online_days", "both_days", "channel_pairs",
          "active_days_90d", "active_days_prev90d"]
CORE = ["store_days", "online_days", "online_share", "preferred_channel",
        "last_channel", "avg_below_peak"]
EXTRA = ["both_days", "channel_pairs", "channel_switch_rate",
         "active_days_90d", "active_days_prev90d", "online_share_90d",
         "online_share_delta_90d", "below_peak_10_share"]


def _cutoff_date(value):
    """Nhận ngày chốt dưới dạng date hoặc chuỗi ISO YYYY-MM-DD."""
    if isinstance(value, str):
        return date.fromisoformat(value)
    if type(value) is not date:
        raise ValueError("Ngày chốt phải là date hoặc chuỗi YYYY-MM-DD.")
    return value


def read_table(spark, path):
    """Đọc file hoặc thư mục Parquet cục bộ, kể cả Windows thiếu winutils."""
    path = Path(path).resolve()
    files = [path] if path.is_file() else sorted(path.rglob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"Thiếu Parquet ở {path}")
    return spark.read.parquet(*(file.as_uri() for file in files))


def history_until(transactions, cutoff=CUTOFF):
    cutoff = _cutoff_date(cutoff)
    return (transactions.where(F.col("t_dat") <= F.lit(cutoff))
            .select("customer_id", "article_id", "t_dat", "sales_channel_id", "price"))


def purchase_days(history):
    """Một dòng mỗi khách và ngày. Đếm kênh theo ngày, giá theo lượt chọn mã."""
    # Đỉnh của món lấy từ mọi dòng trước khi rút gọn các lượt có nhiều giá.
    peaks = history.groupBy("article_id").agg(F.max("price").alias("peak"))
    # Đưa các dòng cùng khách về một phân vùng trước hai lần gom tiếp theo.
    purchases = (
        history.repartition("customer_id")
        .groupBy("customer_id", "t_dat", "article_id")
        .agg(F.min("price").alias("paid"), F.avg("price").alias("mean_paid"),
             F.max((F.col("sales_channel_id") == 1).cast("int")).alias("store"),
             F.max((F.col("sales_channel_id") == 2).cast("int")).alias("online"))
        .join(F.broadcast(peaks), "article_id")
        .withColumn("gap", (F.col("peak") - F.col("paid")) / F.col("peak"))
    )
    # Cộng rồi chia cho số lượt ở cấp khách, tránh cho mỗi ngày trọng số bằng nhau.
    return (
        purchases.groupBy("customer_id", "t_dat")
        .agg(F.max("store").alias("store"), F.max("online").alias("online"),
             F.count("*").alias("purchases"), F.sum("gap").alias("sum_gap"),
             F.sum((F.col("mean_paid") - F.col("paid")) / F.col("peak")).alias("sum_diff"),
             F.sum((F.col("gap") > 0.10).cast("int")).alias("below_10"))
        .withColumn("channel", F.when((F.col("store") + F.col("online")) == 2, "both")
                    .when(F.col("online") == 1, "online").otherwise("store"))
    )


def summarize_days(days, cutoff=CUTOFF):
    cutoff = _cutoff_date(cutoff)
    order = Window.partitionBy("customer_id").orderBy("t_dat")
    days = days.withColumn("prev", F.lag("channel").over(order))
    # Hai ngày mua liền kề đều phải có đúng một kênh. Không nối tắt qua ngày both.
    pair = (F.col("prev") != "both") & (F.col("channel") != "both")
    switched = pair & (F.col("prev") != F.col("channel"))
    metrics = [
        F.sum("store").alias("store_days"), F.sum("online").alias("online_days"),
        F.sum(F.col("store") * F.col("online")).alias("both_days"),
        F.max_by("channel", "t_dat").alias("last_channel"),
        F.count(F.when(pair, 1)).alias("channel_pairs"),
        F.count(F.when(switched, 1)).alias("switches"),
        F.sum("purchases").alias("_purchases"),
        (F.sum("sum_gap") / F.sum("purchases")).alias("avg_below_peak"),
        (F.sum("below_10") / F.sum("purchases")).alias("below_peak_10_share"),
        (F.sum("sum_diff") / F.sum("purchases")).alias("_min_vs_avg"),
    ]
    for suffix, end in [("90d", cutoff), ("prev90d", cutoff - timedelta(days=90))]:
        active = F.col("t_dat").between(end - timedelta(days=89), end)
        metrics += [
            F.count(F.when(active, 1)).alias(f"active_days_{suffix}"),
            F.sum(F.when(active, F.col("online"))).alias(f"online_{suffix}"),
            F.sum(F.when(active, F.col("online") + F.col("store"))).alias(f"total_{suffix}"),
        ]
    online, store = F.col("online_days"), F.col("store_days")
    recent = F.col("online_90d") / F.col("total_90d")
    previous = F.col("online_prev90d") / F.col("total_prev90d")
    enough = (F.col("active_days_90d") >= 3) & (F.col("active_days_prev90d") >= 3)
    return (
        days.groupBy("customer_id").agg(*metrics)
        .withColumn("online_share", online / (online + store))
        .withColumn("preferred_channel",
                    F.when(online > store, "online").when(store > online, "store")
                    .when(F.col("last_channel") == "store", "store").otherwise("online"))
        .withColumn("channel_switch_rate", F.when(F.col("channel_pairs") > 0,
                    F.col("switches") / F.col("channel_pairs")))
        .withColumn("online_share_90d", recent)
        .withColumn("online_share_delta_90d", F.when(enough, recent - previous))
    )


def build_profile(customers, transactions, cutoff=CUTOFF):
    """Hai cột bắt đầu bằng _ chỉ phục vụ kiểm tra, bỏ trước khi bàn giao."""
    cutoff = _cutoff_date(cutoff)
    history = history_until(transactions, cutoff)
    metrics = summarize_days(purchase_days(history), cutoff)
    return (
        customers.select("customer_id").join(metrics, "customer_id", "left")
        .fillna(0, subset=COUNTS).withColumn("cutoff_date", F.lit(cutoff))
        .select(*KEYS, *CORE, *EXTRA, "_purchases", "_min_vs_avg")
    )


def score_recent(profile, transactions, cutoff=CUTOFF):
    """Chỉ dùng 28 ngày tiếp theo để chấm. Loại ngày đích có cả hai kênh."""
    cutoff = _cutoff_date(cutoff)
    future = transactions.filter(
        F.col("t_dat").between(cutoff + timedelta(days=1), cutoff + timedelta(days=28))
    )
    daily = future.groupBy("customer_id", "t_dat").agg(
        F.min("sales_channel_id").alias("lo"), F.max("sales_channel_id").alias("hi")
    )
    # Chọn ngày đầu trước khi loại ngày hai kênh, tránh nhảy tới lần mua sau.
    first = daily.groupBy("customer_id").agg(
        F.min(F.struct("t_dat", "lo", "hi")).alias("first")
    ).filter("first.lo = first.hi")
    recent = (F.when(F.col("online_share_90d") > 0.5, "online")
              .when(F.col("online_share_90d") < 0.5, "store")
              .when(F.col("last_channel") == "store", "store").otherwise("online"))
    actual = F.when(F.col("first.lo") == 1, "store").otherwise("online")
    return (profile.filter((F.col("cutoff_date") == cutoff) & (F.col("active_days_90d") >= 3))
            .join(first, "customer_id")
            .agg(F.count("*").alias("buyers"),
                 F.sum((F.col("preferred_channel") == actual).cast("int")).alias("history_ok"),
                 F.sum((recent == actual).cast("int")).alias("recent_ok")).first())


def save_exploration(draft, destination):
    """Đối chiếu bản phân tích nội bộ, gồm cả 8 cột thử nghiệm."""
    import os
    import tempfile
    import pyarrow.parquet as pq

    path = Path(destination).resolve()
    result = draft.select(*KEYS, *CORE, *EXTRA)
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            staging = Path(tmp) / path.name
            table = result.toArrow()
            pq.write_table(table, staging, row_group_size=100_000)
            if pq.ParquetFile(staging).metadata.num_rows != table.num_rows:
                raise ValueError("Số dòng không khớp sau khi lưu.")
            del table
            os.link(staging, path)

    saved = read_table(draft.sparkSession, path)
    if saved.columns != result.columns or saved.count() != result.count():
        raise ValueError(f"File khác cấu trúc hoặc số dòng dự kiến. Kiểm tra {path}")

    def comparable(frame):
        # Các lần cộng song song có thể khác vài chữ số cuối.
        return frame.select(*[F.round(c, 9).alias(c) if t == "double" else F.col(c)
                              for c, t in frame.dtypes])

    if comparable(result).exceptAll(comparable(saved)).limit(1).count():
        raise ValueError(f"File đã có dữ liệu khác. Chọn đường dẫn mới thay vì ghi đè {path}")
    return saved


def write_gold(analysis_file, gold_dir, cutoff=CUTOFF, customers_path=None):
    """Ghi 8 cột NBC, kiểm tra ngày chốt và quy tắc khách chưa mua.

    Khi cung cấp customers_path (file hoặc thư mục Parquet nguồn Silver),
    kiểm tra thêm tập customer_id của hồ sơ khớp hoàn toàn với bảng khách.
    Nếu không cung cấp nguồn, chỉ kiểm tra khóa có mặt và không trùng, không
    thể khẳng định hồ sơ đã đủ tất cả khách.
    """
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    cutoff = _cutoff_date(cutoff)
    table = pq.read_table(analysis_file, columns=KEYS + CORE)
    if not table.num_rows:
        raise ValueError("Hồ sơ NBC không có dòng.")

    def check_ids(ids, label):
        if (ids.null_count or
                pc.any(pc.equal(pc.utf8_trim_whitespace(ids), "")).as_py() or
                pc.count_distinct(ids).as_py() != len(ids)):
            raise ValueError(f"{label}: mã khách bị thiếu, rỗng hoặc trùng.")

    ids = table["customer_id"]
    check_ids(ids, "Hồ sơ NBC")
    if customers_path is not None:
        expected = pq.read_table(customers_path, columns=["customer_id"])["customer_id"]
        if not len(expected):
            raise ValueError("Bảng khách hàng nguồn không có dòng.")
        check_ids(expected, "Bảng khách hàng nguồn")
        if (len(ids) != len(expected) or
                not pc.all(pc.is_in(ids, value_set=expected)).as_py()):
            raise ValueError("Tập khách trong NBC không khớp bảng khách hàng nguồn.")
    dates = table["cutoff_date"]
    if dates.null_count or not pc.all(pc.equal(dates, cutoff)).as_py():
        raise ValueError("Sai ngày chốt hồ sơ NBC.")
    for name in ("store_days", "online_days"):
        if table[name].null_count or pc.min(table[name]).as_py() < 0:
            raise ValueError(f"Số ngày không hợp lệ ở {name}")
    cold = pc.equal(pc.add(table["store_days"], table["online_days"]), 0)
    for name in CORE[2:]:
        if not pc.all(pc.equal(pc.is_null(table[name]), cold)).as_py():
            raise ValueError(f"Giá trị trống không khớp lịch sử mua ở {name}")

    gold_dir = Path(gold_dir)
    gold_dir.mkdir(parents=True, exist_ok=True)
    dest = gold_dir / "part-00000.parquet"
    if any(p != dest for p in gold_dir.rglob("*.parquet")):
        raise FileExistsError(f"Đã có bảng khác ở {gold_dir}")
    if not dest.exists():
        with dest.open("xb") as stream:
            pq.write_table(table, stream, row_group_size=100_000)
    if not pq.read_table(dest).equals(table):
        raise ValueError(f"Bản Gold khác kết quả đã tính. Cần kiểm tra {dest}")
    (gold_dir / "_SUCCESS").touch()
    return dest


def copy_for_team(gold_file, team_file):
    """Tạo file độc lập trong data/ và không ghi đè file khác của nhóm."""
    import filecmp
    import shutil

    team_file = Path(team_file)
    if not team_file.exists():
        with Path(gold_file).open("rb") as src, team_file.open("xb") as dest:
            shutil.copyfileobj(src, dest)
    if not filecmp.cmp(gold_file, team_file, shallow=False):
        raise ValueError(f"File bàn giao đã tồn tại và khác Gold. Kiểm tra {team_file}")
    return team_file
