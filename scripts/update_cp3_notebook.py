"""Sync the current CP2/CP3 notebook, preserving the previous notebook byte-for-byte.

Figures are Markdown attachments, so the notebook remains readable when copied
alone. Small aggregate-verification cells are executed here with real IPython
display capture; rebuilding Spark/SQL is explicitly opt-in in the notebook.
"""
import base64
import hashlib
import json
import platform
import re
from cp3_config import RUN_NAME,FIGURE_SUBDIR
from pathlib import Path

from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'notebooks/profile_nbt_duy.ipynb'
ARCHIVE=ROOT/'notebooks/archive/profile_nbt_duy_legacy_before_cp3_34.ipynb'


def main():
    original=TARGET.read_bytes()
    previous=json.loads(original.decode('utf-8'))
    if not previous.get('metadata',{}).get('cp3_34_report_sync'):
        ARCHIVE.parent.mkdir(exist_ok=True)
        if ARCHIVE.exists() and ARCHIVE.read_bytes()!=original:
            raise FileExistsError('Archive exists with different contents; choose a new archive name')
        if not ARCHIVE.exists():ARCHIVE.write_bytes(original)
        assert hashlib.sha256(original).digest()==hashlib.sha256(ARCHIVE.read_bytes()).digest()

    source=(ROOT/'docs/nbt_cp3_34.md').read_text(encoding='utf-8')
    source=source.replace('# CP3 — Phân bố và kiểm chứng profile 34 cột',
                          '# M2 NBT — CP2 34 cột và kiểm chứng CP3',1)
    source=re.sub(r'(?<!!)\]\((nbt_cp3_34[^)]+)\)',r'](../docs/\1)',source)
    dictionary=(ROOT/'docs/profile_nbt.md').read_text(encoding='utf-8')
    dictionary=dictionary.split('## Định nghĩa đủ 34 cột',1)[1].split('## Các cột không còn lưu',1)[0].strip()
    source=source.replace('## CP3 — Thiết kế so thời gian',
        '## CP2 — Định nghĩa bộ 34 cột đang kiểm chứng\n\n'
        'Mỗi khách một dòng tại ngày chốt. Đếm ngày mua khác nhau, nhiều món trong cùng ngày chỉ tính một ngày. '
        'Nhịp/CV cần ít nhất 3 ngày mua; last_gap cần ít nhất 2. Các cửa sổ kết thúc tại ngày chốt và tính cả hai đầu. '
        'Bảng dưới dùng bộ đã chốt, thay bản 44 cột trước đây.\n\n'+dictionary+'\n\n## CP3 — Thiết kế so thời gian',1)
    opening=('\n\nNotebook hiện tại dùng bộ **34 cột**, dữ liệu tổng hợp đã kiểm chứng và **15 biểu đồ nhúng**. '
        'Mở file là xem được hình; không cần chạy Spark hay có các PNG bên cạnh. Các ô Python nhỏ đọc số tổng hợp '
        'và đối chiếu số liệu, không chạy lại pipeline lớn.\n\n'
        'Bản notebook trước khi cập nhật được giữ nguyên tại '
        '[archive/profile_nbt_duy_legacy_before_cp3_34.ipynb](archive/profile_nbt_duy_legacy_before_cp3_34.ipynb). '
        'Bản tham khảo đó có schema/CP3 cũ; không dùng kết luận ở đó cho bộ 34 cột hiện tại.\n\n')
    title,rest=source.split('\n',1)
    source=title+opening+rest

    cells=[]
    namespace={'__name__':'__main__'}
    shell=InteractiveShell.instance()
    count=0

    def add_markdown(text):
        if not text.strip():return
        cell={'cell_type':'markdown','metadata':{},'source':text.strip()+'\n'}
        attachments={}
        def attach(match):
            alt,relative=match.groups()
            path=(ROOT/'docs'/relative).resolve()
            if not path.is_relative_to(ROOT/'docs/figures'/FIGURE_SUBDIR):
                raise ValueError('Unexpected figure path: '+str(path))
            key=path.name
            attachments[key]={'image/png':base64.b64encode(path.read_bytes()).decode('ascii')}
            return f'![{alt}](attachment:{key})'
        cell['source']=re.sub(r'!\[([^\]]*)\]\((figures/'+re.escape(FIGURE_SUBDIR)+r'/[^)]+)\)',attach,cell['source'])
        if attachments:cell['attachments']=attachments
        cells.append(cell)

    def add_code(code):
        nonlocal count
        count+=1
        with capture_output(stdout=True,stderr=True,display=True) as captured:
            exec(compile(code,str(TARGET),'exec'),namespace)
        outputs=[]
        if captured.stdout:outputs.append({'output_type':'stream','name':'stdout','text':captured.stdout})
        if captured.stderr:outputs.append({'output_type':'stream','name':'stderr','text':captured.stderr})
        for output in captured.outputs:
            outputs.append({'output_type':'display_data','data':output.data,'metadata':output.metadata})
        cells.append({'cell_type':'code','metadata':{},'source':code.strip()+'\n',
                      'execution_count':count,'outputs':outputs})

    setup='''import json
from pathlib import Path
from datetime import date
from html import escape
from IPython.display import display, HTML

root = next(p for p in (Path.cwd().resolve(), *Path.cwd().resolve().parents)
            if (p / "docs/nbt_cp3_34_metrics.json").exists())
metrics = json.loads((root / "docs/nbt_cp3_34_metrics.json").read_text(encoding="utf-8"))
plot_stats = json.loads((root / "docs/nbt_cp3_34_plot_stats.json").read_text(encoding="utf-8"))
snapshots = metrics["snapshots"]

def show_table(headers, rows):
    content = "<table><thead><tr>" + "".join("<th>"+escape(str(x))+"</th>" for x in headers) + "</tr></thead><tbody>"
    for row in rows:
        content += "<tr>" + "".join("<td>"+escape(str(x))+"</td>" for x in row) + "</tr>"
    display(HTML(content+"</tbody></table>"))

assert plot_stats["population"] == 1_371_980
assert len(plot_stats["baseline"]) == 30
assert len(plot_stats["figures"]) == 15
show_table(["Nguồn kết quả", "Phạm vi"], [
    ["Profile CP2", "34 cột, 1.371.980 khách, chốt 28/7/2020"],
    ["Phân bố gốc", "Toàn bộ khách; loại NULL chỉ khi chú thích yêu cầu"],
    ["So thời gian bằng SQL", "11 snapshot; 8 mốc đầu, mỗi mốc so đúng 30 và 90 ngày sau"],
    ["Kiểm chứng Spark", "Mẫu cố định 10.000 khách; 3 ngày chốt"],
])'''

    distribution_checks='''# Đối chiếu phân bố: NULL khác 0; không bỏ khách âm thầm.
n = plot_stats["population"]
for name, stats in plot_stats["baseline"].items():
    assert stats["n"] + stats["null"] == n
    assert stats["p05"] <= stats["p25"] <= stats["p50"] <= stats["p75"] <= stats["p95"] <= stats["p99"] <= stats["max"]
for histogram in plot_stats["histograms"].values():
    assert sum(histogram["counts"]) == histogram["denominator"]
for calendar_column in plot_stats["calendar"].values():
    assert sum(calendar_column["counts"]) == n
show_table(["Cột", "Có giá trị", "NULL", "P50", "P90", "P99", "Max"], [
    [name, f"{s['n']:,}", f"{s['null']:,}", s["p50"], s["p90"], s["p99"], s["max"]]
    for name, s in plot_stats["baseline"].items() if name in
    ["purchase_days_30d", "purchase_days_90d", "purchase_days_365d", "purchase_days_all", "median_gap_days", "gap_cv", "last_gap_days"]
])'''

    change_checks='''# Mỗi cặp phải có đủ cùng danh sách khách; các nhóm phải cộng lại đúng tổng.
assert len(snapshots["cutoffs"]) == 11
assert len(snapshots["days_30"]) == len(snapshots["days_90"]) == 8
assert [p["start"] for p in snapshots["days_30"]] == [p["start"] for p in snapshots["days_90"]]
for key, horizon in [("days_30", 30), ("days_90", 90)]:
    for pair in snapshots[key]:
        assert (date.fromisoformat(pair["end"])-date.fromisoformat(pair["start"])).days == horizon
        assert pair["end"] <= "2020-07-28"
for comparison in (snapshots["days_30"] + snapshots["days_90"]):
    assert comparison["overall"]["customers"] == 1_371_980
    assert sum(g["customers"] for g in comparison["by_history_activity"]) == 1_371_980
    assert comparison["overall"]["structural_violations"] == 0
rows = []
for key, label in [("days_30", "Đúng 30 ngày"), ("days_90", "Đúng 90 ngày")]:
    pair = snapshots[key][-1]
    for group in ["3-5", "6-10", "11+"]:
        s = next(g for g in pair["by_history_activity"]
                 if g["history_group"] == group and g["activity"] == "new_purchase")
        rows.append([label, pair["start"]+" → "+pair["end"], group,
                     f"{s['customers']:,}", *s["median_gap_days_abs_change_p50_p90"]])
show_table(["Phép so", "Hai mốc", "Ngày mua tại mốc đầu", "Khách mua thêm", "Δ nhịp P50", "Δ nhịp P90"], rows)'''

    leakage_checks='''# Toàn bộ bằng SQL và mẫu Spark là hai phạm vi khác nhau.
audit = metrics["independent_audit"]
spark = metrics["spark_sample_audit"]
assert audit["counts"]["source_customers"] == audit["counts"]["actual_rows"] == audit["counts"]["actual_unique_customers"] == 1_371_980
assert audit["counts"]["missing_customers"] == audit["counts"]["unknown_customers"] == 0
assert all(v["assertions_passed"] for v in snapshots["validation"].values())
checks = [("Đối chiếu CP2 đã lưu — toàn bộ khách", sum(audit["mismatches"].values()))]
checks += [("SQL cắt tương lai — "+cutoff, sum(result.values())) for cutoff, result in snapshots["leakage"].items()]
checks += [("SQL thêm tương lai — toàn bộ khách", sum(snapshots["injected_future"].values()))]
assert spark["customers"] == 10_000
assert len(spark["cutoffs"]) == 3 and len(spark["leakage"]) == 2
checks += [("Spark đối chiếu SQL — mẫu — "+cutoff, sum(result.values())) for cutoff, result in spark["cutoffs"].items()]
checks += [("Spark cắt tương lai — mẫu — "+cutoff, sum(result.values())) for cutoff, result in spark["leakage"].items()]
checks += [("Spark thêm tương lai — mẫu", sum(spark["injected_future"].values()))]
exact_day = metrics["exact_day_validation"]
assert exact_day["passed"] and len(exact_day["pairs"]) == 16
checks += [("Cửa sổ thay mới và lịch sử không đổi — đủ 16 cặp", sum(v for row in exact_day["pairs"] for key, v in row.items() if key.endswith("_violations")))]
assert all(difference == 0 for _, difference in checks)
show_table(["Phép kiểm chứng", "Số chênh lệch ngoài dung sai"], checks)
print("Tất cả phép đối chiếu đạt. gap_cv dùng dung sai số thực 1e-10; các cột khác so chính xác, kể cả NULL.")'''

    chunks=re.split(r'(?m)(?=^#{1,3} )',source)
    for chunk in chunks:
        if not chunk.strip():continue
        if chunk.startswith('## CP3 — Thiết kế so thời gian'):
            add_markdown('### Đối chiếu số phân bố trước khi so thời gian\n\nÔ này chỉ đọc số tổng hợp và kiểm tra phân vị/tổng số khách; không tính lại từ giao dịch.')
            add_code(distribution_checks)
        if chunk.startswith('## Tính đúng và thông tin tương lai'):
            add_markdown('### Đối chiếu số liệu so thời gian\n\nBảng này xét khách có mua thêm; không dùng P50 gộp cả khách không mua thêm để kết luận mọi khách ổn định.')
            add_code(change_checks)
        add_markdown(chunk)
        if chunk.startswith('# M2 NBT'):
            add_code(setup)
        if chunk.startswith('## Tính đúng và thông tin tương lai'):
            add_code(leakage_checks)

    add_markdown('## Chạy lại việc tạo hình và đồng bộ notebook\n\nCác hình phía trên là attachment, không phụ thuộc đường dẫn PNG khi chỉ mở để xem. '
        'Để cập nhật từ Parquet trên máy, bật cờ bên dưới. Ô này mặc định không chạy lại tác vụ lớn. '
        'Lệnh dựng lại Spark/SQL đầy đủ nằm trong mục Tái lập.')
    add_code('''import subprocess
import sys

RUN_REBUILD_VISUALS = False
if RUN_REBUILD_VISUALS:
    for script in ["plot_cp3_distributions.py", "report_cp3_snapshots.py", "update_cp3_notebook.py"]:
        subprocess.run([sys.executable, str(root / "scripts" / script)], cwd=root, check=True)
else:
    print("Đang dùng 15 hình nhúng đã kiểm chứng. Bật RUN_REBUILD_VISUALS khi muốn cập nhật từ dữ liệu trên máy.")''')

    for i,cell in enumerate(cells):
        text=cell['source']
        cell['id']=f'cp334-{i:03d}-'+hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]
        cell['source']=text.splitlines(keepends=True)
    notebook={'cells':cells,'metadata':{
        'kernelspec':previous.get('metadata',{}).get('kernelspec',{'display_name':'Python 3','language':'python','name':'python3'}),
        'language_info':{'name':'python','version':platform.python_version()},
        'cp3_34_report_sync':{'report':'docs/nbt_cp3_34.md','figures':15,
            'schema':'nbt_cp2_34_v1','cp3_run':RUN_NAME,'archive':str(ARCHIVE.relative_to(ROOT)).replace('\\','/'),
            'provenance':'Embedded figures generated from full-population aggregate statistics; Python verification cells executed during synchronization.'}},
        'nbformat':4,'nbformat_minor':5}
    embedded=sum(len(c.get('attachments',{})) for c in cells)
    assert embedded==15
    assert len({c['id'] for c in cells})==len(cells)
    assert count==5
    TARGET.write_text(json.dumps(notebook,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    print(f'NOTEBOOK_UPDATED: {len(cells)} cells; {embedded} embedded figures; {count} executed verification cells')
    print('Legacy archive:',ARCHIVE.relative_to(ROOT))


if __name__=='__main__':
    main()
