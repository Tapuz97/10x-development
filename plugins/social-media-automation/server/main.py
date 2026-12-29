"""Local editorial queue. No credentials, remote lookups, timers or publishing API."""
import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from functools import lru_cache
from zipfile import ZipFile
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
VERSION = json.loads((ROOT/'plugin.json').read_text(encoding='utf-8-sig'))['version']
UTC = timezone.utc
HOSTS = {
    'youtube': ('youtube.com', 'youtu.be'), 'instagram': ('instagram.com',),
    'tiktok': ('tiktok.com',), 'facebook': ('facebook.com', 'fb.watch'),
    'linkedin': ('linkedin.com',), 'x': ('x.com', 'twitter.com'),
}
STATUSES = ['pending', 'approved', 'scheduled', 'rejected', 'published']
MEDIA = {'.mp4', '.mov', '.mkv', '.m4v', '.webm', '.jpg', '.jpeg', '.png', '.webp', '.gif'}
FIELDS = ('post_id', 'platform', 'account', 'caption', 'media_path', 'media_sha256',
          'publish_at', 'timezone', 'publish_at_utc', 'rights_reference', 'status',
          'note', 'receipt_url', 'created_at', 'reviewed_at', 'recorded_at', 'provider', 'remote_id', 'scheduled_at')


def text(size, description='', values=None):
    field = dict(type='string', minLength=1, maxLength=size, description=description)
    if values:
        field['enum'] = list(values)
    return field


PLATFORM = text(16, 'Target platform', HOSTS)
POST = text(32, 'Local post_id returned by schedule_post')
LIMIT = dict(type='integer', minimum=1, maximum=100, default=25)


def tool(name, description, fields, optional=(), readonly=False):
    return dict(name=name, description=description, inputSchema=dict(
        type='object', properties=fields, additionalProperties=False,
        required=[k for k in fields if k not in optional]),
        annotations=dict(readOnlyHint=readonly, openWorldHint=False, destructiveHint=False))


TOOLS = [
    tool('schedule_post', 'Create a pending local draft for owned or permitted media. Never posts online.',
         dict(platform=PLATFORM, account=text(120, 'Account label only, no secrets'), caption=text(10000),
              media_path=text(4096, 'Absolute path to a local video or image'),
              publish_at=text(40, 'ISO local date and time, e.g. 2026-12-29T09:30. Include offset to disambiguate DST.'),
              timezone=text(100, 'UTC, fixed +HH:MM or -HH:MM, or an IANA zone such as Asia/Jerusalem'),
              rights_reference=text(1000, 'Record the source or permission to use this media'))),
    tool('review_post', 'Only on explicit user instruction, approve or reject a pending local draft. Reject can also withdraw approval.',
         dict(post_id=POST, decision=text(7, values=['approve', 'reject']), note=text(1000)), ('note',)),
    tool('list_posts', 'List local posts in schedule order. Optional filters.', dict(
        platform=PLATFORM, status=text(12, values=STATUSES), limit=LIMIT), ('platform', 'status', 'limit'), True),
    tool('due_posts', 'Read approved posts due now. Blocked media are reported separately. No publication or state changes.',
         dict(limit=LIMIT), ('limit',), True),
    tool('record_scheduled', 'Record a verified scheduler readback for an approved post. Does not contact the provider or post online.',
         dict(post_id=POST, provider=text(80,'Provider name only'), remote_id=text(256,'Existing scheduler record ID'))),
    tool('record_publication', 'After explicit confirmation, record an approved or scheduled post as manually published. The receipt is not verified online.',
         dict(post_id=POST, receipt_url=text(2048, 'HTTPS post permalink on the selected platform without credentials'))),
    tool('export_calendar', 'Write a new spreadsheet-safe local CSV of all posts in the data directory.', {}),
    tool('analyze_performance', 'Aggregate a local CSV by platform. Requires platform, views, likes, comments, shares. Optional post_id.',
         dict(csv_path=text(4096, 'Absolute path to a local UTF-8 CSV file')), readonly=True),
]
handoff_fields = TOOLS[0]['inputSchema']['properties'].copy()
del handoff_fields['media_path']
handoff_fields['manifest_path'] = text(4096,'Absolute path to the ContentStudio handoff JSON next to the asset')
TOOLS.append(tool('import_handoff', 'Verify one local ContentStudio asset and create a pending draft. Caption defaults to the manifest caption.',
                  handoff_fields, ('caption',)))
