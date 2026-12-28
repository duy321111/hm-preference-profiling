# Cơ sở dữ liệu H&M trên DuckDB

Database local `data/hm_full.duckdb` dùng ba tệp CSV từ cuộc thi H&M Personalized Fashion Recommendations. File database được tạo trên mỗi máy bằng [script nạp dữ liệu](../src/ingest_duckdb.py).

```powershell
python -m pip install duckdb
python src/ingest_duckdb.py --csv-dir "D:\Downloads"
```

Đổi đường dẫn trên theo thư mục CSV của máy bạn. Chạy từ thư mục gốc repo. Mặc định script nạp toàn bộ lịch sử và tạo `data/hm_full.duckdb`.

| Bảng | CSV nguồn | Số dòng |
|---|---|---:|
| `transactions` | `transactions_train.csv` | 31.788.324 |
| `customers` | `customers.csv` | 1.371.980 |
| `articles` | `articles.csv` | 105.542 |

Giao dịch trải từ **20/09/2018 đến 22/09/2020**. Kiểu cột bên dưới được kiểm tra trực tiếp trên database đã nạp.

## Phân công theo bảng

| Bảng | Người phụ trách | Phần mô tả hoặc phân tích |
|---|---|---|
| `transactions` | Duy | Mô tả 5 cột, nguồn xác nhận kênh bán, giá và cách ghi nhận hàng trả lại. Phân tích mua lặp, ngày cao điểm và nhịp mua lại ([PR 8](https://github.com/duy321111/hm-preference-profiling/pull/8)). |
| `customers` | Huy | Mô tả ý nghĩa, giá trị và nguồn của 7 cột. Phân tích hai điểm lạ: `FN` và `Active` trống khoảng 2/3, và một mã bưu chính đông bất thường ([PR 9](https://github.com/duy321111/hm-preference-profiling/pull/9)). |
| `articles` | Phát | **Mô tả:** Ý nghĩa 25 cột sản phẩm, mã mặt hàng, mã mẫu và các thuộc tính loại hàng, nhóm hàng, màu, họa tiết, bộ phận và mô tả sản phẩm. <br> **Phân tích:** Giá nằm dưới 1 và phép thử nhân 590; một mã hàng có nhiều mức giá; nhóm `garment_group_name = Unknown` và khả năng gợi ý nhóm từ các biến thể cùng `product_code`. Giữ giá gốc, chưa coi giá thấp hơn mức cao nhất là giảm giá và không tự điền lại nhóm `Unknown` ([notebook của Phát](https://github.com/duy321111/hm-preference-profiling/blob/phat/notebooks/eda_trdphat.ipynb)). |

Cả nhóm dùng chung schema và khóa nối. Khi phân tích giao dịch theo nhóm hàng hoặc nhóm khách, nối các bảng cần thiết theo phần [cách nối bảng](#cách-nối-bảng). Chi tiết nằm trong [kế hoạch M1](../ke-hoach/2026-12-22/README.md).

## `transactions`

Nguồn `transactions_train.csv`. Một dòng mua một mặt hàng trong ngày.

| Cột | Kiểu DuckDB | Ý nghĩa |
|---|---|---|
| `t_dat` | `DATE` | Ngày mua. Dữ liệu có độ chi tiết theo ngày. |
| `customer_id` | `VARCHAR` | Mã khách hàng, liên kết với bảng customers. |
| `article_id` | `VARCHAR` | Mã mặt hàng, liên kết với bảng articles. |
| `price` | `DOUBLE` | Giá trị giá do H&M cung cấp để phân tích. H&M không công bố giá thật; số trong bảng không biểu thị giá theo một loại tiền tệ cụ thể. Xem [xác nhận về giá](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/discussion/306016). |
| `sales_channel_id` | `INTEGER` | Mã kênh bán. H&M xác nhận **1 là cửa hàng, 2 là trực tuyến**. Xem [phản hồi của ban tổ chức](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/discussion/305952). |

**Lưu ý về hàng trả lại:** H&M xác nhận bảng chứa tất cả giao dịch đã xảy ra, kể cả món bị trả lại sau đó. Bảng không có cột đánh dấu trả hàng nên chưa thể xác định khách đã giữ món nào. Khi xây hồ sơ sở thích, lượt mua là tín hiệu cần kiểm chứng thêm. [Phản hồi của FridaRim — Competition Host](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/discussion/305952).

## `customers`

Nguồn `customers.csv`. Một khách hàng.

| Cột | Kiểu DuckDB | Ý nghĩa | Giá trị trong dữ liệu | Nguồn định nghĩa |
|---|---|---|---|---|
| `customer_id` | `VARCHAR` | Mã định danh khách hàng, dùng để nối với `transactions`. | Chuỗi 64 ký tự, không trùng, không trống. | Cộng đồng |
| `FN` | `DOUBLE` | Khách có nhận bản tin Fashion News của H&M hay không. | `1`: 476.930 khách (34,8%). NULL: 895.050 (65,2%). Không có giá trị `0`. | H&M |
| `Active` | `DOUBLE` | Khách còn nhận liên lạc từ H&M hay không. Cột này không cho biết khách còn mua hàng hay không. | `1`: 464.404 khách (33,8%). NULL: 907.576 (66,2%). Không có giá trị `0`. | H&M |
| `club_member_status` | `VARCHAR` | Trạng thái hội viên của khách. | `ACTIVE` 1.272.491, `PRE-CREATE` 92.960, `LEFT CLUB` 467, NULL 6.062. | Cộng đồng |
| `fashion_news_frequency` | `VARCHAR` | Tần suất nhận bản tin Fashion News. | `NONE` 877.711, `Regularly` 477.416, `Monthly` 842, `None` 2, NULL 16.009. | Cộng đồng |
| `age` | `BIGINT` | Tuổi của khách. | Từ 16 đến 99, trung vị 32. NULL: 15.861 khách (1,2%). | Cộng đồng |
| `postal_code` | `VARCHAR` | Mã bưu chính đã ẩn danh. Có thể nhóm khách theo mã, nhưng không biết mã đó là khu vực nào. | Chuỗi 64 ký tự, 352.899 mã khác nhau, không trống. | Cộng đồng |

Nguồn định nghĩa:

- **H&M:** người tổ chức cuộc thi (FridaRim) [trả lời trên diễn đàn Kaggle](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/discussion/305952).
- **Cộng đồng:** [từ điển cột trên Hugging Face](https://huggingface.co/datasets/einrafh/hnm-fashion-recommendations-data) do người dùng einrafh viết, H&M chưa xác nhận. Trang này ghi ngược `sales_channel_id` so với câu trả lời của H&M, nên cần đối chiếu trước khi dùng.

Lưu ý khi dùng bảng `customers`:

- Chưa tìm thấy nguồn giải thích NULL ở `FN` và `Active`. Nếu coi NULL là "không", hãy ghi rõ đó là giả định của nhóm.
- `FN` và `fashion_news_frequency` không khớp hoàn toàn: 2.119 khách có `FN` NULL nhưng tần suất là `Regularly` hoặc `Monthly`, và 791 khách có `FN = 1` nhưng tần suất là `NONE` hoặc `None`.
- Trong `fashion_news_frequency`, chữ `NONE`, chữ `None` và NULL là ba giá trị khác nhau. Khi phân tích, nên để NULL thành nhóm riêng.
- Chưa tìm thấy nguồn giải thích nhãn `PRE-CREATE`.
- Một mã bưu chính có tới 120.303 khách, trong khi mã đứng thứ hai chỉ có 261. Chưa rõ nguyên nhân, nên tách mã này ra khi phân tích theo khu vực.
- 9.699 khách không có giao dịch nào trong `transactions`.

## `articles`

Nguồn `articles.csv`. Một mã mặt hàng trong danh mục.

| Cột | Kiểu DuckDB | Ý nghĩa |
|---|---|---|
| `article_id` | `VARCHAR` | Mã mặt hàng; dùng để nối với bảng transaction |
| `product_code` | `VARCHAR` | Mã mẫu sản phẩm, có thể dùng chung cho nhiều biến thể. |
| `prod_name` | `VARCHAR` | Tên sản phẩm trong danh mục. |
| `product_type_no` | `BIGINT` | Mã loại sản phẩm. |
| `product_type_name` | `VARCHAR` | Tên phân loại sản phẩm, ví dụ Trousers hoặc Sweater. |
| `product_group_name` | `VARCHAR` | Nhóm phân loại rộng hơn loại sản phẩm. ví dụ: trang phục thân trên/ trang phục mặc bên trong |
| `graphical_appearance_no` | `BIGINT` | Mã kiểu họa tiết. |
| `graphical_appearance_name` | `VARCHAR` | Tên kiểu họa tiết, ví dụ Solid hoặc Stripe. |
| `colour_group_code` | `VARCHAR` | Mã nhóm màu. |
| `colour_group_name` | `VARCHAR` | Tên nhóm màu. |
| `perceived_colour_value_id` | `BIGINT` | Mã sắc độ cảm nhận. |
| `perceived_colour_value_name` | `VARCHAR` | Tên sắc độ cảm nhận, ví dụ Light hoặc Dark. |
| `perceived_colour_master_id` | `BIGINT` | Mã nhóm màu cảm nhận chính. |
| `perceived_colour_master_name` | `VARCHAR` | Tên nhóm màu cảm nhận chính. |
| `department_no` | `BIGINT` | Mã bộ phận trong danh mục. |
| `department_name` | `VARCHAR` | Tên bộ phận trong danh mục. |
| `index_code` | `VARCHAR` | Mã nhánh danh mục. |
| `index_name` | `VARCHAR` | Tên nhóm danh mục, ngành hàng.  |
| `index_group_no` | `BIGINT` | Mã nhóm nhánh danh mục. |
| `index_group_name` | `VARCHAR` | Tên nhóm nhánh danh mục theo đối tượng sử dụng |
| `section_no` | `BIGINT` | Mã phân khu danh mục. |
| `section_name` | `VARCHAR` | Tên phân khu danh mục theo lĩnh vực. Ví dụ: đồ thể thao nam... |
| `garment_group_no` | `BIGINT` | Mã nhóm hàng may mặc. |
| `garment_group_name` | `VARCHAR` | Tên nhóm hàng may mặc theo đặc tính/ nhóm trang phục. Ví dụ: trang phục ngoài trời, ban đêm, đồ bơi... |
| `detail_desc` | `VARCHAR` | Mô tả sản phẩm dạng văn bản. |

Lưu ý:index_name mang hàm nghĩa rộng hơn section_name

## Cách nối bảng

- `transactions.customer_id` nối với `customers.customer_id` để lấy thông tin khách.
- `transactions.article_id` nối với `articles.article_id` để lấy thông tin mặt hàng.
- `customer_id` và `article_id` là khóa tra cứu của các bảng danh mục. Script nạp bằng `CREATE TABLE AS` nên database chưa khai báo ràng buộc khóa chính hoặc khóa ngoại.
- Dùng `LEFT JOIN` khi kiểm tra khóa không khớp. Dùng `JOIN` khi chỉ phân tích dòng đã ghép được.

Ví dụ đếm dòng mua theo tháng, kênh và loại sản phẩm:

```sql
SELECT DATE_TRUNC('month', t.t_dat)::DATE AS thang,
       t.sales_channel_id,
       a.product_type_name,
       COUNT(*) AS so_dong_mua
FROM transactions AS t
JOIN articles AS a ON a.article_id = t.article_id
GROUP BY 1, 2, 3
ORDER BY 1, 2, so_dong_mua DESC, 3
LIMIT 10;
```

## Lưu ý khi phân tích

- Theo mô tả H&M, các dòng giao dịch giống nhau đại diện cho nhiều lượt mua cùng mặt hàng. Khi đếm số món, giữ từng dòng. Khi đo nhịp quay lại, dùng một mốc cho mỗi khách và ngày.
- Bảng giao dịch không có giờ mua, mã hóa đơn hoặc lịch gửi thông điệp. Có thể đánh giá tuần khách mua lại, nhưng cần thêm dữ liệu tiếp cận và thử nghiệm để đo tác động của lời nhắc.
- `customers` cung cấp thuộc tính hồ sơ, không có lịch sử thay đổi theo ngày. Giá ghi trong `price` dùng được để so sánh tương đối; không tự gán đơn vị tiền tệ.
- Nguồn chính: [H&M Personalized Fashion Recommendations — Data](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/data). Mô tả cột cộng đồng: [Personalized Fashion Recommendations](https://github.com/mt-cs/Personalized-Fashion-Recommendations#-dataset). H&M xác nhận [kênh bán và hàng trả lại](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/discussion/305952) và giải thích [giá trong dữ liệu](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/discussion/306016).
