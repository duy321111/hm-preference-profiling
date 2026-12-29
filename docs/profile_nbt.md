# Hồ sơ thời điểm mua — phần của Duy, M2

Job: `src/profile_nbt.py`. Mỗi khách trong bảng `customers` có đúng một dòng tại ngày chốt, mặc định **28/7/2020**. Khóa ghép với NBP/NBC là `(customer_id, cutoff_date)`.

## Quy ước

- Chỉ dùng giao dịch có `t_dat <= cutoff_date`; đếm ngày khác nhau, không đếm số món. Khách chỉ mua trong tương lai vẫn được xem là chưa có lịch sử tại ngày chốt.
- 365 ngày gồm ngày chốt và 364 ngày trước đó; 180 ngày gồm ngày chốt và 179 ngày trước đó. Hai đầu đều được tính.
- Nhịp mua dùng **toàn bộ lịch sử tới ngày chốt**. Cần ít nhất ba ngày mua, tức hai khoảng cách. Trung vị chẵn là trung bình hai giá trị giữa.
- Mùa và thứ dùng **365 ngày cuối**. Mùa theo tháng: 1 = tháng 12–2, 2 = tháng 3–5, 3 = tháng 6–8, 4 = tháng 9–11. Đây là quy ước lịch, không suy luận vị trí địa lý của khách. Thứ: 1 = thứ Hai, …, 7 = Chủ nhật.
- Nếu nhiều nhãn có cùng số ngày mua cá nhân, chọn nhãn có nhiều ngày mua trên toàn bộ khách trong cùng cửa sổ; nếu vẫn hòa, chọn mã nhỏ hơn. Không dùng giao dịch sau ngày chốt để phá hòa.
- Cột đếm của khách chưa mua bằng 0; ngày, khoảng cách, nhãn và tỷ trọng để NULL. Khách từng mua nhưng không mua trong 365 ngày cuối vẫn có ngày mua cuối và nhịp mua nếu đủ lịch sử; nhãn mùa/thứ để NULL.

## Định nghĩa cột

Tất cả cột đều ở cấp khách hàng tại ngày chốt. Nguồn là `customers.customer_id` và `transactions.(customer_id, t_dat)` của Silver; không cần bảng articles.

| Cột | Kiểu | Định nghĩa |
|---|---|---|
| `customer_id` | string | Khách trong danh sách đầy đủ, giữ nguyên ID |
| `cutoff_date` | date | Ngày cuối được phép quan sát |
| `purchase_days_all` | long | Số ngày mua khác nhau trong toàn bộ lịch sử tới ngày chốt |
| `purchase_days_365d` | long | Số ngày mua trong cửa sổ 365 ngày |
| `purchase_days_180d` | long | Số ngày mua trong cửa sổ 180 ngày |
| `last_purchase_date` | date | Ngày mua gần nhất không sau ngày chốt |
| `days_since_last` | int | Ngày chốt trừ ngày mua cuối |
| `median_gap_days` | double | Trung vị khoảng cách giữa các ngày mua liên tiếp, NULL khi dưới ba ngày mua |
| `preferred_weekday` | int | Thứ có nhiều ngày mua nhất trong 365 ngày |
| `preferred_weekday_share` | double | Số ngày mua ở thứ đứng đầu chia `purchase_days_365d` |
| `preferred_season` | int | Mùa có nhiều ngày mua nhất trong 365 ngày |
| `preferred_season_share` | double | Số ngày mua ở mùa đứng đầu chia `purchase_days_365d` |

Nhãn mùa/thứ hiện là **thuộc tính thử nghiệm**. Chưa kết luận giữ hay bỏ khi chưa có kết quả ổn định và phân bố theo CP3. Tỷ trọng mô tả lịch sử, không phải xác suất mua hàng tương lai.

## Chạy cùng pipeline của Phát

Sau khi `scripts/run_pipeline.ps1 -Step clean` hoàn tất và cluster đang chạy:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-master --executor-memory 512m /workspace/src/profile_nbt.py --output /output/profile_nbt_20200728 --report /output/profile_nbt_20200728_report.json --expected-customers 1371980 --expected-cold 52577
```

Job mặc định đọc Silver theo `config/paths.json`. Có thể đổi nguồn bằng `--input`, ngày chốt bằng `--cutoff YYYY-MM-DD`. Hai tham số số khách kỳ vọng chỉ áp dụng cho bộ dữ liệu đầy đủ tại ngày chốt chuẩn; bỏ chúng khi thử dữ liệu nhỏ. Đầu ra là một **thư mục Parquet**, có thể có nhiều part-file; khi bàn giao phải gửi cả thư mục. Job không ghi đè đầu ra đã tồn tại.

`--report` ghi JSON tổng hợp: số khách, khách không mua trong 365 ngày, độ phủ từng thuộc tính, phân vị 10/50/90 và phân bố nhãn mùa/thứ. File này không có ID khách và phải nằm ngoài thư mục Parquet; job không ghi đè báo cáo cũ.

Kiểm thử nhỏ, không cần dữ liệu H&M:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_profile_nbt.py
```

