"""Phép kiểm tra 4 của M2: hồ sơ có ổn định không. Cả nhóm dùng chung file này.

Cách làm theo ke-hoach/2026-12-28/README.md:

1. Dựng hồ sơ riêng cho hai kỳ cùng tháng, rồi so hai hồ sơ của từng khách.
2. Chỉ xét khách mua đủ nhiều ở cả hai kỳ.
3. Cột nhãn: bao nhiêu phần trăm khách giữ nguyên nhãn.
   Cột số: hai kỳ chênh nhau trung bình bao nhiêu.
   Cột danh sách ba nhãn đầu: trung bình còn trùng mấy nhãn.
4. So với hai mốc: đoán ai cũng có nhãn phổ biến nhất, và hai nhóm ngày mua xen kẽ.

Chạy được trên Spark 3.5 (Docker của nhóm) và Spark 4.

Ví dụ với bảng kênh, trong một notebook ở thư mục notebooks/:

    import sys
    sys.path.append("../src")
    from kiem_tra_on_dinh import kiem_tra_on_dinh

    kiem_tra_on_dinh(
        mua_hang, dung_ho_so_kenh,
        cot_nhan=["preferred_channel"], cot_so=["online_share"],
        dem_theo="ngay", khach="khach_so",
    ).show(truncate=False)

Bảng mua_hang và hàm dung_ho_so_kenh nằm ở bước 3 và bước 8 của notebooks/nbp_huy.ipynb.
Bảng của bạn dùng customer_id làm khóa thì bỏ phần khach="khach_so".
"""

from datetime import date

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

# Hai kỳ phủ cùng các tháng, để giảm ảnh hưởng của mùa
HAI_KY = (
    (date(2018, 9, 20), date(2019, 7, 28)),
    (date(2019, 9, 20), date(2020, 7, 28)),
)

# Đếm theo lượt: mỗi món, mỗi ngày tính một. Đếm theo ngày: mỗi ngày có mua tính một
CACH_DEM = {"luot": ["article_id", "t_dat"], "ngay": ["t_dat"]}
IT_NHAT = {"luot": 5, "ngay": 3}  # mức nhóm đã chốt cho từng cách đếm
SO_NHAN_DANH_SACH = 3  # cột danh sách giữ ba nhãn đầu, nên mốc đoán chung cũng đoán ba nhãn

COT_KET_QUA = [
    ("cot", "string"), ("cach_do", "string"),
    ("so_khach", "long"), ("giua_hai_ky", "double"),
    ("nhan_pho_bien", "string"), ("doan_nhan_pho_bien", "double"),
    ("so_khach_xen_ke", "long"), ("hai_nhom_xen_ke", "double"),
]


def trong_ky(giao_dich: DataFrame, ky: tuple) -> DataFrame:
    """Giữ giao dịch từ ngày đầu đến ngày cuối của kỳ, tính cả hai ngày đó."""
    return giao_dich.filter(F.col("t_dat").between(*ky))


def khach_du_dieu_kien(giao_dich: DataFrame, dem_theo: str, it_nhat: int, khach: str) -> DataFrame:
    """Những khách có từ it_nhat lượt mua (hoặc ngày mua) trở lên."""
    return (
        giao_dich
        .select(khach, *CACH_DEM[dem_theo])
        .distinct()
        .groupBy(khach)
        .agg(F.count("*").alias("so_lan"))
        .filter(F.col("so_lan") >= it_nhat)
        .select(khach)
    )


def chia_xen_ke(giao_dich: DataFrame, khach: str) -> tuple:
    """Đánh số ngày mua của từng khách, rồi tách ngày 1, 3, 5 và ngày 2, 4, 6."""
    theo_ngay = Window.partitionBy(khach).orderBy("t_dat")
    danh_so = giao_dich.withColumn("ngay_thu", F.dense_rank().over(theo_ngay))
    ngay_le = danh_so.filter(F.col("ngay_thu") % 2 == 1).drop("ngay_thu")
    ngay_chan = danh_so.filter(F.col("ngay_thu") % 2 == 0).drop("ngay_thu")
    return ngay_le, ngay_chan


def nhan_pho_bien(cap: DataFrame, nhan, so_nhan: int) -> list:
    """so_nhan nhãn nhiều khách có nhất. Hai nhãn ngang nhau thì lấy nhãn đứng trước, để lần nào cũng ra như nhau."""
    dem = cap.select(nhan.alias("nhan")).groupBy("nhan").agg(F.count("*").alias("so_khach"))
    return [d["nhan"] for d in dem.orderBy(F.desc("so_khach"), "nhan").limit(so_nhan).collect()]


