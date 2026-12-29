"""Read-only offline review page. No listener, network calls or credentials."""
from html import escape
from pathlib import Path
from uuid import uuid4

HEADER = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; media-src file:; img-src file:">
<title>Editorial calendar</title><style>
*{box-sizing:border-box}body{background:#f3f3ee;color:#162e28;font:16px/1.5 system-ui;margin:auto;padding:4vw;max-width:1300px}
h1{font-size:clamp(2rem,5vw,4rem);letter-spacing:-.05em;line-height:1.1;margin:0}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:20px;margin:2rem 0}
article{background:white;padding:18px;border:1px solid #dedfd7;border-radius:16px;min-width:0;overflow-wrap:anywhere}
header{display:flex;justify-content:space-between;gap:10px;align-items:start}
span{font-size:.8rem;font-weight:600;border-radius:30px;background:#ffe9ac;padding:4px 11px}
.approved,.scheduled{background:#c9eef1}.published{background:#c9f5d5}.rejected{background:#e5e5e5}
video,img{width:100%;height:280px;object-fit:contain;background:#151b1a;border-radius:8px;margin-top:15px}
p[dir]{white-space:pre-wrap}small,time{display:block;color:#526660}summary{cursor:pointer}code{font-size:12px}
</style><h1>Editorial calendar</h1>"""


def export_page(db, base, timestamp):
    folder = base / 'exports'
    if folder.is_symlink():
        raise ValueError('Invalid export directory')
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / ('review-' + uuid4().hex + '.html')
    count = 0
    with path.open('x', encoding='utf8') as out:
        out.write(HEADER + '<p>Local snapshot · ' + escape(timestamp) +
                  ' · Media previews use the current local files. Verify before delivery.</p><main>')
        for row in db.execute('SELECT * FROM posts ORDER BY publish_at_utc, post_id'):
            count += 1
            asset = Path(row['media_path'])
            url = escape(asset.as_uri())
            item = {k: escape(str(row[k] or '')) for k in row.keys()}
            preview = (f'<img loading="lazy" src="{url}" alt="Draft preview">' if
                       asset.suffix.lower() in {'.png','.jpg','.jpeg','.gif','.webp'} else
                       f'<video controls preload="metadata" src="{url}"></video>')
            out.write(('''<article><header><strong>{platform}<small dir="auto">{account}</small></strong>
            <span class="{status}">{status}</span></header>''' + preview + '''
            <time>{publish_at} · {timezone}</time><p dir="auto">{caption}</p>
            <details><summary>Review details</summary><code>{post_id}</code>
            <p dir="auto">{rights_reference}</p><p dir="auto">{note}</p>
            <small>{provider} {remote_id} {receipt_url}</small></details></article>''').format_map(item))
        out.write('</main></html>')
    return dict(html_path=str(path), rows=count)
