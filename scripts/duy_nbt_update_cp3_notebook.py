"""Build and execute a notebook that calculates distributions from Parquet and plots them."""
import ast
import base64
import hashlib
import json
import platform
from pathlib import Path
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output

ROOT=Path(__file__).resolve().parents[1]

def main():
    plot_path=ROOT/'scripts/duy_nbt_plot_cp3_distributions.py'
    tree=ast.parse(plot_path.read_text(encoding='utf-8'))
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    cells=[]; namespace={'__name__':'__notebook__'}; count=0
    InteractiveShell.instance()
    def markdown(text):
        cells.append(dict(cell_type='markdown',metadata={},source=text.strip()+'\n'))
    def code(text):
        nonlocal count
        count+=1
        with capture_output(stdout=True,stderr=True,display=True) as result:
            exec(compile(text,'duy_nbt_notebook','exec'),namespace)
        outputs=[]
        if result.stdout:outputs.append(dict(output_type='stream',name='stdout',text=result.stdout))
        if result.stderr:outputs.append(dict(output_type='stream',name='stderr',text=result.stderr))
        outputs.extend(dict(output_type='display_data',data=o.data,metadata=o.metadata) for o in result.outputs)
        cells.append(dict(cell_type='code',metadata={},source=text+'\n',execution_count=count,outputs=outputs))
    markdown('# M2 NBT — CP2 34 cột và kiểm chứng CP3\n\nCác biểu đồ bên dưới được **tính từ Parquet và vẽ bằng Matplotlib khi chạy ô code**. Không đọc PNG có sẵn, không dùng Markdown attachment. Output đang thấy là kết quả lần chạy đã thực hiện.\n\nCần Silver/profile CP2 và 11 snapshot tại `spark_output/` trên máy. Nếu chưa có snapshot, chạy `scripts/duy_nbt_calculate_cp3_sql.py`. Dữ liệu khách không đưa lên Git.')
    setup="""import sys
from pathlib import Path
root = next(p for p in (Path.cwd().resolve(), *Path.cwd().resolve().parents)
            if (p/'scripts/duy_nbt_cp3_config.py').exists())
if str(root/'scripts') not in sys.path: sys.path.insert(0, str(root/'scripts'))
"""
    header=[]
    for node in tree.body:
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.Assign)):
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ROOT' for t in node.targets):
                header.append('ROOT = root');continue
            header.append(ast.unparse(node))
        elif isinstance(node,ast.FunctionDef) and node.name in ['fmt','style','box']:
            header.append(ast.unparse(node))
    inline="""
from io import BytesIO
from IPython.display import display, Image
rendered_figures = []
def finish(fig, name, title, note):
    import textwrap
    fig.suptitle(title, fontsize=17, fontweight='bold', x=.025, ha='left', y=.995)
    fig.text(.025,.012,'\\n'.join(textwrap.wrap(note,155)),fontsize=9,color='#526679',va='bottom')
    fig.tight_layout(rect=[.01,.075,.99,.945],h_pad=3,w_pad=2)
    buffer=BytesIO()
    fig.savefig(buffer,format='png',dpi=160,bbox_inches='tight')
    display(Image(data=buffer.getvalue()))
    plt.close(fig)
    rendered_figures.append(name)
"""
    code(setup+'\n'+'\n'.join(header)+'\n'+inline)
    pending=[]
    for node in function.body:
        pending.append(ast.unparse(node))
        calls=[x for x in ast.walk(node) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='finish']
        if not calls:continue
        title=next((c.args[2].value for c in calls if len(c.args)>2 and isinstance(c.args[2],ast.Constant)),None)
        if isinstance(node,ast.For):title='CP3 — Vẽ mức thay đổi sau đúng 30 và 90 ngày'
        markdown('## '+(title or 'Biểu đồ CP3')+'\n\nÔ dưới tự truy vấn, tính phân bố/phân vị và vẽ; cỡ mẫu và quy tắc đọc được ghi trên hình.')
        code('\n'.join(pending));pending=[]
        if any(len(c.args)>1 and isinstance(c.args[1],ast.Constant) and c.args[1].value=='13_change_by_history' for c in calls):break
    code("assert len(rendered_figures)==15\nassert len(metrics['days_30'])==len(metrics['days_90'])==8\nfor key,h in [('days_30',30),('days_90',90)]:\n    assert all(p['elapsed_days']==h for p in metrics[key])\ncon.close()\nprint('Đã tính và vẽ đủ 15 hình từ Parquet; lịch so 30/90 ngày đúng.')")
    report=(ROOT/'docs/nbt_cp3_34.md').read_text(encoding='utf-8')
    for heading in ['CP3 — Thiết kế so thời gian','Tính đúng và thông tin tương lai','Kết luận theo từng nhóm thuộc tính','Đọc kết quả và giới hạn']:
        marker='## '+heading+'\n'
        part=report.split(marker,1)[1].split('\n## ',1)[0]
        markdown(marker+part)
    for filename in ['data_dictionary.md','duy_nbt_trinh_bay_ho_so.md']:
        document=ROOT/'docs'/filename
        if document.exists():
            body=re.sub(r'(?m)^(#{1,4}) ',r'#\1 ',document.read_text(encoding='utf-8'))
            markdown(body)
            cells[-1]['metadata']['duy_team_dictionary']=filename
    for i,c in enumerate(cells):
        c['id']='duy-nbt-'+str(i)+'-'+hashlib.sha256(c['source'].encode()).hexdigest()[:8]
        c['source']=c['source'].splitlines(keepends=True)
    notebook=dict(cells=cells,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python',version=platform.python_version()),duy_nbt=dict(plots='Computed from Parquet and rendered during execution',figure_count=15)),nbformat=4,nbformat_minor=5)
    target=ROOT/'notebooks/profile_nbt_duy.ipynb'
    target.write_text(json.dumps(notebook,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    print('Executed notebook:',count,'code cells;',len(namespace['rendered_figures']),'freshly plotted figures; no attachments')

if __name__=='__main__':main()