TOOLS.extend([
    tool('export_dashboard', 'Create a private local HTML review snapshot with media previews.', {}),
    tool('check_delivery', 'Verify the approved draft and file hash immediately before a separately authorized delivery.',
         dict(post_id=POST), readonly=True),
])
REGISTRY = {t['name']:t for t in TOOLS}


def validate(name, args):
    if not isinstance(name, str) or name not in REGISTRY or not isinstance(args, dict):
        raise ValueError('Unknown tool or invalid arguments')
    schema = REGISTRY[name]['inputSchema']
    if args.keys() - schema['properties'].keys() or set(schema['required']) - args.keys():
        raise ValueError('Unexpected or missing fields. See the tool input schema.')
    for key, value in args.items():
        spec = schema['properties'][key]
        if spec['type'] == 'integer':
            valid = type(value) is int and spec['minimum'] <= value <= spec['maximum']
        else:
            valid = (isinstance(value, str) and value.strip() and len(value) <= spec['maxLength']
                     and '\x00' not in value and ('enum' not in spec or value in spec['enum']))
        if not valid:
            raise ValueError('Invalid ' + key)
    return {k:v.strip() if isinstance(v,str) else v for k,v in args.items()}


def local_path(value):
    if value.startswith(('//', chr(92)*2)):
        raise ValueError('Use a local path')
    path = Path(value).expanduser()
    if not path.is_absolute() or (os.name == 'nt' and ':' in str(path)[2:]):
        raise ValueError('An absolute local path is required')
    path = path.resolve()
    if str(path).startswith(('//', chr(92)*2)):
        raise ValueError('Use a local path')
    return path


def home():
    path = local_path(os.environ.get('SOCIAL_MEDIA_HOME', str(Path.home()/'.local/share/social-media-automation')))
    if path == ROOT or ROOT in path.parents:
        raise ValueError('Set SOCIAL_MEDIA_HOME outside the plugin directory')
    return path


def media_hash(path):
    if path.suffix.lower() not in MEDIA or not path.is_file() or path.stat().st_size == 0:
        raise ValueError('Provide an existing, nonempty local video or image')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def stamp(value):
    return value.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def now():
    return stamp(datetime.now(UTC))


@lru_cache(maxsize=128)
def named_zone(zone):
    """Use the same bundled IANA rules on every host without installing packages."""
    try:
        with ZipFile(ROOT / 'vendor' / 'tzdata.zip') as archive, archive.open(zone) as data:
            return ZoneInfo.from_file(data, key=zone)
    except KeyError:
        raise ValueError('Unknown IANA zone. Use Asia/Jerusalem, UTC or a fixed offset such as +02:00.') from None


def scheduled(value, zone):
    if not re.fullmatch(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:\d\d)?', value):
        raise ValueError('Use ISO date and time with minute or second precision')
    dt = datetime.fromisoformat(value.replace('Z','+00:00'))
    if zone == 'UTC':
        tz = UTC
    elif re.fullmatch(r'[+-](?:0\d|1[0-3]):[0-5]\d|[+-]14:00', zone):
        tz = timezone(timedelta(minutes=(int(zone[1:3])*60 + int(zone[4:])) * (-1 if zone[0]=='-' else 1)))
    else:
        tz = named_zone(zone)
    naive = dt.replace(tzinfo=None)
    instants = set()
    for fold in (0,1):
        candidate = naive.replace(tzinfo=tz, fold=fold)
        utc = candidate.astimezone(UTC)
        if utc.astimezone(tz).replace(tzinfo=None) != naive:
            continue
        if dt.utcoffset() is None or candidate.utcoffset() == dt.utcoffset():
            instants.add(utc)
    if len(instants) != 1:
        raise ValueError('Nonexistent or ambiguous local time, or offset mismatch. Provide a valid time and matching UTC offset.')
    return stamp(instants.pop())


