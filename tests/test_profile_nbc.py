"""Kiểm tra hồ sơ kênh và giá của Phát bằng các giao dịch giả lập."""

import sys
import unittest
from datetime import date
from pathlib import Path

from pyspark.sql import SparkSession

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
try:
    from profile_nbc import build_profile
finally:
    sys.path.pop(0)


class TestProfileNBC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spark = (SparkSession.builder.master("local[2]").appName("test-profile-nbc")
                 .config("spark.ui.enabled", "false")
                 .config("spark.sql.shuffle.partitions", "2").getOrCreate())
        cls.addClassCleanup(spark.stop)
        # Dùng ngày chốt riêng để phát hiện trường hợp hàm cố định ngày chốt.
        cls.cutoff = date(2020, 7, 1)
        customers = spark.sql("""
            SELECT * FROM VALUES ('gia'), ('ca_hai'), ('cua_hang'), ('moi'), ('doi'),
                ('du'), ('thieu_truoc'), ('thieu_sau') AS khach(customer_id)
        """)
        # Khoảng cách 0 là ngày chốt, -1 là ngày mai, 1 là hôm qua.
        transactions = spark.sql(f"""
            SELECT customer_id, article_id, date_sub(DATE '{cls.cutoff}', cach) AS t_dat,
                   kenh AS sales_channel_id, CAST(gia AS DOUBLE) AS price
            FROM VALUES
                ('gia','X',3,1,100), ('gia','X',3,1,80), ('gia','X',3,1,80),
                ('gia','Y',3,1,90), ('gia','Z',1,2,100), ('gia','X',-1,1,200),
                ('ca_hai','Z',0,1,100), ('ca_hai','Z',0,2,100),
                ('cua_hang','Y',0,1,100), ('moi','Z',-1,2,100),
                ('doi','Z',5,1,100), ('doi','Z',4,1,100), ('doi','Z',4,2,100),
                ('doi','Z',3,2,100), ('doi','Z',2,2,100), ('doi','Z',1,1,100),
                ('du','Z',180,1,100), ('du','Z',179,1,100), ('du','Z',140,1,100),
                ('du','Z',90,2,100), ('du','Z',89,2,100), ('du','Z',45,2,100),
                ('du','Z',0,1,100), ('du','Z',0,2,100),
                ('thieu_truoc','Z',179,1,100), ('thieu_truoc','Z',140,1,100),
                ('thieu_truoc','Z',89,2,100), ('thieu_truoc','Z',45,2,100),
                ('thieu_truoc','Z',0,1,100), ('thieu_truoc','Z',0,2,100),
                ('thieu_sau','Z',179,1,100), ('thieu_sau','Z',140,1,100),
                ('thieu_sau','Z',90,2,100), ('thieu_sau','Z',89,2,100),
                ('thieu_sau','Z',0,1,100), ('thieu_sau','Z',0,2,100)
            AS gd(customer_id, article_id, cach, kenh, gia)
        """)
        cls.rows = build_profile(customers, transactions, cls.cutoff).collect()
        cls.profiles = {r.customer_id: r for r in cls.rows}

    def test_gia_theo_luot_va_ngay_chot(self):
        self.assertEqual(len(self.rows), 8)
        self.assertEqual(len(self.profiles), 8)
        self.assertTrue(all(r.cutoff_date == self.cutoff for r in self.rows))
        r = self.profiles["gia"]
        # Đỉnh X là 100. Ba lượt chênh 20%, 10%, 0%. Chỉ lượt đầu vượt 10%.
        self.assertEqual((r._purchases, r.last_channel), (3, "online"))
        self.assertAlmostEqual(r.avg_below_peak, 0.10)
        self.assertAlmostEqual(r.below_peak_10_share, 1 / 3)

    def test_hai_kenh_cung_ngay(self):
        r = self.profiles["ca_hai"]
        self.assertEqual((r.store_days, r.online_days, r.both_days), (1, 1, 1))
        self.assertEqual((r.online_share, r.last_channel, r.preferred_channel), (0.5, "both", "online"))
        self.assertEqual((r.active_days_90d, r._purchases), (1, 1))

    def test_chi_mua_cua_hang_va_chua_mua(self):
        r = self.profiles["cua_hang"]
        self.assertEqual((r.online_share, r.preferred_channel, r.channel_pairs), (0, "store", 0))
        self.assertIsNone(r.channel_switch_rate)
        cold = self.profiles["moi"]
        self.assertEqual((cold.store_days, cold.online_days, cold.both_days), (0, 0, 0))
        for value in (cold.online_share, cold.preferred_channel, cold.last_channel,
                      cold.avg_below_peak, cold.below_peak_10_share, cold.channel_switch_rate):
            self.assertIsNone(value)

    def test_hoa_va_khong_noi_tat_qua_ngay_hai_kenh(self):
        r = self.profiles["doi"]
        self.assertEqual((r.store_days, r.online_days, r.preferred_channel), (3, 3, "store"))
        # store → both → online → online → store chỉ có hai cặp hợp lệ ở cuối.
        self.assertEqual((r.channel_pairs, r.channel_switch_rate), (2, 0.5))

    def test_hai_ky_90_ngay_can_it_nhat_ba_ngay_moi_ky(self):
        r = self.profiles["du"]
        self.assertEqual((r.active_days_prev90d, r.active_days_90d), (3, 3))
        self.assertAlmostEqual(r.online_share_90d, 3 / 4)
        self.assertAlmostEqual(r.online_share_delta_90d, 3 / 4 - 1 / 3)
        for key in ("thieu_truoc", "thieu_sau"):
            self.assertIsNone(self.profiles[key].online_share_delta_90d)


if __name__ == "__main__":
    unittest.main()
