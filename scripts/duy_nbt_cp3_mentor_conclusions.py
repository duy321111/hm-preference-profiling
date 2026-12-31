"""Plain-language, data-backed conclusions for the current CP3 run."""
from datetime import date


def vn(value,digits=2):
    if isinstance(value,int):return f'{value:,}'.replace(',','.')
    text=f'{value:,.{digits}f}'.rstrip('0').rstrip('.')
    return text.replace(',','_').replace('.',',').replace('_','.')


def mentor_conclusions(metrics):
    snapshots=metrics['snapshots']
    differences=sum(metrics['independent_audit']['mismatches'].values())
    differences+=sum(snapshots['saved_cp2_vs_rebuilt'].values())
    differences+=sum(sum(row.values()) for row in snapshots['leakage'].values())
    differences+=sum(snapshots['injected_future'].values())
    spark=metrics['spark_sample_audit']
    differences+=sum(sum(row.values()) for key in ['cutoffs','leakage'] for row in spark[key].values())
    differences+=sum(spark['injected_future'].values())
    if differences or not metrics['exact_day_validation']['passed'] or not all(v['assertions_passed'] for v in snapshots['validation'].values()):
        raise ValueError('Passing audits are required before publishing the mentor conclusions')
    p30=snapshots['days_30'][-1]
    p90=snapshots['days_90'][-1]
    assert p30['start']==p90['start']
    active=lambda pair:{g['history_group']:g for g in pair['by_history_activity'] if g['activity']=='new_purchase'}
    a,b=active(p30),active(p90)
    day=lambda value:date.fromisoformat(value).strftime('%d/%m/%Y')
    median_key='median_gap_days_abs_change_p50_p90'
    cv_key='gap_cv_abs_change_p50_p90'
    gap_key='last_gap_days_abs_change_p50_p90'
    median_order=0
    cv_order=0
    for key in ['days_30','days_90']:
        for pair in snapshots[key]:
            groups=active(pair)
            median_order+=int(groups['11+'][median_key][0]<groups['6-10'][median_key][0]<groups['3-5'][median_key][0])
            cv_order+=int(groups['11+'][cv_key][0]<groups['6-10'][cv_key][0]<groups['3-5'][cv_key][0])
    total_pairs=len(snapshots['days_30'])+len(snapshots['days_90'])
    lines=[
        '## Kết luận theo từng nhóm thuộc tính', '',
        '**Kết luận chính:** các phép đối chiếu đã chạy chưa phát hiện lỗi tính toán hoặc chênh lệch do dữ liệu tương lai. '
        'Về độ ổn định, nhịp mua và CV ít thay đổi hơn ở nhóm có nhiều lịch sử. '
        'Không gán nhãn “đáng tin” cho toàn bộ 34 cột hoặc cho mọi khách.', '',
        '**Phân biệt hai việc:** “tính đúng” là khớp giao dịch đã quan sát; “ổn định” là ít đổi giữa hai lần cập nhật. '
        'Một thuộc tính có thể tính đúng nhưng thay đổi mạnh vì hành vi thực tế thay đổi.', '',
        '| Nhóm thuộc tính | Bằng chứng hiện có | Cách dùng và kết luận |',
        '|---|---|---|',
        '| Hai cột định danh: customer_id, cutoff_date | Đủ khách, đúng khóa và ngày chốt trong các phép kiểm tra | Dùng để ghép và kiểm soát thời điểm; không phải thói quen mua |',
        '| Bốn số đếm ngày mua và hai ngày mua đầu/cuối | Đối chiếu toàn bộ CP2 không có chênh lệch ngoài dung sai | Giữ để mô tả lịch sử đã quan sát; được phép đổi theo hoạt động thật |',
        '| median_gap_days | Ít thay đổi hơn ở nhóm nhiều lịch sử, nhất quán qua các mốc đang xét | Diễn giải thận trọng khi ít ngày mua; chưa đặt ngưỡng chứng nhận đáng tin |',
        '| gap_cv | Mức thay đổi cũng thấp hơn ở nhóm nhiều lịch sử | Mô tả độ đều của khoảng mua; tính được chưa có nghĩa đã phản ánh chắc thói quen |',
        '| last_gap_days | Khớp hai ngày mua cuối, nhưng có thể thay đổi mạnh khi mua thêm | Giữ như mô tả khoảng mua mới nhất, không đại diện cho nhịp lâu dài |',
        '| 23 số đếm thứ/tháng/quý | Đếm đúng; phân bố của khách ít lịch sử dễ dịch chuyển | Giữ để mô tả lịch mua, chưa khẳng định sở thích hoặc mùa vụ bền vững |', '',
        '### 1. Số ngày mua và ngày mua — đáng tin trong phạm vi mô tả lịch sử', '',
        'Gồm purchase_days_30d, purchase_days_90d, purchase_days_365d, purchase_days_all, '
        'first_purchase_date và last_purchase_date. Đối chiếu trên **1.371.980 khách** không phát hiện chênh lệch ngoài dung sai.', '',
        '**Giải thích dễ hiểu:** nếu nguồn ghi khách mua ba ngày khác nhau thì số đếm phải là ba. '
        'Thêm ngày mua mới hoặc một ngày cũ ra khỏi cửa sổ thì số đếm thay đổi là đúng, không phải thuộc tính kém tin cậy.', '',
        '**Lưu ý:** ngày mua đầu chỉ là ngày đầu thấy trong bộ dữ liệu; chưa chắc là lần mua đầu tiên thực tế. '
        'Kết quả không xác nhận nguồn đã thu đủ mọi giao dịch ngoài thực tế.', '',
        '### 2. Nhịp mua trung vị — ổn định hơn khi có nhiều lịch sử', '',
        f'Ví dụ dùng cùng mốc đầu **{day(p30["start"])}**, so với **{day(p30["end"])}** sau 30 ngày '
        f'và **{day(p90["end"])}** sau 90 ngày. Chỉ xét khách có mua thêm và có nhịp ở cả hai mốc:', '',
        '| Số ngày mua đã quan sát tại mốc đầu | Khách đủ điều kiện: 30 / 90 ngày | Thay đổi trung vị sau 30 ngày | Sau 90 ngày | P90 thay đổi sau 90 ngày |',
        '|---|---:|---:|---:|---:|',
    ]
    for group,label in [('3-5','3–5 ngày'),('6-10','6–10 ngày'),('11+','Trên 10 ngày')]:
        lines.append(f'| {label} | {vn(a[group]["customers"])} / {vn(b[group]["customers"])} | '
                     f'{vn(a[group][median_key][0])} ngày | {vn(b[group][median_key][0])} ngày | {vn(b[group][median_key][1])} ngày |')
    lines += ['',
        f'Xu hướng trung vị mức thay đổi ở nhóm trên 10 ngày thấp hơn nhóm 6–10, rồi đến nhóm 3–5 xuất hiện ở '
        f'**{median_order}/{total_pairs} cặp so**. Đây là nhận xét mô tả từ các nhóm lịch sử, không phải chứng minh quan hệ nhân quả.', '',
        '**Giải thích dễ hiểu:** khi khách mới có vài ngày mua, chỉ một ngày mua mới cũng có thể làm nhịp thay đổi nhiều. '
        'Khi có nhiều khoảng mua để tính trung vị, một khoảng mới thường ít làm con số đó dịch chuyển hơn.', '',
        f'Ở nhóm trên 10 ngày mua và có mua thêm sau 90 ngày, P90={vn(b["11+"][median_key][1])} ngày: '
        f'90% khách trong nhóm có nhịp thay đổi không quá {vn(b["11+"][median_key][1])} ngày. '
        '**Đây là mức biến động của thuộc tính, không phải sai số dự đoán ngày mua tiếp theo.**', '',
        '**Kết luận sử dụng:** nhịp mua có bằng chứng ổn định hơn ở nhóm nhiều lịch sử trong thiết kế này. '
        'Không lấy “trên 10 ngày” làm ngưỡng bảo đảm đáng tin; nhóm này là cách chia để phân tích. '
        'Có đủ ba ngày mua chỉ là điều kiện tính được nhịp.', '',
        '### 3. CV — cần lượng lịch sử đủ lớn để diễn giải', '',
        'CV mô tả các khoảng mua đều hay thất thường; không có đơn vị ngày. '
        f'Trong cặp 30 ngày gần nhất, trung vị mức thay đổi CV ở nhóm 3–5 ngày mua là **{vn(a["3-5"][cv_key][0],3)}**, '
        f'còn nhóm trên 10 ngày là **{vn(a["11+"][cv_key][0],3)}**. '
        f'Thứ tự ít biến động hơn ở nhóm nhiều lịch sử xuất hiện ở **{cv_order}/{total_pairs} cặp so**.', '',
        '**Giải thích dễ hiểu:** mới có hai khoảng cách mua thì thêm một khoảng rất dài có thể làm mức “đều hay thất thường” đổi mạnh. '
        'Nhiều khoảng mua hơn cho kết quả ít nhạy hơn trong dữ liệu đang xét.', '',
        '**Kết luận sử dụng:** giữ CV để mô tả lịch sử, đọc cùng số ngày mua. '
        'Không kết luận khách có thói quen đều hoặc thất thường một cách chắc chắn chỉ vì tính được CV.', '',
        '### 4. Khoảng mua gần nhất — đúng nhưng không cần ổn định', '',
        'last_gap_days chỉ là khoảng giữa hai ngày mua cuối. '
        f'Ngay nhóm trên 10 ngày mua, ở cặp 30 ngày gần nhất, trung vị mức thay đổi last_gap là '
        f'**{vn(a["11+"][gap_key][0])} ngày**, trong khi nhịp trung vị chỉ đổi **{vn(a["11+"][median_key][0])} ngày**.', '',
        '**Giải thích dễ hiểu:** một lần quay lại sau thời gian dài có thể đổi khoảng mua mới nhất rất nhiều, '
        'nhưng chưa làm nhịp điển hình của cả lịch sử đổi nhiều.', '',
        '**Kết luận sử dụng:** giữ last_gap_days như thông tin về khoảng mua mới nhất. '
        'Biến động mạnh không tự động có nghĩa tính sai; không dùng nó thay cho nhịp mua lâu dài.', '',
        '### 5. Thứ, tháng, quý — mô tả lịch mua, chưa khẳng định sở thích', '',
        '23 cột này đếm đúng ngày mua theo lịch trong 365 ngày. '
        'Khách có ít lịch sử dễ thay đổi phân bố khi thêm một vài ngày mua mới.', '',
        '**Giải thích dễ hiểu:** khách mua một ngày vào thứ Hai rồi thêm một ngày vào thứ Sáu thì phân bố thay đổi rõ, '
        'nhưng mình chưa đủ dữ liệu để nói khách đã đổi sở thích.', '',
        '**Kết luận sử dụng:** giữ số đếm để mô tả khách từng mua lúc nào. '
        'Chưa gọi đó là sở thích bền vững hoặc xác suất mua trong tương lai. '
        'Quý được gộp từ tháng nên ít thay đổi hơn không tự chứng minh quý đáng tin hơn tháng.', '',
        '### 6. Giới hạn cần nói rõ với mentor', '',
        '- Hai profile cách nhau 30 ngày vẫn dùng chung 335 ngày trong cửa sổ 365 ngày; cách nhau 90 ngày dùng chung 275 ngày. '
        'Nhịp và CV dùng lịch sử tích lũy cũng có nhiều dữ liệu chung. Vì vậy ít đổi chưa đủ chứng minh thói quen lâu dài.',
        '- Hai khoảng cách dùng cùng mốc đầu, nhưng tập khách có mua thêm sau 30 và 90 ngày có thể khác nhau. '
        'Không so hai trung vị như một thí nghiệm nhân quả trên cùng một mẫu cố định.',
        '- Đối chiếu CP2 và thống kê SQL chạy trên toàn bộ khách; kiểm chứng pipeline Spark qua nhiều ngày chốt chỉ chạy trên mẫu cố định 10.000 khách.',
        '- Chưa đánh giá khả năng dự đoán lần mua tiếp theo. Chưa có ngưỡng chung để kết luận cột nào đáng tin cho mọi khách.', '',
        '### Đoạn trình bày ngắn với mentor', '',
        '“Em kiểm tra hai việc: các thuộc tính có tính đúng không, và khi có thêm dữ liệu thì chúng thay đổi bao nhiêu. '
        'Các phép đối chiếu đã chạy chưa phát hiện lỗi tính toán hoặc ảnh hưởng từ giao dịch tương lai. '
        'Nhịp mua và CV ổn định hơn ở nhóm có nhiều lịch sử; khách ít lịch sử cần diễn giải thận trọng. '
        'Em giữ số đếm, ngày mua và khoảng mua gần nhất để mô tả hành vi. '
        'Với các cột thứ/tháng/quý, em chưa khẳng định đó là sở thích lâu dài. '
        'CP3 này đánh giá mức cập nhật profile, chưa chứng minh khả năng dự đoán.”', '',
    ]
    return '\n'.join(lines)