def connect(base):
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    conn = sqlite3.connect(base/'queue.sqlite3', timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS posts(
        post_id TEXT PRIMARY KEY, platform TEXT NOT NULL, account TEXT NOT NULL, caption TEXT NOT NULL,
        media_path TEXT NOT NULL, media_sha256 TEXT NOT NULL, publish_at TEXT NOT NULL, timezone TEXT NOT NULL,
        publish_at_utc TEXT NOT NULL, rights_reference TEXT NOT NULL, status TEXT NOT NULL,
        note TEXT, receipt_url TEXT UNIQUE, created_at TEXT NOT NULL, reviewed_at TEXT, recorded_at TEXT,
        fingerprint TEXT NOT NULL, provider TEXT, remote_id TEXT, scheduled_at TEXT)""")
    columns = {row['name'] for row in conn.execute('PRAGMA table_info(posts)')}
    for field in ('provider', 'remote_id', 'scheduled_at'):
        if field not in columns:
            conn.execute('ALTER TABLE posts ADD COLUMN '+field+' TEXT')
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS remote_receipt ON posts(provider COLLATE NOCASE,remote_id)')
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_copy ON posts(fingerprint) WHERE status!='rejected'")
    conn.execute('CREATE INDEX IF NOT EXISTS schedule ON posts(status,publish_at_utc)')
    return conn


def public(row):
    return {key:row[key] for key in FIELDS}


def fetch(db, key):
    row = db.execute('SELECT * FROM posts WHERE post_id=?', (key,)).fetchone()
    if row is None:
        raise ValueError('Unknown post_id')
    return public(row)


def unchanged(row):
    return media_hash(local_path(row['media_path'])) == row['media_sha256']


def import_handoff(db,args):
    manifest=local_path(args.pop('manifest_path'))
    if manifest.suffix.lower()!='.json' or not manifest.is_file() or manifest.stat().st_size>1_000_000:
        raise ValueError('Provide a local ContentStudio JSON manifest under 1 MB')
    data=json.loads(manifest.read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or data.get('target')!='social-media-automation' or data.get('status')!='draft':
        raise ValueError('Expected a ContentStudio draft for social-media-automation')
    name=data.get('path')
    if (not isinstance(name,str) or not name or any(x in name for x in ('/',chr(92),':',chr(0)))
            or name in ('.','..') or name!=name.strip()):
        raise ValueError('Asset must be a single file name in the manifest directory')
    asset=manifest.parent/name
    if asset.is_symlink() or asset.resolve().parent!=manifest.parent:
        raise ValueError('Asset must be a direct local file')
    expected=data.get('sha256')
    if not isinstance(expected,str) or not re.fullmatch('[a-f0-9]{64}',expected):
        raise ValueError('Invalid handoff SHA-256')
    args.setdefault('caption',data.get('caption'))
    args['media_path']=str(asset)
    return create(db,validate('schedule_post',args),expected)


def create(db, args, expected=None):
    path = local_path(args['media_path'])
    digest = media_hash(path)
    if expected is not None and digest!=expected:
        raise ValueError('Handoff media SHA-256 mismatch')
    utc = scheduled(args['publish_at'], args['timezone'])
    signature = [args['platform'], args['account'].casefold().lstrip('@'), digest,
                 ' '.join(args['caption'].split()).casefold()]
    fp = hashlib.sha256(json.dumps(signature).encode()).hexdigest()
    key = uuid.uuid4().hex
    try:
        db.execute("""INSERT INTO posts(post_id,platform,account,caption,media_path,media_sha256,
            publish_at,timezone,publish_at_utc,rights_reference,status,created_at,fingerprint)
            VALUES(?,?,?,?,?,?,?,?,?,?,'pending',?,?)""",
            (key,args['platform'],args['account'],args['caption'],str(path),digest,
             args['publish_at'],args['timezone'],utc,args['rights_reference'],now(),fp))
    except sqlite3.IntegrityError:
        raise ValueError('Duplicate caption and media for that platform and account. Review the existing post.') from None
    return fetch(db,key)


def transition(db,name,args):
    key = args['post_id']
    db.execute('BEGIN IMMEDIATE')
    post = fetch(db,key)
    if name == 'review_post':
        approve = args['decision']=='approve'
        if post['status'] != 'pending' and not (post['status']=='approved' and not approve):
            raise ValueError('Only pending posts may be approved. Only pending or approved posts may be rejected.')
        if approve and not unchanged(post):
            raise ValueError('The file changed. Reject and reschedule the revised media.')
        db.execute('UPDATE posts SET status=?,note=?,reviewed_at=? WHERE post_id=?',
                   ('approved' if approve else 'rejected', args.get('note'), now(), key))
    elif name=='record_scheduled':
        if post['status']!='approved':
            raise ValueError('Only approved posts can be marked scheduled')
        if not unchanged(post):
            raise ValueError('Media changed after approval')
        try:
            db.execute("UPDATE posts SET status='scheduled',provider=?,remote_id=?,scheduled_at=? WHERE post_id=?",
                       (args['provider'],args['remote_id'],now(),key))
        except sqlite3.IntegrityError:
            raise ValueError('Scheduler record already linked to another post') from None
    else:
        if post['status'] not in ('approved','scheduled'):
            raise ValueError('Only approved or scheduled posts can receive a publication receipt')
        link = args['receipt_url']
        url = urlsplit(link)
        host = url.hostname or ''
        if (url.scheme!='https' or url.username is not None or url.port not in (None,443)
            or not url.path.strip('/') or any(c.isspace() or c==chr(92) for c in link)
            or not any(host==h or host.endswith('.'+h) for h in HOSTS[post['platform']])):
            raise ValueError('Use a direct HTTPS post URL for the approved platform')
        try:
            db.execute("UPDATE posts SET status='published',receipt_url=?,recorded_at=? WHERE post_id=?", (link,now(),key))
        except sqlite3.IntegrityError:
            raise ValueError('This receipt URL was already recorded') from None
    return fetch(db,key)


def select_posts(db,args,due):
    conditions,params=[],[]
    if due:
        conditions.extend(["status='approved'","publish_at_utc<=?"])
        params.append(now())
    for key in ('platform','status'):
        if key in args:
            conditions.append(key+'=?')
            params.append(args[key])
    where = ' WHERE '+' AND '.join(conditions) if conditions else ''
    rows=db.execute('SELECT * FROM posts'+where+' ORDER BY publish_at_utc,created_at,post_id LIMIT ?',
                    [*params,args.get('limit',25)])
    posts,blocked=[],[]
    for row in rows:
        if due:
            try:
                valid=unchanged(row)
            except (ValueError,OSError):
                valid=False
            if not valid:
                blocked.append(dict(post_id=row['post_id'],reason='Media missing or changed. Review before using.'))
                continue
        posts.append(public(row))
    return dict(posts=posts,blocked=blocked) if due else dict(posts=posts)


def export(db,base):
    folder = base/'exports'
    if folder.is_symlink():
        raise ValueError('Export directory may not be a symbolic link')
    folder.mkdir(mode=0o700,exist_ok=True)
    target = folder/('calendar-'+uuid.uuid4().hex+'.csv')
    def safe(cell):
        if cell and cell.lstrip().startswith(('=', '+', '-', '@')):
            return "'"+cell
        return cell
    count=0
    with target.open('x',newline='',encoding='utf-8-sig') as out:
        writer=csv.writer(out,quoting=csv.QUOTE_ALL)
        writer.writerow(FIELDS)
        for row in db.execute('SELECT * FROM posts ORDER BY publish_at_utc,post_id'):
            writer.writerow([safe(row[key]) for key in FIELDS])
            count+=1
    return dict(csv_path=str(target),rows=count)


def analyze(path):
    if path.suffix.lower()!='.csv' or not path.is_file() or path.stat().st_size>10_000_000:
        raise ValueError('Provide a local UTF-8 CSV of up to 10 MB')
    metrics=('views','likes','comments','shares')
    totals,seen={},set()
    with path.open(encoding='utf-8-sig',newline='') as stream:
        records=csv.DictReader(stream)
        cols=records.fieldnames or []
        if len(set(cols))!=len(cols) or not set(('platform',*metrics)).issubset(cols):
            raise ValueError('CSV requires unique headers including platform, views, likes, comments and shares')
        for i,row in enumerate(records,2):
            platform=(row['platform'] or '').strip().lower()
            if platform not in HOSTS or None in row or any(not re.fullmatch(r'[0-9]{1,15}', row[k] or '') for k in metrics):
                raise ValueError(f'Invalid platform or counts in row {i}')
            key=(row.get('post_id') or '').strip()
            if key and (platform,key) in seen:
                raise ValueError(f'Duplicate platform and post_id at row {i}')
            if key:
                seen.add((platform,key))
            group=totals.setdefault(platform,dict(posts=0,**dict.fromkeys(metrics,0)))
            group['posts']+=1
            for k in metrics:
                group[k]+=int(row[k])
    if not totals:
        raise ValueError('No performance rows')
    for group in totals.values():
        interactions=group['likes']+group['comments']+group['shares']
        group['engagement_percent']=round(100*interactions/group['views'],4) if group['views'] else None
    return dict(by_platform=totals,formula='100 * (likes + comments + shares) / views')


def run(name,args):
    args=validate(name,args)
    if name=='analyze_performance':
        return analyze(local_path(args['csv_path']))
    base=home()
    with closing(connect(base)) as db, db:
        if name=='schedule_post':
            return create(db,args)
        if name=='import_handoff':
            return import_handoff(db,args)
        if name in ('review_post','record_publication','record_scheduled'):
            return transition(db,name,args)
        if name=='export_dashboard':
            from dashboard import export_page
            return export_page(db,base,now())
        if name=='check_delivery':
            row=fetch(db,args['post_id'])
            if row['status']!='approved' or not unchanged(row):
                raise ValueError('Delivery requires an approved post and unchanged media')
            return row
        if name=='export_calendar':
            return export(db,base)
        return select_posts(db,args,name=='due_posts')


def rpc(msg):
    def error(code,message):
        return dict(jsonrpc='2.0',id=key,error=dict(code=code,message=message))
    key=msg.get('id') if isinstance(msg,dict) else None
    if not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0' or not isinstance(msg.get('method'),str):
        return error(-32600,'Invalid request')
    if 'id' not in msg:
        return None
    method=msg['method']
    params=msg.get('params',{})
    if not isinstance(params,dict):
        return error(-32602,'Expected object params')
    if method=='initialize':
        protocol=params.get('protocolVersion')
        supported=('2024-11-05','2025-03-26','2025-06-18','2025-11-25')
        result=dict(protocolVersion=protocol if protocol in supported else supported[-1],
                    capabilities=dict(tools=dict(listChanged=False)),
                    serverInfo=dict(name='social-media-automation',version=VERSION))
    elif method=='ping':
        result={}
    elif method=='tools/list':
        result=dict(tools=TOOLS)
    elif method=='tools/call':
        try:
            data=run(params.get('name'),params.get('arguments',{}))
            result=dict(structuredContent=data,content=[dict(type='text',text=json.dumps(data))],isError=False)
        except (ValueError,OSError,sqlite3.Error,csv.Error,OverflowError) as exc:
            message=str(exc) if isinstance(exc,ValueError) and not isinstance(exc,UnicodeError) else 'Local file, time, or database error'
            result=dict(content=[dict(type='text',text=message)],isError=True)
    else:
        return error(-32601,'Method not found')
    return dict(jsonrpc='2.0',id=key,result=result)


if __name__=='__main__':
    for line in sys.stdin.buffer:
        try:
            request=json.loads(line)
        except (ValueError,RecursionError):
            response=dict(jsonrpc='2.0',id=None,error=dict(code=-32700,message='Parse error'))
        else:
            try:
                response=rpc(request)
            except Exception:
                response=dict(jsonrpc='2.0',id=None,error=dict(code=-32603,message='Internal error'))
        if response is not None:
            print(json.dumps(response),flush=True)