def so_hai_ho_so(ho_so_1, ho_so_2, khach_xet, cot_nhan=(), cot_so=(), khach="customer_id", cot_danh_sach=()) -> dict:
    """So hai hồ sơ của cùng một khách. Trả về {tên cột: (số khách, kết quả, nhãn phổ biến, điểm mốc)}.

    Khách trống cột nào ở một trong hai hồ sơ thì không tính vào cột đó, kể cả khi tính hai mốc.
    Hồ sơ có hai dòng cho một khách thì báo lỗi, vì khách đó sẽ bị đếm nhiều lần.
    Hồ sơ thiếu khách thì in ra số khách thiếu, rồi coi như họ trống mọi cột.
    Cột nào không khách nào có đủ hai bên thì in ra tên cột, kết quả của cột đó để trống.
    """
    cot = [*cot_nhan, *cot_so, *cot_danh_sach]
    if not cot:
        raise ValueError("Cần ít nhất một cột trong cot_nhan, cot_so hoặc cot_danh_sach")

    def du_hai_ben(c):
        return F.col(f"{c}_1").isNotNull() & F.col(f"{c}_2").isNotNull()

    def phan_tram(c, dieu_kien):  # chỉ tính trên khách có đủ hai bên
        return F.round(100 * F.avg(F.when(du_hai_ben(c), dieu_kien.cast("int"))), 2)

    khach_xet = khach_xet.select(khach).distinct()
    so_khach_xet = khach_xet.count()
    da_cat = []
    try:
        # Tính xong và cất từng hồ sơ rồi mới ghép. Ghép thẳng thì Spark dựng cả hai cùng lúc, dễ hết RAM
        for so_thu_tu, ho_so in [(1, ho_so_1), (2, ho_so_2)]:
            can_so = ho_so.select(khach, F.lit(1).alias("co_dong"), *[F.col(c).alias(f"{c}_{so_thu_tu}") for c in cot])
            bang = khach_xet.join(can_so, khach, "left").cache()
            da_cat.append(bang)
            # cache() chỉ ghi lại ý định, đến first() Spark mới tính và cất
            so_dong, so_co = bang.agg(F.count("*"), F.count("co_dong")).first()
            if so_dong != so_khach_xet:
                raise ValueError(
                    f"Hồ sơ phải có đúng một dòng cho mỗi khách: {so_khach_xet:,} khách mà ra {so_dong:,} dòng"
                )
            if so_co < so_dong:
                print(f"Chú ý: hồ sơ thứ {so_thu_tu} thiếu {so_dong - so_co:,} trong {so_dong:,} khách được xét")
        cap = da_cat[0].drop("co_dong").join(da_cat[1].drop("co_dong"), khach)

        # Nhãn phổ biến nhất ở hồ sơ thứ nhất. Không dùng F.mode(deterministic=True) vì Spark 3.5 chưa có tham số đó
        pho_bien = {}
        for c in cot_nhan:
            pho_bien[c] = nhan_pho_bien(cap.filter(du_hai_ben(c)), F.col(f"{c}_1"), 1)
        for c in cot_danh_sach:  # tách danh sách ra từng nhãn rồi đếm
            pho_bien[c] = nhan_pho_bien(cap.filter(du_hai_ben(c)), F.explode(f"{c}_1"), SO_NHAN_DANH_SACH)

        can_tinh = [F.count_if(du_hai_ben(c)).alias(f"{c}_so_khach") for c in cot]
        for c in cot_nhan:
            can_tinh += [
                phan_tram(c, F.col(f"{c}_1") == F.col(f"{c}_2")).alias(f"{c}_ket_qua"),
                phan_tram(c, F.col(f"{c}_2").isin(pho_bien[c])).alias(f"{c}_moc"),
            ]
        for c in cot_so:
            chenh = F.abs(F.col(f"{c}_1") - F.col(f"{c}_2"))
            can_tinh.append(F.round(F.avg(chenh), 4).cast("double").alias(f"{c}_ket_qua"))
        for c in cot_danh_sach:
            trung = F.size(F.array_intersect(f"{c}_1", f"{c}_2"))
            trung_moc = sum((F.array_contains(f"{c}_2", nhan).cast("int") for nhan in pho_bien[c]), F.lit(0))
            can_tinh += [
                F.round(F.avg(F.when(du_hai_ben(c), trung)), 4).alias(f"{c}_ket_qua"),
                F.round(F.avg(F.when(du_hai_ben(c), trung_moc)), 4).alias(f"{c}_moc"),
            ]
        kq = cap.agg(*can_tinh).first().asDict()
    finally:  # chạy xong hay lỗi giữa chừng đều trả lại RAM
        for bang in da_cat:
            bang.unpersist()

    for c in cot:
        if kq[f"{c}_so_khach"] == 0:
            print(f"Chú ý: cột {c} không có khách nào đủ cả hai bên, xem lại hàm dựng hồ sơ")

    return {
        c: (kq[f"{c}_so_khach"], kq[f"{c}_ket_qua"], ", ".join(map(str, pho_bien.get(c, []))) or None, kq.get(f"{c}_moc"))
        for c in cot
    }


