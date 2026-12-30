# Hồ sơ món, phần của Huy ở M2

Job [src/profile_nbp.py](../src/profile_nbp.py) đọc ba bảng Silver và tạo bảng `profile_nbp`: mỗi khách một dòng, cho biết khách hay mua nhóm hàng nào và màu gì. Hồ sơ chỉ dùng giao dịch đến hết ngày chốt, mặc định 28/7/2020. Khóa ghép với bảng của Phát và Duy là `customer_id` và `cutoff_date`.

Bảng có 9 cột. Bản trước (PR 22) có 22 cột. Theo góp ý của mentor ngày 30/12/2026, trong ba thuộc tính nhóm hàng, nhánh hàng và mức giá chỉ giữ một, và bỏ các cột đã nằm sẵn trong danh sách ba nhãn đầu. Lý do và cái giá phải trả ở mục [Giữ hay bỏ từng thuộc tính](#giữ-hay-bỏ-từng-thuộc-tính).

Quy ước lấy từ [README của M2](../ke-hoach/2026-12-28/README.md).

## Cách tính

1. **Lượt mua:** một khách, một mã món, một ngày tính một lượt. Mua ba chiếc cùng mã trong một ngày là 3 món nhưng 1 lượt. Mọi tỷ trọng đều đếm theo lượt.
2. **Xếp hạng nhãn:** nhãn nhiều lượt hơn đứng trước, giữ tối đa ba nhãn. Hòa thì nhãn bán chạy hơn trên toàn bộ khách đứng trước, vẫn hòa thì theo chữ cái.
3. **`Unknown`:** không được xếp hạng, nhưng vẫn nằm trong mẫu số khi tính tỷ trọng.
4. **Khách chưa mua đến ngày chốt:** vẫn có dòng, `is_cold_start = true`, hai cột đếm bằng 0, bốn cột danh sách trống.

Độ bán chạy cũng chỉ tính từ giao dịch đến ngày chốt, nên hồ sơ không nhìn trước tương lai.

## Định nghĩa cột

Mọi cột đều ở cấp khách hàng. Tên cột nguồn là tên trong Silver.

| Cột | Kiểu | Định nghĩa | Nguồn |
|---|---|---|---|
| `customer_id` | string | Mã khách, khóa ghép | `customers.customer_id` |
| `cutoff_date` | date | Ngày chốt, khóa ghép | Tham số `--cutoff` |
| `is_cold_start` | boolean | `true` nếu khách chưa mua lần nào đến ngày chốt | `transactions.customer_id`, `t_dat` |
| `purchase_count` | long | Số lượt mua | `transactions.article_id`, `t_dat` |
| `items_purchased` | long | Số món đã mua, đếm từng dòng giao dịch | Số dòng của `transactions` |
| `top3_garment_group` | array&lt;string&gt; | Tối đa ba nhóm hàng có nhiều lượt nhất, từ nhiều đến ít | `articles.garment_group_name` |
| `top3_garment_group_share` | array&lt;double&gt; | Số lượt của từng nhóm đó chia `purchase_count`, cùng thứ tự | `articles.garment_group_name` |
| `top3_colour` | array&lt;string&gt; | Tối đa ba màu có nhiều lượt nhất, từ nhiều đến ít | `articles.colour_group_name` |
| `top3_colour_share` | array&lt;double&gt; | Số lượt của từng màu đó chia `purchase_count`, cùng thứ tự | `articles.colour_group_name` |

Khi đọc bảng:

- Nhãn đứng đầu là phần tử đầu tiên: `top3_garment_group[0]`, tỷ trọng của nó là `top3_garment_group_share[0]`.
- Xem `purchase_count` trước. Tỷ trọng 1,0 của khách mới mua một lượt chưa nói được gì nhiều.
- Danh sách có thể ngắn hơn ba. Danh sách trống mà `is_cold_start = false` nghĩa là khách có mua, nhưng mọi món đã mua đều ghi `Unknown` ở cột đó.
- Các tỷ trọng cộng lại có thể nhỏ hơn 1, vì còn nhãn ngoài ba giá trị đầu và lượt `Unknown`.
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
| Từng danh sách | Nhãn và tỷ trọng cùng trống hoặc cùng dài 1 đến 3, không có `Unknown`, không trùng nhãn. Tỷ trọng lớn hơn 0, không quá 1, xếp giảm dần, cộng lại không quá 1 |
| Không mất danh sách | Số khách có danh sách nhóm hàng, màu bằng số khách từng mua ít nhất một món có nhãn khác `Unknown` ở cột đó |

Phép 4 dùng [src/kiem_tra_on_dinh.py](../src/kiem_tra_on_dinh.py), cả nhóm dùng chung. Hàm `build_preferences` tính lại độ bán chạy từ đúng các giao dịch được đưa vào, nên đưa thẳng vào được:

```python
from kiem_tra_on_dinh import kiem_tra_on_dinh
from profile_nbp import build_preferences

kiem_tra_on_dinh(
    transactions, lambda ky: build_preferences(ky, articles),
    cot_danh_sach=["top3_garment_group", "top3_colour"],
    dem_theo="luot",
).show(truncate=False)
```

## Kết quả chạy

Chạy ngày 30/12/2026 trên dữ liệu đầy đủ, ngày chốt 28/7/2020, bằng Spark 3.5.7 chạy thẳng trên máy Huy, đọc từ ba file CSV gốc. Bản 9 cột chưa chạy lại trên cluster Docker từ Silver. Mọi mục tự kiểm tra đều đạt.

| Số đối chiếu | Kết quả |
|---|---:|
| Số dòng, mỗi khách một dòng | 1.371.980 |
| Khách chưa mua đến ngày chốt | 52.577 |
| Tổng số lượt (`purchase_count`) | 26.601.134 |
| Tổng số món (`items_purchased`) | 29.614.449 |
| Khách có danh sách nhóm hàng | 1.316.504 |
| Khách có danh sách màu | 1.319.382 |

So với bảng 22 cột của PR 22: 9 cột này cùng tên, cùng thứ tự, cùng kiểu, và không khách nào lệch giá trị ở cột nào. Ai đang dùng bảng cũ chỉ cần `select` 9 cột này là có bảng mới.

12 test đạt trên cả Spark 3.5.7 và PySpark 4.3.0. Đoạn code phép 4 ở trên đã chạy trên toàn bộ khách, kết quả ở mục [Giữ hay bỏ từng thuộc tính](#giữ-hay-bỏ-từng-thuộc-tính).

## Phân bố từng cột

Tính trên bảng 9 cột tại ngày chốt 28/7/2020.

| Cột | Trống | Số giá trị khác nhau | Hay gặp nhất |
|---|---:|---:|---|
| `customer_id` | 0% | 1.371.980 | Mỗi khách một mã |
| `cutoff_date` | 0% | 1 | 2020-07-28 |
| `is_cold_start` | 0% | 2 | `false` 96,2%, `true` 3,8% (52.577 khách) |
| `purchase_count` | 0% | 614 | Trung vị 8, lớn nhất 1.519 |
| `items_purchased` | 0% | 714 | Trung vị 9, lớn nhất 1.754 |
| `top3_garment_group` | 4,04% | 20 nhãn | Jersey Fancy đứng đầu ở 26,7% khách |
| `top3_garment_group_share` | 4,04% | Số từ 0 đến 1 | Trung vị của nhãn đứng đầu 0,400 |
| `top3_colour` | 3,83% | 49 nhãn | Black đứng đầu ở 69,8% khách |
| `top3_colour_share` | 3,83% | Số từ 0 đến 1 | Trung vị của nhãn đứng đầu 0,429 |

Nhóm hàng trống ở 55.476 khách: 52.577 khách chưa mua và 2.899 khách chỉ mua món ghi `Unknown`. Màu trống ở 52.598 khách, trong đó chỉ 21 khách đã mua. Tính theo lượt, `Unknown` chiếm 1,25% ở nhóm hàng (332.951 lượt, 3.873 mã món) và 0,02% ở màu.

**Hai cột đếm.** Khách từ 5 lượt trở lên là 867.094 người.

| Cột | Nhóm khách | 10% | 25% | 50% | 75% | 90% | Trung bình |
|---|---|---:|---:|---:|---:|---:|---:|
| `purchase_count` | Toàn bộ, kể cả chưa mua | 1 | 3 | 8 | 23 | 50 | 19,39 |
| `purchase_count` | Từ 5 lượt | 6 | 9 | 17 | 36 | 67 | 29,50 |
| `items_purchased` | Toàn bộ, kể cả chưa mua | 1 | 3 | 9 | 25 | 56 | 21,59 |
| `items_purchased` | Từ 5 lượt | 6 | 9 | 18 | 39 | 74 | 32,82 |

Hai cột gần như đi cùng nhau (tương quan 0,989). Giữ cả hai vì `purchase_count` là mẫu số của mọi tỷ trọng, còn `items_purchased` dùng để kiểm tra không rơi giao dịch.

**Nhãn đứng đầu.** Phần trăm tính trên khách có nhãn.

| | Nhóm hàng, mọi khách có nhãn | Nhóm hàng, từ 5 lượt | Màu, mọi khách có nhãn | Màu, từ 5 lượt |
|---|---:|---:|---:|---:|
| Số khách có nhãn | 1.316.504 | 867.053 | 1.319.382 | 867.094 |
| Hạng 1 | Jersey Fancy 26,7% | Jersey Fancy 29,6% | Black 69,8% | Black 79,5% |
| Hạng 2 | Under-, Nightwear 11,7% | Under-, Nightwear 12,7% | White 8,6% | White 7,8% |
| Hạng 3 | Jersey Basic 11,6% | Jersey Basic 12,3% | Dark Blue 5,8% | Dark Blue 4,7% |
| Hạng 4 | Trousers 9,7% | Swimwear 10,5% | Light Beige 1,8% | Light Beige 1,1% |
| Hạng 5 | Swimwear 9,5% | Trousers 9,0% | Blue 1,7% | Blue 1,0% |
| Hạng 6 | Knitwear 6,3% | Blouses 6,3% | Light Pink 1,2% | Light Pink 0,7% |
| Số nhãn từng đứng đầu | 20 | 20 | 49 | 47 |
| Hai nhãn đầu bằng lượt nhau | 20,4% | 17,7% | 21,6% | 13,8% |
| Số nhãn trung bình trong danh sách | 2,47 | 2,92 | 2,56 | 2,97 |

**Tỷ trọng của nhãn đứng đầu** (phần tử đầu của cột `_share`).

| Cột | Nhóm khách | 10% | 25% | 50% | 75% | 90% | Trung bình | Bằng đúng 1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Nhóm hàng | Mọi khách có nhãn | 0,209 | 0,273 | 0,400 | 0,667 | 1 | 0,504 | 19,2% |
| Nhóm hàng | Từ 5 lượt | 0,193 | 0,238 | 0,323 | 0,429 | 0,600 | 0,365 | 1,7% |
| Màu | Mọi khách có nhãn | 0,235 | 0,308 | 0,429 | 0,600 | 1 | 0,497 | 15,6% |
| Màu | Từ 5 lượt | 0,209 | 0,273 | 0,362 | 0,463 | 0,600 | 0,384 | 0,5% |

Ba nhãn đầu cộng lại phủ trung bình 79,8% số lượt của khách ở nhóm hàng và 78,0% ở màu.

Màu lệch hẳn về Black, nên nhãn màu đứng đầu ít phân biệt được khách. Điểm khác nhau nằm ở tỷ trọng và ở màu thứ hai, thứ ba. Nhóm hàng trải đều hơn. Khoảng một phần năm khách có hai nhãn đầu bằng lượt nhau, nên đọc cả danh sách thay vì chỉ nhãn đứng đầu.

## Rà nhãn trong `articles`

Mentor nhắc các nhãn cùng nghĩa phải gộp về một tên. Rà cả 11 cột nhãn trên 105.542 mã món: khác hoa thường, số ít và số nhiều, dấu cách, thứ tự từ. Không cột nào có ô trống hay dấu cách thừa ở hai đầu.

| Cột | Số nhãn | Kết quả |
|---|---:|---|
| `garment_group_name` | 21 | Sạch, đang dùng trong bảng |
| `colour_group_name` | 50 | Sạch, đang dùng trong bảng |
| `index_group_name` | 5 | Sạch |
| `index_name` | 10 | Sạch |
| `product_group_name` | 19 | Sạch |
| `graphical_appearance_name` | 30 | Sạch |
| `section_name` | 56 | Sạch, có ba chỗ cần biết ở dưới |
| `product_type_name` | 131 | 3 cặp ghi hai kiểu, gộp xong còn 128. Phải đổi tên 28 mã, 0,034% số lượt |
| `department_name` | 250 | 9 nhóm ghi nhiều kiểu, gộp xong còn 239. Phải đổi tên 6.126 mã, 7,1% số lượt |
| `perceived_colour_master_name` | 20 | Có cả `Unknown` (685 mã) và `undefined` (105 mã), chưa gộp |
| `perceived_colour_value_name` | 8 | Có cả `Unknown` (28 mã) và `Undefined` (105 mã), chưa gộp |

Hai cột được giữ đều sạch, nên job không phải đổi tên nhãn nào.

- **`product_type_name`:** Earring và Earrings, Flat shoe và Flat shoes, Dog Wear và Dog wear. Còn 11 nhóm tên chỉ nghi là cùng nghĩa, ví dụ Beanie và Hat/beanie (475 mã phải đổi tên, 0,241% số lượt), chưa gộp vì nguồn không nói chúng là một.
- **`department_name`:** nhóm lớn nhất là Trouser và Trousers (7,9% số lượt), Dress và Dresses (5,7%), Jersey Fancy và Jersey fancy (4,5%). Còn lại là Denim Trousers, Tops Woven, Skirt, Other Accessories, Promotion/Other/Offer và Jacket. Các kiểu ghi này có `department_no` khác nhau, thường thuộc các nhánh hàng khác nhau. Nếu sau này dùng cột này thì chỉ gộp tên để đọc, giữ nguyên mã.
- **`section_name`:** `Men Other` (25 mã) và `Men Other 2` (190 mã) là hai tên riêng trong nguồn, không gộp. Hai tên bị cắt cụt ngay từ nguồn là "Womens Nightwear, Socks & Tigh" và "Kids Accessories, Swimwear & D", cộng lại 3.297 mã, 3,54% số lượt.
- **`Unknown` và `undefined`:** chưa gộp vì hai nhãn có thể khác nghĩa. Cả 105 mã `undefined` đều có `colour_group_name` là `Other`.

## Giữ hay bỏ từng thuộc tính

Huy chốt ngày 30/12/2026, sau góp ý của mentor: bảng giữ **nhóm hàng và màu**. Code bản 22 cột nằm ở commit `cec8b13` (PR 22), làm phương án dự phòng.

| Thuộc tính | Nhãn hay gặp nhất | Giữ nguyên nhãn giữa hai kỳ | Đoán nhãn phổ biến cho mọi khách | Quyết định |
|---|---|---:|---:|---|
| Nhóm hàng | Jersey Fancy, 26,7% | 25,1% | 27,5% | Giữ. Chi tiết và đoán trúng tốt nhất trong ba thuộc tính phải chọn một |
| Màu | Black, 69,8% | 70,0% | 81,7% | Giữ. Kèm nhóm hàng thì tăng tỷ lệ trúng ở cả bốn ngày chốt |
| Nhánh hàng | Ladieswear, 75,8% | 77,2% | 84,7% | Bỏ. Chỉ có 5 nhãn và ba phần tư khách cùng một nhãn |
| Mức giá | `low`, 32,4% | 42,7% | 33,3% | Tạm bỏ, chờ mentor xác nhận có cần `price_level` không |
| Loại món | Trousers, 25,0% | 23,9% | 26,5% | Bỏ. Chưa dùng để xếp hạng, và nhóm hàng đã mô tả khách ở mức gọn hơn |

Hai kỳ là 20/9/2018 đến 28/7/2019 và 20/9/2019 đến 28/7/2020, trên 370.361 khách có từ 5 lượt trở lên ở mỗi kỳ.

### Nhóm hàng không ổn định

Đoán theo từng khách đúng 25,1%, thấp hơn đoán ai cũng thích Jersey Fancy (27,5%). So cả ba nhãn đầu thì cũng vậy:

| Cột | Trùng giữa hai kỳ | Đoán ba nhãn phổ biến cho mọi khách | Trùng giữa hai nhóm ngày mua xen kẽ |
|---|---:|---:|---:|
| `top3_garment_group` | 1,27 | 1,29 | 1,43 |
| `top3_colour` | 1,52 | 1,74 | 1,66 |

Vì vậy đừng đọc nhãn đứng đầu như sở thích cố định. Lý do giữ nhóm hàng là khi dùng cả số đếm để xếp hạng món thì gợi ý trúng nhiều hơn hàng bán chạy, như bảng dưới.

### Bỏ bớt thuộc tính thì mất bao nhiêu

**Tỷ lệ trúng** là phần trăm khách mua ít nhất một trong 12 món được gợi ý trong 28 ngày sau ngày chốt. Mỗi cách xếp lại 200 món bán chạy nhất 7 ngày cuối. Trừ hai dòng cuối, mọi dòng dùng số đếm đầy đủ, không cắt còn ba nhãn.

| Cách gợi ý | 28/7/2019 | 31/1/2020 | 30/6/2020 | 28/7/2020 |
|---|---:|---:|---:|---:|
| Hàng bán chạy | 3,88% | 4,89% | 2,57% | 4,92% |
| Nhánh hàng + màu | 3,79% | 5,26% | 3,30% | 5,20% |
| Mức giá + màu | 3,75% | 5,07% | 3,14% | 4,98% |
| **Nhóm hàng + màu** | 4,06% | 6,03% | 3,71% | 5,50% |
| `section_name` + màu | 4,16% | 6,30% | 4,02% | 5,88% |
| Nhóm hàng + nhánh hàng + màu + mức giá | 4,33% | 6,58% | 4,16% | 5,99% |
| Chỉ dùng những gì lưu trong bảng 22 cột | 4,09% | 5,94% | 3,91% | 5,36% |
| Chỉ dùng những gì lưu trong bảng 9 cột | 4,02% | 5,79% | 3,61% | 5,32% |

- **Được:** bảng gọn, mỗi ý chỉ ghi một chỗ. Trong ba thuộc tính phải chọn một, nhóm hàng cho tỷ lệ trúng cao nhất ở cả bốn ngày chốt.
- **Mất:** so với đủ bốn thuộc tính, nhóm hàng + màu trúng ít hơn 0,27 đến 0,55 điểm phần trăm. Mức giảm vượt sai số 95% ở cả bốn ngày chốt.
- **Để sang M3:** tính điểm từ số đếm đầy đủ lấy từ giao dịch, không lấy từ ba nhãn trong bảng. M3 được dùng lại nhánh hàng và mức giá nếu cần. `section_name` hơn nhóm hàng ở cả bốn ngày chốt (0,11 đến 0,38 điểm), nên thử ở M3.
- **Về `price_level`:** thêm cột này vào bảng 9 cột rồi nội suy ngược ra ba mức giá để chấm điểm thì kém bảng 9 cột ở 3 trên 4 ngày chốt (−0,22, −0,09, +0,07, −0,10 điểm). Kết quả này chỉ nói về cách nội suy đó. Khi có đủ tỷ trọng của ba mức giá thì tỷ lệ trúng tăng 0,06 đến 0,18 điểm, nên chưa thể nói giá vô ích cho mô hình ở M4.

Các số trong bảng tỷ lệ trúng tính bằng PySpark trên toàn bộ khách có mua trong 28 ngày đó (219.501 đến 247.781 khách mỗi ngày chốt). Phép thử với đủ bốn thuộc tính nằm ở bước 11 của [notebook kiểm chứng](../notebooks/kiem_chung_nbp_huy.ipynb). Các dòng còn lại chạy ngoài notebook, chưa đưa code lên repo.
