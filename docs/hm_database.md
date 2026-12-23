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

| Người phụ trách | Bảng | Phần phân tích |
|---|---|---|
| **Duy** | `transactions` | Ngày và kênh bán, dòng mua lặp, ngày cao điểm và nhịp mua lại. |
| **Huy** | `customers` | Thuộc tính khách hàng, dữ liệu thiếu và các nhóm khách cần đối chiếu. |
| **Phát (trdphat)** | `articles` | Loại hàng, nhóm hàng, thuộc tính sản phẩm và phân tích giá khi nối với giao dịch. |

Cả nhóm dùng chung schema và khóa nối. Khi phân tích giao dịch theo nhóm hàng hoặc nhóm khách, nối các bảng cần thiết theo phần [cách nối bảng](#cách-nối-bảng). Chi tiết nằm trong [kế hoạch M1](../ke-hoach/2026-12-22/README.md).

## `transactions`

Nguồn `transactions_train.csv`. Một dòng mua một mặt hàng trong ngày.

| Cột | Kiểu DuckDB | Ý nghĩa |
|---|---|---|
| `t_dat` | `DATE` | Ngày mua. Dữ liệu có độ chi tiết theo ngày. |
| `customer_id` | `VARCHAR` | Mã khách hàng, liên kết với bảng customers. |
| `article_id` | `VARCHAR` | Mã mặt hàng, liên kết với bảng articles. |
| `price` | `DOUBLE` | Giá trị giá ghi trong dòng mua. Thang giá và đơn vị tiền tệ chưa được xác nhận. |
| `sales_channel_id` | `INTEGER` | Mã kênh. Quy ước nhóm sử dụng 1 cho cửa hàng và 2 cho trực tuyến. |

## `customers`

Nguồn `customers.csv`. Một khách hàng.

| Cột | Kiểu DuckDB | Ý nghĩa |
|---|---|---|
| `customer_id` | `VARCHAR` | Mã định danh khách hàng, dùng để nối với giao dịch. |
| `FN` | `DOUBLE` | Cờ liên quan đến Fashion News theo diễn giải tham khảo. Dữ liệu có giá trị 1 hoặc NULL. |
| `Active` | `DOUBLE` | Cờ hoạt động. Tiêu chí xác định và ý nghĩa NULL chưa được xác nhận. |
| `club_member_status` | `VARCHAR` | Nhãn trạng thái hội viên. |
| `fashion_news_frequency` | `VARCHAR` | Nhãn tần suất nhận bản tin. Phân biệt chữ NONE, chữ None và SQL NULL khi kiểm tra dữ liệu. |
| `age` | `BIGINT` | Tuổi ghi trong hồ sơ. Giữ nhóm chưa rõ tuổi khi phân tích. |
| `postal_code` | `VARCHAR` | Mã bưu chính đã ẩn danh. Có thể nhóm theo mã; mã không cung cấp tên khu vực. |

## `articles`

Nguồn `articles.csv`. Một mã mặt hàng trong danh mục.

| Cột | Kiểu DuckDB | Ý nghĩa |
|---|---|---|
| `article_id` | `VARCHAR` | Mã mặt hàng; dùng để nối với giao dịch. Giữ dạng văn bản để bảo toàn số 0 ở đầu. |
| `product_code` | `VARCHAR` | Mã mẫu sản phẩm, có thể dùng chung cho nhiều biến thể. |
| `prod_name` | `VARCHAR` | Tên sản phẩm trong danh mục. |
| `product_type_no` | `BIGINT` | Mã loại sản phẩm. |
| `product_type_name` | `VARCHAR` | Tên loại sản phẩm, ví dụ Trousers hoặc Sweater. |
| `product_group_name` | `VARCHAR` | Nhóm phân loại rộng hơn loại sản phẩm. |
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
| `index_name` | `VARCHAR` | Tên nhánh danh mục. |
| `index_group_no` | `BIGINT` | Mã nhóm nhánh danh mục. |
| `index_group_name` | `VARCHAR` | Tên nhóm nhánh danh mục. |
| `section_no` | `BIGINT` | Mã phân khu danh mục. |
| `section_name` | `VARCHAR` | Tên phân khu danh mục. |
| `garment_group_no` | `BIGINT` | Mã nhóm hàng may mặc. |
| `garment_group_name` | `VARCHAR` | Tên nhóm hàng may mặc. Notebook EDA dùng cột này khi tính nhóm hàng khách mua nhiều nhất. |
| `detail_desc` | `VARCHAR` | Mô tả sản phẩm dạng văn bản. |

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
- Nguồn chính: [H&M Personalized Fashion Recommendations — Data](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/data). Mô tả cột cộng đồng: [Personalized Fashion Recommendations](https://github.com/mt-cs/Personalized-Fashion-Recommendations#-dataset). Quy ước kênh: [kế hoạch của nhóm](../ke-hoach/2026-12-22/chung.md).
