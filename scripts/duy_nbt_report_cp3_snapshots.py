"""Export aggregate-only CP3 results and a Vietnamese review report."""
import csv
import json
import re
from pathlib import Path
from duy_nbt_cp3_report_html import render_report
from duy_nbt_cp3_config import RUN_DIR,CUTOFFS,BASELINES,COMPARISONS
from duy_nbt_cp3_mentor_conclusions import mentor_conclusions

ROOT = Path(__file__).resolve().parents[1]
SOURCE = RUN_DIR
DOCS = ROOT/'docs'


def number(value):
    if value is None:
        return '—'
    return f'{value:,.4f}'.rstrip('0').rstrip('.')


def main():
    metrics = json.loads((SOURCE/'metrics.json').read_text(encoding='utf-8'))
    audit = json.loads((SOURCE/'independent_audit.json').read_text(encoding='utf-8'))
    spark_audit = json.loads((SOURCE/'spark_sample_audit.json').read_text(encoding='utf-8'))
    exact_day=json.loads((SOURCE/'exact_day_validation.json').read_text(encoding='utf-8'))
    plot_stats=json.loads((DOCS/'nbt_cp3_34_plot_stats.json').read_text(encoding='utf-8'))
    assert plot_stats['schema_version']==metrics['schema_version'] and plot_stats['cutoffs']==metrics['cutoffs']
    if ('injected_future' not in metrics or metrics['cutoffs']!=CUTOFFS or
        any(len(metrics[key])!=len(BASELINES) for key,_ in COMPARISONS)):
        raise RuntimeError('Full CP3 run has not completed; do not publish a partial report')
    if len(spark_audit['cutoffs']) != 3 or spark_audit.get('schema_version')!=metrics['schema_version']:
        raise RuntimeError('Spark sample audit has not completed')
    assert exact_day['passed'] and len(exact_day['pairs'])==16
    combined = {'snapshots':metrics, 'independent_audit':audit, 'spark_sample_audit':spark_audit,
                'exact_day_validation':exact_day}
    (DOCS/'nbt_cp3_34_metrics.json').write_text(json.dumps(combined,indent=2,ensure_ascii=False),encoding='utf-8')
    rows = []
    for label,_ in COMPARISONS:
        for pair in metrics[label]:
            for row in [dict(pair['overall'],history_group='ALL',activity='ALL')]+pair['by_history_activity']:
                rows.append(dict(comparison=label,horizon_days=pair['elapsed_days'],start=pair['start'],end=pair['end'],**row))
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (DOCS/'nbt_cp3_34_drift.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    leakage = sum(sum(v.values()) for v in metrics['leakage'].values()) + sum(metrics['injected_future'].values())
    violations = sum(pair['overall']['structural_violations'] for label,_ in COMPARISONS for pair in metrics[label])
    lines = ['# CP3 — Kiểm chứng profile 34 cột', '',
        '## Tính đúng và thông tin tương lai', '',
        f'- Đối chiếu độc lập bằng {audit["engine"]} trên toàn bộ **{audit["counts"]["actual_rows"]:,} khách**; '
        f'tổng số ô lệch ngoài dung sai: **{sum(audit["mismatches"].values()):,}**. Không thiếu/thừa khách.',
        f'- Sai số tuyệt đối lớn nhất của gap_cv giữa Spark và DuckDB: {audit["max_cv_absolute_difference"]:.3g}. '
        'So gap_cv bằng dung sai 1e-10 × max(1, |a|, |b|); các cột khác so chính xác, kể cả NULL.',
        f'- Dựng lại CP2 tại 28/7/2020 bằng SQL từ ngày mua đã loại trùng: '
        f'**{sum(metrics["saved_cp2_vs_rebuilt"].values()):,}** chênh lệch ngoài dung sai so với Parquet đã lưu.',
        '- Kiểm tra toàn bộ khách tại hai ngày chốt 31/12/2019 và 29/4/2020: đầu vào đầy đủ đến cutoff cuối so với '
        'đầu vào đã cắt đến ngày chốt đang xét. Thử thêm giao dịch 30/4/2020 cho mọi khách, vẫn chốt tại 29/4/2020.',
        f'- Tổng chênh lệch trong các phép thử tương lai: **{leakage:,}**. '
        'Phạm vi kết luận là 34 cột tính từ lịch sử giao dịch với danh sách khách cố định; '
        'không xác nhận danh sách khách đã tồn tại đầy đủ tại mỗi thời điểm quá khứ.',
        f'- Pipeline Spark thực tế được kiểm chứng riêng trên mẫu cố định **{spark_audit["customers"]:,} khách** '
        'chọn theo thứ tự md5(customer_id), giữ toàn bộ lịch sử của các khách này. Đối chiếu SQL tại ba mốc '
        f'có **{sum(sum(v.values()) for v in spark_audit["cutoffs"].values()):,}** chênh lệch; '
        f'kiểm tra cắt tương lai tại hai mốc có **{sum(sum(v.values()) for v in spark_audit["leakage"].values()):,}** '
        f'chênh lệch; thêm giao dịch tương lai có **{sum(spark_audit["injected_future"].values()):,}** chênh lệch. '
        'Các phép leak Spark này chỉ chạy trên mẫu, không phải toàn bộ 1,37 triệu khách.',
        '- Mỗi snapshot qua kiểm tra khóa, số dòng, cửa sổ, ngày, điều kiện NULL, tổng thứ/tháng/quý và quý bằng tổng ba tháng.',
        '- Kiểm tra độc lập trên đủ 16 cặp: tại T+30, số ngày mua 30 ngày phải bằng số ngày mua mới kể từ T; '
        'tại T+90, số ngày mua 90 ngày cũng phải bằng số ngày mua mới kể từ T. Kết quả: 0 vi phạm. '
        'Nhịp/CV của khách không mua thêm cũng giữ nguyên trong dung sai.',
        f'- Vi phạm quy tắc chuyển tiếp (tổng ngày mua không giảm; ngày đầu không đổi sau lần đầu; '
        f'ngày cuối/last_gap không đổi khi không mua thêm): **{violations:,}** lượt khách-cặp kỳ.', '',
        '## Thiết kế so thời gian', '',
        '- Giữ nguyên định nghĩa CP2 và cả 34 cột; tính toàn bộ bằng SQL độc lập, đối chiếu Spark trên mẫu. '
        'Dựng 11 snapshot từ 02/10/2019 đến 28/7/2020, mỗi bước đúng 30 ngày. '
        'Mỗi cửa sổ 365 ngày được bao phủ bởi nguồn; không tính thuộc tính chỉ từ giao dịch trong riêng một tháng/quý.',
        '- Có 8 mốc đầu dùng chung cho hai phép so: mỗi mốc so với đúng 30 ngày và đúng 90 ngày sau, tổng cộng 16 cặp. '
        'Lùi từng bước 30 ngày từ cutoff cuối 28/7/2020; chỉ nhận mốc đầu đã có đủ 365 ngày nguồn và còn đủ 90 ngày theo dõi.',
        '- Lý do chọn 30/90 ngày: sau 30 ngày cửa sổ mua 30 ngày được thay mới hoàn toàn; sau 90 ngày cửa sổ 90 ngày cũng được thay mới. '
        'Đây là phép kiểm tra mức thay đổi khi cập nhật profile, không khẳng định đó là lịch cập nhật tối ưu.',
        '- Dùng toàn bộ giao dịch 20/9/2018–28/7/2020. Mỗi snapshot chỉ nhìn lịch sử đến ngày chốt của nó; '
        'đoạn đầu dữ liệu là lịch sử tính nhịp/CV/tổng ngày mua. Không chia giao dịch thành các tháng riêng để tính lại thuộc tính.',
        f'- Dữ liệu đến hết 28/7/2020 có {metrics["source"]["unique_purchase_days"]:,} cặp khách–ngày mua khác nhau. '
        'Giao dịch cùng khách cùng ngày được gộp; đây không phải số món hàng.',
        '- Cùng tập khách ở hai mốc. Nhịp/CV chỉ so khi có giá trị ở cả hai mốc; '
        'phân bố chỉ so khi có ít nhất một ngày mua trong 365 ngày ở cả hai mốc. Luôn báo cáo độ phủ.',
        '- Chia theo số ngày mua toàn lịch sử tại mốc đầu (0, 1–2, 3–5, 6–10, 11+) và có/không mua thêm. '
        'Đây là nhóm mô tả, không phải ngưỡng chứng nhận độ tin cậy.',
        '- Chênh lệch số = |giá trị sau − giá trị trước|. TV = 1/2 × tổng chênh lệch tuyệt đối tỷ trọng; '
        '0 nghĩa phân bố giống nhau, 1 nghĩa không chồng lấn. Tỷ trọng chỉ tính để đánh giá, không đổi schema CP2.',
        '- P50/P90 toàn bộ dùng quantile_cont chính xác; P90 mô tả đuôi biến động, không phải khoảng tin cậy. '
        'Chênh lệch gap_cv ≤ 1e-10 được xem là 0 để loại nhiễu làm tròn.', '',
        '## Độ phủ tại từng mốc', '',
        '| Ngày chốt | Khách | Chưa mua | Có nhịp/CV | Có last_gap | Có phân bố lịch |',
        '|---|---:|---:|---:|---:|---:|']
    for cutoff,c in metrics['coverage'].items():
        n=c['customers']
        def cov(k):
            return f'{c[k]:,} ({c[k]/n:.2%})'
        lines.append(f'| {cutoff} | {n:,} | {c["cold"]:,} | {cov("median_gap_days_non_null")} | '
                     f'{cov("last_gap_days_non_null")} | {n-c["zero_recent"]:,} ({(n-c["zero_recent"])/n:.2%}) |')
    for label,title in [('days_30','Cách đúng 30 ngày'),('days_90','Cách đúng 90 ngày')]:
        lines += ['',f'## {title}', '',
            '| Cặp mốc | Khách có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 | TV tháng P50/P90 | TV quý P50/P90 |',
            '|---|---:|---:|---:|---:|---:|---:|---:|']
        for pair in metrics[label]:
            r=pair['overall']
            def q(n):
                return ' / '.join(map(number,r[n+'_p50_p90'])) if r[n+'_p50_p90'] else '—'
            lines.append(f'| {pair["start"]} → {pair["end"]} | {r["median_gap_days_abs_change_eligible"]:,} | '
                         f'{q("median_gap_days_abs_change")} | {q("gap_cv_abs_change")} | {r["weekday_tv_eligible"]:,} | '
                         f'{q("weekday_tv")} | {q("month_tv")} | {q("quarter_tv")} |')
    lines += ['', '## Khách có mua thêm: phân tích theo lượng lịch sử', '',
        'Hai cặp gần nhất bên dưới minh họa việc tách nhóm; CSV chứa đủ mọi cặp. '
        'Không dùng P50 gộp cả khách không mua thêm để kết luận mọi khách đều ổn định.', '',
        '| Cặp mốc | Số ngày mua tại mốc đầu | Khách có mua thêm | Có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for label,_ in COMPARISONS:
        pair=metrics[label][-1]
        for r in sorted(pair['by_history_activity'],key=lambda r:['0','1-2','3-5','6-10','11+'].index(r['history_group'])):
            if r['activity']!='new_purchase':
                continue
            def q(n):
                return ' / '.join(map(number,r[n+'_p50_p90'])) if r[n+'_p50_p90'] else '—'
            lines.append(f'| {pair["start"]} → {pair["end"]} | {r["history_group"]} | {r["customers"]:,} | '
                         f'{r["median_gap_days_abs_change_eligible"]:,} | {q("median_gap_days_abs_change")} | '
                         f'{q("gap_cv_abs_change")} | {r["weekday_tv_eligible"]:,} | {q("weekday_tv")} |')
    recent=metrics['days_30'][-1]
    active={r['history_group']:r for r in recent['by_history_activity'] if r['activity']=='new_purchase'}
    last_cov=metrics['coverage'][metrics['cutoffs'][-1]]
    errors=sum(audit['mismatches'].values())+sum(metrics['saved_cp2_vs_rebuilt'].values())+leakage+violations
    errors+=sum(sum(v.values()) for v in spark_audit['cutoffs'].values())
    errors+=sum(sum(v.values()) for v in spark_audit['leakage'].values())+sum(spark_audit['injected_future'].values())
    lines += ['', '## Kết luận từ các phép thử', '',
        ('- Chưa phát hiện lỗi cần sửa trong công thức CP2 qua các phép đối chiếu và kiểm tra tương lai đã chạy. '
         'Đối chiếu đầy đủ bản CP2 đã lưu đạt; kiểm tra pipeline Spark qua nhiều ngày chốt chỉ trên mẫu 10.000 khách.'
         if errors==0 else '- Có chênh lệch cần điều tra; chưa chốt tính đúng của CP2.'),
        f'- Trong cặp {recent["start"]} → {recent["end"]}, với khách có mua thêm: nhóm từng mua 3–5 ngày '
        f'có Δ nhịp P50/P90 = {number(active["3-5"]["median_gap_days_abs_change_p50_p90"][0])}/'
        f'{number(active["3-5"]["median_gap_days_abs_change_p50_p90"][1])} ngày; nhóm trên 10 ngày có '
        f'{number(active["11+"]["median_gap_days_abs_change_p50_p90"][0])}/'
        f'{number(active["11+"]["median_gap_days_abs_change_p50_p90"][1])} ngày. '
        'Nhịp lịch sử nhạy hơn ở nhóm ít dữ liệu trong phép so này; không gọi nhịp mua đáng tin như nhau cho mọi khách.',
        f'- Tại mốc cuối, chỉ {last_cov["median_gap_days_non_null"]:,}/{last_cov["customers"]:,} '
        f'({last_cov["median_gap_days_non_null"]/last_cov["customers"]:.2%}) khách tính được nhịp/CV. '
        'Đủ ba ngày mua là điều kiện tính được, chưa phải bằng chứng đủ mạnh về thói quen.',
        '- Giữ last_gap_days như mô tả khoảng mua mới nhất; không yêu cầu nó ổn định như một đặc trưng thói quen. '
        'Giữ số đếm lịch như mô tả lịch sử, chưa diễn giải thành sở thích hay xác suất mua.',
        '- Hai khoảng cách dùng cùng 8 mốc đầu, nhưng nhóm có mua thêm có thể khác nhau sau 30 và 90 ngày. '
        'Không diễn giải chênh lệch P50 của hai nhóm có mua thêm như một tác động nhân quả trên cùng một mẫu.']
    lines += ['', '## Đọc kết quả và giới hạn', '',
        '- Xem CSV để đối chiếu nhóm ít/nhiều lịch sử và có/không mua thêm. Một khách xuất hiện ở nhiều cặp, '
        'không cộng các cặp thành số khách độc lập và không lấy trung bình các P50/P90 để coi là phân vị toàn bộ.',
        '- Sai phép tính hoặc leak thì sửa pipeline. Biến động đúng do giao dịch mới/cửa sổ trượt thì giữ giá trị '
        'và giải thích; chưa có ngưỡng chung để loại cột chỉ vì profile thay đổi.',
        '- Các cửa sổ 365 ngày chồng lấn mạnh, nhịp mua dùng lịch sử tích lũy cũng dùng chung dữ liệu. '
        'Hai cửa sổ 365 ngày cách nhau 30 ngày có 335 ngày chung; cách nhau 90 ngày có 275 ngày chung. '
        'Ít đổi chỉ chứng minh profile cập nhật tương đối chậm trong thiết kế này, chưa chứng minh thói quen bền vững '
        'hoặc khả năng dự đoán. Không dùng kết quả này để khẳng định mùa vụ lặp lại hằng năm.',
        '- Các tháng/quý trong cửa sổ có thời lượng quan sát khác nhau. TV đo biến động phân bố số ngày mua '
        'đã quan sát, chưa tách ảnh hưởng cơ hội lịch và thay đổi sở thích.',
        '- Tính đúng được kiểm chứng trong Silver; không chứng minh nguồn đã thu đủ giao dịch thực tế.', '',
        '## Tái lập', '',
        'Mã chạy toàn bộ: `scripts/duy_nbt_duy_nbt_calculate_cp3_sql.py`, `scripts/duy_nbt_duy_nbt_audit_cp2_34.py`, '
        '`src/duy_nbt_spark_audit.py`, `scripts/duy_nbt_duy_nbt_report_cp3_snapshots.py`. '
        'Kiểm thử đáp án tính tay: `tests/test_cp3_snapshots.py`.', '',
        'Snapshot SQL đầy đủ dạng Parquet nén, mẫu kiểm chứng Spark và log lưu tại '
        '`spark_output/cp3_34_30_90_v2/` (được Git bỏ qua). JSON/CSV trong docs chỉ chứa số tổng hợp. '
        'Báo cáo CP3 cũ được giữ riêng.', '',
        'Lệnh tính số liệu và xuất báo cáo trên Windows:', '',
        '```powershell',
        '.\\venv\\Scripts\\python.exe scripts/duy_nbt_duy_nbt_audit_cp2_34.py',
        '.\\venv\\Scripts\\python.exe scripts/duy_nbt_duy_nbt_calculate_cp3_sql.py',
        '.\\venv\\Scripts\\python.exe scripts/duy_nbt_duy_nbt_verify_cp3_30_90.py',
        'docker compose -f compose.spark.yaml up -d spark-master',
        'docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1g --conf spark.sql.shuffle.partitions=8 /workspace/src/duy_nbt_spark_audit.py',
        '.\\venv\\Scripts\\python.exe scripts/duy_nbt_duy_nbt_plot_cp3_distributions.py',
        '.\\venv\\Scripts\\python.exe scripts/duy_nbt_duy_nbt_report_cp3_snapshots.py',
        '.\\venv\\Scripts\\python.exe scripts/duy_nbt_duy_nbt_update_cp3_notebook.py',
        '```', '']
    raw='\n'.join(lines)
    visuals=json.loads((DOCS/'nbt_cp3_34_visual_sections.json').read_text(encoding='utf-8'))
    sections={}
    for part in re.split(r'(?m)^## ',raw)[1:]:
        title,_,content=part.partition('\n')
        sections[title]=content.strip()
    def section(title,extra=''):
        return '## '+title+'\n\n'+extra+'\n'+sections[title]+'\n\n'
    output='# CP3 — Phân bố và kiểm chứng profile 34 cột\n\n'
    output+=visuals['baseline'].replace('**Cách đọc hình:**',
        '**Các số thống kê:** P50 là trung vị: một nửa giá trị không vượt mốc này. P90 là mốc mà 90% giá trị không vượt qua; '
        'đây không phải “độ tin cậy 90%”. TV đo mức khác biệt giữa hai phân bố lịch: 0 là giống nhau, 1 là không chồng lấn; không phải tỷ lệ khách dự đoán đúng.\n\n**Cách đọc hình:**',1)+'\n'
    output+=section('Thiết kế so thời gian').replace('## Thiết kế so thời gian','## CP3 — Thiết kế so thời gian',1)
    output+='### Lịch so sánh cụ thể\n\n| Mốc đầu T | T + 30 ngày | T + 90 ngày |\n|---|---|---|\n'
    for a,b in zip(metrics['days_30'],metrics['days_90']):
        assert a['start']==b['start']
        output+=f'| {a["start"]} | {a["end"]} | {b["end"]} |\n'
    output+='\n'
    output+=section('Độ phủ tại từng mốc',visuals['coverage'])
    output+='## Phân bố thuộc tính qua các snapshot\n\n'+visuals['time']+'\n'
    output+=section('Cách đúng 30 ngày',visuals['days_30'])
    output+=section('Cách đúng 90 ngày',visuals['days_90'])
    output+=section('Khách có mua thêm: phân tích theo lượng lịch sử',visuals['groups'])
    output+=section('Tính đúng và thông tin tương lai')
    output+=mentor_conclusions(combined)+'\n'
    for title in ['Đọc kết quả và giới hạn','Tái lập']:
        output+=section(title)
    output+='\nPhân vị đầy đủ, kể cả P99/Max: [CSV phân bố](nbt_cp3_34_distributions.csv). '
    output+='Dữ liệu hộp, râu và đuôi phân bố: [CSV box plot](nbt_cp3_34_boxplots.csv). '
    output+='Các số dùng để vẽ: [JSON biểu đồ](nbt_cp3_34_plot_stats.json). '
    output+='Bản xem có biểu đồ nhúng, dùng ngoại tuyến: [HTML](nbt_cp3_34.html).\n'
    public_markdown=re.sub(r'!\[[^\]]*\]\(figures/[^)]+\)\n?', '', output)
    public_markdown=public_markdown.replace('\n\n',
        '\n\nCác biểu đồ được tính và vẽ khi chạy [notebook](../notebooks/profile_nbt_duy.ipynb). '
        'Xem bản trình bày có hình tại [HTML](nbt_cp3_34.html); không cần thư mục PNG riêng trên Git.\n\n',1)
    (DOCS/'nbt_cp3_34.md').write_text(public_markdown,encoding='utf-8')
    render_report(output,DOCS/'nbt_cp3_34.html')
    print('CP3_REPORT_EXPORTED',flush=True)


if __name__ == '__main__':
    main()
