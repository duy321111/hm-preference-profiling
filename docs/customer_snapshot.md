# Snapshot hồ sơ khách hàng

Job `src/profile_snapshot.py` ghép ba bảng NBP, NBC và NBT đã được tạo trước thành một bản hồ sơ tại ngày chốt được truyền vào. Job dùng bảng khách hàng làm danh sách chuẩn và ghi kết quả kiểm tra bằng `PipelineMetadata`.

Ngày chốt, lịch chạy và cửa sổ tính thuộc tính vẫn cần nhóm thống nhất. Job này không tự tạo ba profile, không tự lọc giao dịch theo ngày và không áp đặt cửa sổ 180 hay 365 ngày. Mỗi job tạo profile phải dùng đúng ngày chốt và quy tắc tính đã thống nhất trước khi đưa kết quả vào đây.

## Đầu vào

- `customers` là bảng khách hàng chuẩn, với `customer_id` kiểu STRING.
- Dùng `--include-age` để lấy thêm `age` (INT) và `age_missing` (BOOLEAN) từ bảng Silver `customers`. Hồ sơ giữ `age = NULL` ở khách thiếu tuổi, và kiểm tra `age_missing` khớp với tình trạng thiếu tuổi trên bảng đã ghi.
- Ba bảng `profile_nbp`, `profile_nbc`, `profile_nbt` là Parquet, mỗi bảng có `customer_id` kiểu STRING và `cutoff_date` kiểu DATE.
- Các bảng phải có cùng tập khách với bảng chuẩn, mỗi khách một dòng và mọi dòng phải đúng ngày chốt được truyền vào. Tên cột ngoài hai khóa phải khác nhau. Nếu các nhánh có thêm cột trùng nhau, cần thống nhất ý nghĩa và đổi tên trước khi ghép.
- Bảng khách chuẩn hiện tại có thể không phản ánh danh sách khách thực sự tồn tại tại một thời điểm trong quá khứ. Cần chọn và ghi rõ phiên bản đầu vào phù hợp với mục đích phân tích.

Job chỉ xác nhận cột `cutoff_date` trong các profile. Nó không thể chứng minh dữ liệu giao dịch và mốc tính toán bên trong từng profile đã được lọc đúng ngày. Các job tạo profile và dữ liệu nguồn cần được kiểm chứng riêng.

## Chạy trên Docker

Ví dụ dưới đây dùng ngày **28/07/2020 để minh họa**, không ấn định ngày chốt của nhóm. Tạo từng profile trước và thay đường dẫn cho đúng với nơi đặt file. Các đường dẫn `/output/...` tương ứng với thư mục `spark_output/...` trên máy.

```powershell
docker compose -f compose.spark.yaml up -d

docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit `
    --master spark://spark-master:7077 `
    --conf spark.driver.host=spark-master `
    /workspace/src/profile_snapshot.py `
    --cutoff 2020-07-28 `
    --customers /output/silver/customers `
    --nbp /output/staging/profile_nbp_20200728 `
    --nbc /output/gold/profile_nbc `
    --nbt /output/staging/profile_nbt_20200728
```

Ví dụ giả định ba bảng đã tồn tại và đều chứa cùng ngày chốt. Cần chờ worker kết nối trước khi gửi job. Có thể đổi `--output-root` và `--metadata-dir` nếu cần dùng thư mục khác trong vùng `/output`.

Để tạo bản có tuổi khi đã có snapshot cùng ngày, thêm `--include-age --output-root /output/gold/customer_preference_profile_with_age` vào lệnh. Thư mục đầu ra khác giúp giữ cả hai phiên bản.

Job hiện dùng đường dẫn hệ thống tệp cục bộ. Trên Docker, các đường dẫn này được chia sẻ giữa các container qua volume `spark_output`. Chưa hỗ trợ trực tiếp URI lưu trữ từ xa như S3.

## Kết quả và kiểm tra

Mặc định, một ngày chốt tạo một thư mục:

```text
spark_output/gold/customer_preference_profile/
└── cutoff_date=2020-07-28/
    ├── data/                     # dữ liệu Parquet
    └── _SNAPSHOT_READY.json      # có sau khi kiểm tra thành công
```

Trước khi ghép, job kiểm tra bảng không rỗng, khóa hợp lệ và duy nhất, ngày chốt, tập khách so với bảng chuẩn và tên cột trùng nhau. Sau khi ghi, job đọc lại và kiểm tra khóa, ngày chốt, số dòng và tập khách. File JSON trong `spark_output/metadata/` lưu đường dẫn, ngày chốt, số dòng, kết quả kiểm tra và trạng thái của lần chạy.

Chỉ sử dụng đầu ra khi có `_SNAPSHOT_READY.json`. Job không ghi đè thư mục ngày chốt đã tồn tại. Nếu chạy thất bại, thư mục chưa hoàn tất được giữ để kiểm tra, cùng metadata có trạng thái `FAILED`. Sau khi tìm được nguyên nhân, có thể chọn `--output-root` khác cho lần thử tiếp theo hoặc xử lý thư mục lỗi theo quy trình của nhóm.

## NBC với ngày chốt khác

Trong notebook hoặc mã Python, truyền cùng một ngày chốt cho cả tính profile và ghi Gold. Ví dụ:

```python
cutoff = "2020-07-28"  # Ví dụ, thay bằng ngày nhóm đã chọn
profile = build_profile(customers, transactions, cutoff=cutoff)
# Lưu profile phân tích vào analysis_file theo workflow notebook hiện tại.
write_gold(analysis_file, gold_dir, cutoff=cutoff, customers_path=silver_customers_path)
```

`customers_path` là đường dẫn file hoặc thư mục Parquet customers dùng để đối chiếu tập khách. Nếu bỏ tham số này, hàm vẫn kiểm tra khóa và giá trị trong NBC nhưng không xác nhận được rằng profile chứa đủ mọi khách nguồn. Notebook hiện tại còn có các ô và đường dẫn gắn với mốc 28/07, nên cần cập nhật khi chạy một ngày khác.

## Kiểm thử

Với Docker Desktop và các container Spark của dự án đang chạy, chạy bộ kiểm thử snapshot bằng dữ liệu giả:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_profile_snapshot.py
```

Có thể kiểm thử phần tính NBC bằng Spark trong container:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_profile_nbc.py TestProfileNBC
```

Kiểm thử ghi Gold NBC cần thêm PyArrow, đã khai báo trong `pyproject.toml`. Ví dụ dưới đây dùng môi trường Python cục bộ đã cài các phụ thuộc của dự án:

```powershell
.\data\.nbc-check\Scripts\python.exe tests/test_profile_nbc.py TestWriteGoldNBC
```

Kiểm thử Spark cần quyền kết nối cục bộ giữa Python và JVM. Nếu chạy Spark trực tiếp trên Windows, việc ghi Parquet có thể cần cấu hình Hadoop và `winutils`. Hai lệnh Docker ở trên dùng Spark trên Linux nên không cần cấu hình đó.