def kiem_tra_on_dinh(
    giao_dich: DataFrame,
    dung_ho_so,
    cot_nhan=(),
    cot_so=(),
    dem_theo: str = "luot",
    it_nhat: int | None = None,
    khach: str = "customer_id",
    hai_ky: tuple = HAI_KY,
    cot_danh_sach=(),
) -> DataFrame:
    """Hồ sơ của một khách có giữ nguyên giữa hai kỳ không. Mỗi cột cần kiểm tra ra một dòng.

    giao_dich   Bảng giao dịch, có cột khách, article_id, t_dat và các cột dung_ho_so cần.
    dung_ho_so  Hàm của bạn: nhận giao dịch của một kỳ, trả về mỗi khách một dòng.
                Mốc giá, hàng bán chạy, giá cao nhất của món phải tính bên trong hàm này,
                từ đúng các giao dịch được đưa vào. Nhờ vậy mỗi kỳ có mốc riêng.
    cot_nhan    Cột chữ, ví dụ ["preferred_channel"].
    cot_so      Cột số, ví dụ ["online_share"].
    dem_theo    "luot" cho món và giá, "ngay" cho kênh và thời điểm.
    it_nhat     Mỗi kỳ cần ít nhất bao nhiêu lượt hoặc ngày. Để trống thì lấy mức nhóm đã chốt: 5 lượt, 3 ngày.
    khach       Tên cột mã khách.
    cot_danh_sach  Cột danh sách ba nhãn đầu, ví dụ ["top3_garment_group"].

    Các cột của kết quả:
    so_khach            số khách đủ điều kiện ở cả hai kỳ và có giá trị ở cột đó trong cả hai hồ sơ
    giua_hai_ky         cột nhãn: % khách giữ nguyên. Cột số: chênh lệch tuyệt đối trung bình.
                        Cột danh sách: số nhãn trùng nhau trung bình, từ 0 đến 3
    nhan_pho_bien       nhãn nhiều khách có nhất ở kỳ đầu, đếm trên đúng số khách ở cột so_khach.
                        Cột danh sách: ba nhãn nằm trong danh sách của nhiều khách nhất
    doan_nhan_pho_bien  % khách đúng ở kỳ sau nếu đoán ai cũng có nhãn đó.
                        Cột danh sách: số nhãn trúng trung bình nếu đoán ai cũng có ba nhãn đó
    so_khach_xen_ke     số khách so được ở mốc xen kẽ
    hai_nhom_xen_ke     cùng cách đo như giua_hai_ky, nhưng so ngày mua 1, 3, 5 với 2, 4, 6

    Mốc xen kẽ gộp ngày mua của cả hai kỳ rồi mới chia, để mỗi nhóm có số ngày mua gần bằng một kỳ.
    Đây chỉ là mốc tham khảo: hai nhóm vẫn khác nhau về số lượt, thời điểm và hàng đang bán.
    Khoảng cách giữa giua_hai_ky và hai_nhom_xen_ke cho biết hai cách chia khác nhau bao nhiêu,
    không cho biết bao nhiêu khách đã đổi sở thích.

    Riêng khoảng cách giữa hai lần mua: chia xen kẽ làm khoảng cách dài ra khoảng gấp đôi,
    nên chênh lệch của hai mốc không so thẳng với nhau được.
    """
    if dem_theo not in CACH_DEM:
        raise ValueError('dem_theo phải là "luot" hoặc "ngay"')
    if it_nhat is None:
        it_nhat = IT_NHAT[dem_theo]

    ky_1, ky_2 = [trong_ky(giao_dich, ky) for ky in hai_ky]

    khach_xet = (
        khach_du_dieu_kien(ky_1, dem_theo, it_nhat, khach)
        .join(khach_du_dieu_kien(ky_2, dem_theo, it_nhat, khach), khach)
        .cache()
    )

    def so(giao_dich_1, giao_dich_2):
        return so_hai_ho_so(dung_ho_so(giao_dich_1), dung_ho_so(giao_dich_2), khach_xet,
                            cot_nhan, cot_so, khach, cot_danh_sach)

    try:
        hai_ky_kq = so(ky_1, ky_2)
        xen_ke_kq = so(*chia_xen_ke(ky_1.unionByName(ky_2), khach))
    finally:
        khach_xet.unpersist()

    # Bảng kết quả tạo bằng F.lit, không dùng createDataFrame: cách đó phải mở thêm tiến trình Python,
    # máy bận hoặc Windows chưa đặt PYSPARK_PYTHON thì lỗi ở ngay bước cuối
    dong = []
    cach_do_cua = {
        **dict.fromkeys(cot_nhan, "% giữ nguyên"),
        **dict.fromkeys(cot_so, "chênh lệch tuyệt đối trung bình"),
        **dict.fromkeys(cot_danh_sach, "số nhãn trùng trung bình"),
    }
    for c, cach_do in cach_do_cua.items():
        so_khach, ket_qua, nhan, moc = hai_ky_kq[c]
        dong.append((c, cach_do, so_khach, ket_qua, nhan, moc, xen_ke_kq[c][0], xen_ke_kq[c][1]))

    bang = F.array(*[
        F.struct(*[F.lit(gia_tri).cast(kieu).alias(ten) for gia_tri, (ten, kieu) in zip(d, COT_KET_QUA)])
        for d in dong
    ])
    return giao_dich.sparkSession.range(1).select(F.inline(bang))