Kiểm thử bao gồm ranh giới cửa sổ, nhiều món cùng ngày, lịch sử dưới ba ngày mua, khách chưa mua, ngày tương lai và cách phá hòa. Job cũng kiểm tra đủ một dòng mỗi khách, quan hệ số ngày 180 ≤ 365 ≤ toàn bộ, giá trị NULL và ngày mua cuối trước ngày chốt, trước lẫn sau khi ghi Parquet.

## Kết quả chạy CP2

Kiểm tra ngày 29/12/2026:

- Hai kiểm thử dữ liệu nhỏ đã qua trên PySpark 4.3.0 cục bộ (131 giây). Bản cuối, bao gồm kiểm tra báo cáo tổng hợp, đã qua trên Spark 3.5.7 trong Docker (42,7 giây).
- Sau khi giải phóng dung lượng ổ D và khởi động lại, Docker hoạt động với hai Worker. Không reset hay xóa metadata Docker.
- Bronze sẵn có tại `data/m2-plan-worktree/spark_output/hm_v1` đã qua `validate_input.py`: 105.542 sản phẩm, 1.371.980 khách, 31.788.324 giao dịch. Không có lỗi bắt buộc; 15.861 khách thiếu tuổi được cảnh báo theo quy tắc của Phát.
- Đã chạy `clean_spark.py` với Bronze trên và đầu ra `/output/silver`. Cả ba bảng có số dòng trước/sau bằng nhau, log có `CLEANING_COMPLETED`. NBT chỉ dùng `customer_id` và `t_dat`, các cột không bị thay đổi bởi clean.
- Log kiểm tra, clean và dựng NBT lưu trong `data/nbt-*.log`, không đưa lên Git.
- Đã dựng `spark_output/profile_nbt_20200728/` trên Spark 3.5.7: 1.371.980 dòng, mỗi khách đúng một dòng, 52.577 khách chưa có lịch sử tại 28/7/2020. Kiểm tra trước ghi và sau khi đọc lại Parquet đều đạt. Dữ liệu đã lưu có `_SUCCESS`.
- Chưa có kết quả CP3 về ổn định giữa hai kỳ.

Job kết thúc với `PROFILE_NBT_COMPLETED`. Đầu ra gồm **200 part-file Parquet, tổng khoảng 94,5 MiB**, nằm trong `spark_output/profile_nbt_20200728/`. Báo cáo đầy đủ: `spark_output/profile_nbt_20200728_report.json`. Ngày mua cuối lớn nhất trong hồ sơ là **28/7/2020**.

| Thuộc tính | Số khách có giá trị | Độ phủ trên toàn bộ khách | Phân vị 10% / 50% / 90% |
|---|---:|---:|---|
| `purchase_days_all` | 1.371.980 | 100% | 1 / 3 / 16 ngày |
| `purchase_days_365d` | 1.371.980 | 100% | 0 / 1 / 8 ngày |
| `purchase_days_180d` | 1.371.980 | 100% | 0 / 1 / 4 ngày |
| `days_since_last` | 1.319.403 | 96,17% | 12 / 142 / 561 ngày |
| `median_gap_days` | 702.325 | 51,19% | 12 / 38 / 133 ngày |
| `preferred_weekday_share` | 983.303 | 71,67% | 0,286 / 0,5 / 1 |
| `preferred_season_share` | 983.303 | 71,67% | 0,375 / 0,667 / 1 |

Phân vị được tính bằng `percentile_approx` (độ chính xác 10.000), bỏ NULL. Cột đếm bao gồm cả khách có số ngày bằng 0; `median_gap_days` chỉ xét khách có ít nhất ba ngày mua. Trung vị khoảng cách của **từng khách** vẫn được tính chính xác bằng `percentile`, không dùng phép xấp xỉ trên.

- **336.100** khách có lịch sử nhưng không mua trong 365 ngày cuối.
- **617.078** khách có một hoặc hai ngày mua trong toàn bộ lịch sử; `median_gap_days` để NULL.
- **983.303** khách có nhãn mùa và thứ. **388.677** khách không có hai nhãn này, bằng 52.577 khách chưa mua cộng 336.100 khách không hoạt động trong cửa sổ.
- Nhãn thứ phổ biến nhất là **thứ Bảy**, 241.318 khách, chiếm **24,54% số khách có nhãn**. Nhãn mùa phổ biến nhất là **tháng 6–8**, 355.358 khách, chiếm **36,14% số khách có nhãn**. Các số này mô tả phân bố hồ sơ, chưa chứng minh khả năng dự đoán hoặc độ ổn định giữa các kỳ.

## Việc còn lại

- CP3: so hai kỳ 20/9/2018–28/7/2019 và 20/9/2019–28/7/2020; mỗi kỳ ít nhất ba ngày mua. Đối chiếu nhãn phổ biến chung và hai nhóm ngày xen kẽ.
- Bổ sung tỷ lệ khách kỳ đầu không mua kỳ sau và mức ổn định các thuộc tính. Kết hợp với độ phủ và phân bố ở trên để quyết định giữ/bỏ mùa và thứ.
- Gộp định nghĩa đã được ba người xác nhận vào `docs/data_dictionary.md`.
