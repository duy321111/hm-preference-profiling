# Hồ sơ món và mức giá, phần của Huy ở M2

Job [src/profile_nbp.py](../src/profile_nbp.py) đọc ba bảng Silver và tạo bảng `profile_nbp`: mỗi khách một dòng, cho biết khách hay mua nhóm hàng nào, màu gì, loại món gì và ở mức giá nào. Hồ sơ chỉ dùng giao dịch đến hết ngày chốt, mặc định 28/7/2020. Khóa ghép với bảng của Phát và Duy là `customer_id` và `cutoff_date`.

Quy ước lấy từ [README của M2](../ke-hoach/2026-12-28/README.md).

## Cách tính

1. **Lượt mua:** một khách, một mã món, một ngày tính một lượt. Mua ba chiếc cùng mã trong một ngày là 3 món nhưng 1 lượt. Mọi tỷ trọng đều đếm theo lượt.
2. **Mức giá:** so giá trong cùng `product_type_name`. Xếp các dòng giao dịch đến ngày chốt theo giá, cắt ở 1/3 và 2/3 số dòng, được `low`, `mid`, `high`. Một lượt có nhiều chiếc khác giá thì lấy giá thấp nhất.
3. **Nhãn đứng đầu:** nhãn có nhiều lượt nhất. Hòa thì chọn nhãn bán chạy hơn trên toàn bộ khách, vẫn hòa thì theo chữ cái. Riêng mức giá hòa thì ghi `mixed`.
4. **`Unknown`:** không được xếp hạng, nhưng vẫn nằm trong mẫu số khi tính tỷ trọng.
5. **Khách chưa mua đến ngày chốt:** vẫn có dòng, `is_cold_start = true`, hai cột đếm bằng 0, các cột còn lại trống.

Mốc giá và độ bán chạy cũng chỉ tính từ giao dịch đến ngày chốt, nên hồ sơ không nhìn trước tương lai.

## Định nghĩa cột

Mọi cột đều ở cấp khách hàng. Tên cột nguồn là tên trong Silver.

| Cột | Kiểu | Định nghĩa | Nguồn |
|---|---|---|---|
| `customer_id` | string | Mã khách, khóa ghép | `customers.customer_id` |
| `cutoff_date` | date | Ngày chốt, khóa ghép | Tham số `--cutoff` |
| `is_cold_start` | boolean | `true` nếu khách chưa mua lần nào đến ngày chốt | `transactions.customer_id`, `t_dat` |
| `purchase_count` | long | Số lượt mua | `transactions.article_id`, `t_dat` |
| `items_purchased` | long | Số món đã mua, đếm từng dòng giao dịch | Số dòng của `transactions` |
| `preferred_garment_group` | string | Nhóm trang phục có nhiều lượt nhất | `articles.garment_group_name` |
| `garment_group_share` | double | Số lượt của nhóm đứng đầu chia `purchase_count` | `articles.garment_group_name` |
| `top3_garment_group` | array&lt;string&gt; | Tối đa ba nhóm có nhiều lượt nhất, từ nhiều đến ít | `articles.garment_group_name` |
| `top3_garment_group_share` | array&lt;double&gt; | Tỷ trọng của ba nhóm đó, cùng thứ tự | `articles.garment_group_name` |
| `preferred_index_group` | string | Nhánh hàng có nhiều lượt nhất, ví dụ Ladieswear | `articles.index_group_name` |
| `index_group_share` | double | Số lượt của nhánh đứng đầu chia `purchase_count` | `articles.index_group_name` |
| `preferred_colour` | string | Nhóm màu có nhiều lượt nhất | `articles.colour_group_name` |
| `colour_share` | double | Số lượt của màu đứng đầu chia `purchase_count` | `articles.colour_group_name` |
| `top3_colour` | array&lt;string&gt; | Tối đa ba màu có nhiều lượt nhất | `articles.colour_group_name` |
| `top3_colour_share` | array&lt;double&gt; | Tỷ trọng của ba màu đó, cùng thứ tự | `articles.colour_group_name` |
| `preferred_product_type` | string | Loại món có nhiều lượt nhất, ví dụ Dress | `articles.product_type_name` |
| `product_type_share` | double | Số lượt của loại đứng đầu chia `purchase_count` | `articles.product_type_name` |
| `top3_product_type` | array&lt;string&gt; | Tối đa ba loại có nhiều lượt nhất | `articles.product_type_name` |
| `top3_product_type_share` | array&lt;double&gt; | Tỷ trọng của ba loại đó, cùng thứ tự | `articles.product_type_name` |
| `price_band` | string | Mức giá có nhiều lượt nhất: `low`, `mid`, `high`, hoặc `mixed` khi hòa | `transactions.price`, `articles.product_type_name` |
| `price_band_share` | double | Số lượt của mức đứng đầu chia `purchase_count`. Với `mixed` là tỷ trọng của một trong các mức đang hòa | `transactions.price`, `articles.product_type_name` |
| `price_level` | double | Trung bình các lượt, `low` = 1, `mid` = 2, `high` = 3 | `transactions.price`, `articles.product_type_name` |

Khi đọc bảng:

- Xem `purchase_count` trước. Tỷ trọng 1,0 của khách mới mua một lượt chưa nói được gì nhiều.
- `price` không phải tiền thật. `price_level` gần 3 nghĩa là khách hay mua món đắt so với loại của nó, không phải khách chi nhiều tiền.
- Ba tỷ trọng cộng lại có thể nhỏ hơn 1, vì còn nhãn ngoài ba giá trị đầu và lượt `Unknown`.
- Bảng chỉ giữ ba giá trị đầu cho dễ đọc. Khi chấm điểm gợi ý ở M3 thì dùng số đếm đầy đủ trong hàm `rank_labels`, trước khi cắt còn ba.

