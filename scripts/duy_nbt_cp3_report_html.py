"""Render this report's Markdown subset to portable, offline HTML."""
import base64
import html
import re
from pathlib import Path


def inline(text):
    value=html.escape(text)
    value=re.sub(r'`([^`]+)`',r'<code>\1</code>',value)
    value=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',value)
    value=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',value)
    return value


def render_report(markdown,output):
    output=Path(output)
    lines=markdown.splitlines()
    body=[]; toc=[]; i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:
            i+=1;continue
        if line.startswith('```'):
            code=[];i+=1
            while i<len(lines) and not lines[i].startswith('```'):
                code.append(lines[i]);i+=1
            body.append('<pre><code>'+html.escape('\n'.join(code))+'</code></pre>')
        elif line.startswith('#'):
            level=len(line)-len(line.lstrip('#'))
            text=line[level:].strip()
            ident='h-'+re.sub(r'[^\w]+','-',text.lower()).strip('-')
            body.append(f'<h{level} id="{ident}">{inline(text)}</h{level}>')
            if level==2:toc.append((ident,text))
        elif line.startswith('!['):
            match=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',line)
            if not match:raise ValueError('Unsupported image syntax: '+line)
            alt,path=match.groups()
            source=(output.parent/path).resolve()
            blob=base64.b64encode(source.read_bytes()).decode('ascii')
            body.append(f'<figure><img src="data:image/png;base64,{blob}" alt="{html.escape(alt)}" '
                        'tabindex="0" role="button" aria-label="Phóng to biểu đồ: '+html.escape(alt)+'" '
                        'onclick="showChart(this)" onkeydown="if(event.key===\'Enter\')showChart(this)">'
                        '<figcaption>Bấm vào biểu đồ để phóng to. Hình dùng số tổng hợp trên toàn bộ khách đủ điều kiện.</figcaption></figure>')
        elif line.startswith('|'):
            table=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',x) for x in cells):table.append(cells)
                i+=1
            if len({len(r) for r in table})!=1:raise ValueError('Inconsistent table columns')
            body.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in table[0])+'</tr></thead><tbody>')
            for row in table[1:]:body.append('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in row)+'</tr>')
            body.append('</tbody></table></div>');continue
        elif line.startswith('- '):
            body.append('<ul>')
            while i<len(lines) and lines[i].strip().startswith('- '):
                body.append('<li>'+inline(lines[i].strip()[2:])+'</li>');i+=1
            body.append('</ul>');continue
        else:
            paragraph=[line]
            while i+1<len(lines) and lines[i+1].strip() and not lines[i+1].startswith(('#','|','- ','![','```')):
                i+=1;paragraph.append(lines[i].strip())
            body.append('<p>'+inline(' '.join(paragraph))+'</p>')
        i+=1
    navigation=''.join(f'<a href="#{ident}">{html.escape(text)}</a>' for ident,text in toc)
    document='''<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CP3 · Phân bố và kiểm chứng profile 34 cột</title>
<style>
:root{color-scheme:light;--ink:#193449;--muted:#566d80;--line:#dce4eb;--blue:#17638e}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}
body{margin:0;background:#f5f7fa;color:var(--ink);font:16px/1.7 system-ui,-apple-system,"Segoe UI",sans-serif}
aside{position:fixed;inset:0 auto 0 0;width:240px;padding:28px 20px;background:#fff;border-right:1px solid var(--line);overflow:auto}
aside strong{display:block;font-size:20px;margin-bottom:6px}aside small{color:var(--muted)}nav{margin-top:24px}
nav a{display:block;color:var(--muted);font-size:13px;padding:8px 0;border-bottom:1px solid #eef1f5;text-decoration:none}nav a:hover{color:var(--blue)}
main{max-width:1510px;margin-left:240px;padding:40px 4vw 80px}article{max-width:1170px;margin:auto}
h1{font-size:34px;line-height:1.25;margin:0 0 32px;letter-spacing:-.7px}h2{font-size:25px;line-height:1.35;margin:56px 0 20px;padding-top:20px;border-top:2px solid var(--line)}
h3{font-size:20px;margin:38px 0 14px;line-height:1.45}p,li{max-width:100ch}li{margin:9px 0}a{color:var(--blue)}
figure{margin:18px 0;background:white;border:1px solid var(--line);border-radius:10px;padding:10px;overflow:hidden}
figure img{display:block;width:100%;height:auto;cursor:zoom-in}figcaption{font-size:12px;color:var(--muted);padding:8px 12px 2px}
.table-wrap{overflow-x:auto;background:#fff;border:1px solid var(--line);border-radius:8px;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:13px;white-space:nowrap}
td,th{padding:10px 12px;text-align:right;border-bottom:1px solid var(--line)}td:first-child,th:first-child{text-align:left}th{background:#eaf0f5;color:#264a66}tr:nth-child(even){background:#f8fafc}
code{background:#e8edf2;border-radius:4px;padding:2px 5px;font-size:.87em}pre{overflow:auto;background:#e8edf2;padding:20px;border-radius:8px;font-size:13px}pre code{padding:0}
.badge{font-size:12px;font-weight:650;letter-spacing:.06em;text-transform:uppercase;color:var(--blue);margin-bottom:14px}
dialog{width:98vw;max-width:98vw;height:95vh;max-height:95vh;border:1px solid var(--line);border-radius:10px;padding:0;background:white}
dialog::backdrop{background:#152839b8}.dialog-bar{position:sticky;top:0;display:flex;justify-content:space-between;gap:20px;align-items:center;padding:12px 20px;background:#fff;border-bottom:1px solid var(--line);z-index:1}
.dialog-content{overflow:auto;height:calc(100% - 65px);padding:20px}.dialog-content img{width:max(1350px,100%);height:auto}button{font:inherit;cursor:pointer;background:#e8edf2;border:1px solid #c7d2de;border-radius:6px;padding:5px 16px}
@media(max-width:1000px){aside{position:static;width:100%;padding:18px 24px;border:0;border-bottom:1px solid var(--line)}nav{display:none}main{margin:0;padding:24px 18px}h1{font-size:28px}h2{font-size:23px}}
@media print{aside,.badge,dialog,figcaption{display:none}main{margin:0;padding:0}body{background:white;font-size:10pt}figure{break-inside:avoid}h2{break-before:page}h3{break-after:avoid}.table-wrap{overflow:visible}table{white-space:normal;font-size:8pt}}
</style></head><body><aside><strong>CP3 · Profile 34 cột</strong><small>Phân bố → biến động → kiểm chứng</small><nav>'''+navigation+'''</nav></aside>
<main><article><div class="badge">H&amp;M · hồ sơ thời điểm mua · CP3</div>'''+''.join(body)+'''</article></main>
<dialog id="zoom"><div class="dialog-bar"><span id="zoom-title"></span><button onclick="document.getElementById('zoom').close()">Đóng ✕</button></div><div class="dialog-content" id="zoom-body"></div></dialog>
<script>function showChart(img){const d=document.getElementById('zoom');document.getElementById('zoom-title').textContent=img.alt;
const full=document.createElement('img');full.src=img.src;full.alt=img.alt;document.getElementById('zoom-body').replaceChildren(full);d.showModal();}
document.getElementById('zoom').addEventListener('click',e=>{if(e.target===e.currentTarget)e.currentTarget.close()});</script>
</body></html>'''
    output.write_text(document,encoding='utf-8')
    return len(toc)