## Cách chạy

Tạo Silver và bật cluster theo [README](../README.md), rồi chạy từ thư mục gốc của repo:

```powershell
.\scripts\run_pipeline.ps1 -Step ingest
.\scripts\run_pipeline.ps1 -Step clean
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-master --executor-memory 512m /workspace/src/profile_nbp.py
```

Kết quả nằm ở `spark_output/profile_nbp_20200728/`, là một thư mục Parquet, khi gửi phải gửi cả thư mục. Job không ghi đè: chạy lại thì đổi `--output` sang tên mới. Ngày chốt khác thì thêm `--cutoff YYYY-MM-DD`.

Chạy test, không cần dữ liệu H&M:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_profile_nbp.py
```

## Job tự kiểm tra gì

Sau khi ghi, job đọc lại chính file đã lưu rồi đối chiếu với Silver. Sai một mục thì job dừng với `VALIDATION_FAILED`. Từng mục được ghi vào `spark_output/metadata/<run_id>.json` theo cách của Phát.

| Phép của nhóm | Mục kiểm tra |
|---|---|
| 1. Đủ dòng | Số dòng và số khách khác nhau bằng số khách trong `customers`, không có khách lạ |
| 2. Khách chưa có lịch sử | Số khách chưa mua bằng số khách không có giao dịch đến ngày chốt. Cột đếm bằng 0, cột sở thích trống |
| 3. Không nhìn trước tương lai | Tổng `items_purchased` bằng đúng số dòng giao dịch đến ngày chốt. Test còn thêm giao dịch sau ngày chốt và kiểm tra hồ sơ không đổi |
| Từng cột | Nhãn, tỷ trọng và danh sách ba giá trị đầu khớp nhau, `price_level` từ 1 đến 3, tỷ trọng lớn hơn 0 và không quá 1 |

Phép 4 dùng [src/kiem_tra_on_dinh.py](../src/kiem_tra_on_dinh.py), cả nhóm dùng chung. Hàm `build_preferences` tính lại mốc giá và độ bán chạy từ đúng các giao dịch được đưa vào, nên đưa thẳng vào được:

```python
from kiem_tra_on_dinh import kiem_tra_on_dinh
from profile_nbp import build_preferences

kiem_tra_on_dinh(
    transactions, lambda ky: build_preferences(ky, articles),
    cot_nhan=["preferred_garment_group", "preferred_index_group", "preferred_colour",
              "preferred_product_type", "price_band"],
    cot_so=["price_level"],
    cot_danh_sach=["top3_garment_group", "top3_colour", "top3_product_type"],
    dem_theo="luot",
).show(truncate=False)
```

## Kết quả chạy

Chạy ngày 29/12/2026 trên dữ liệu đầy đủ, Spark 3.5.7, cluster 2 worker, ngày chốt 28/7/2020. Job mất khoảng 6 phút, ghi ra 34 file Parquet, tổng 127 MB. Mọi mục tự kiểm tra đều đạt.

| Số đối chiếu | Kết quả |
|---|---:|
| Số dòng, mỗi khách một dòng | 1.371.980 |
| Khách chưa mua đến ngày chốt | 52.577 |
| Tổng số lượt (`purchase_count`) | 26.601.134 |
| Tổng số món (`items_purchased`) | 29.614.449 |
| Khách có `price_band = mixed` | 173.786 |

Bảng này khớp hoàn toàn với bảng dựng từ notebook của Huy trên PySpark 4.3.0: cùng 22 cột, cùng kiểu, không khách nào lệch giá trị ở cột nào.

8 test đạt trên cả Spark 3.5.7 và PySpark 4.3.0. Đoạn code phép 4 ở trên đã chạy thử trên 1% khách. Phép 4 trên toàn bộ khách và phép 5 chạy trong notebook của Huy, kết quả ở mục dưới.

## Giữ hay bỏ từng thuộc tính

Huy chốt ngày 30/12/2026: giữ cả năm thuộc tính. Loại món giữ để mô tả khách, chưa dùng để xếp hạng gợi ý.

| Thuộc tính | Nhãn hay gặp nhất | Giữ nguyên nhãn giữa hai kỳ | Đoán nhãn phổ biến cho mọi khách | Bỏ ra thì tỷ lệ trúng giảm | Quyết định |
|---|---|---:|---:|---:|---|
| Nhóm hàng | Jersey Fancy, 26,72% | 25,13% | 27,49% | 0,44 đến 1,09 điểm | Giữ |
| Nhánh hàng | Ladieswear, 75,79% | 77,20% | 84,74% | 0,18 đến 0,34 điểm | Giữ |
| Màu | Black, 69,76% | 69,95% | 81,69% | 0,10 đến 0,19 điểm | Giữ |
| Mức giá | `low`, 32,41% | 42,65% | 33,25% | 0,11 đến 0,22 điểm | Giữ |
| Loại món | Trousers, 24,99% | 23,87% | 26,48% | Chưa đo bằng PySpark | Giữ để mô tả |

- **Hai kỳ:** 20/9/2018 đến 28/7/2019 và 20/9/2019 đến 28/7/2020, trên khách có từ 5 lượt trở lên ở mỗi kỳ (370.361 khách).
- **Tỷ lệ trúng:** phần trăm khách mua ít nhất một trong 12 món được gợi ý trong 28 ngày sau ngày chốt. Khoảng giảm lấy từ bốn ngày chốt, xem bước 11 của [notebook kiểm chứng](../notebooks/kiem_chung_nbp_huy.ipynb).
