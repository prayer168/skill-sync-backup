"""Compare Google Drive connector metadata to an immutable local backup."""
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timezone, timedelta
import argparse, hashlib, json, re, sys

def digest(p):
    with p.open('rb') as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        return h.hexdigest()

def compare(folder, remote):
    folder=folder.resolve()
    if not (remote.get('schema')==1 and remote.get('complete') is True and
            remote.get('source')=='Google Drive' and remote.get('name')==folder.name and
            re.fullmatch(r'https://drive\.google\.com/drive/(?:u/\d+/)?folders/'+re.escape(remote['root'])+r'(?:[?/].*)?',remote['url'])):
        raise ValueError('快照不完整或資料夾不符')
    if not remote['root'] or not remote['checked']:raise ValueError('缺少雲端識別或時間')
    local={}
    for p in folder.rglob('*'):
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)():raise ValueError('不跟隨連結')
        if p.is_file():local[p.relative_to(folder).as_posix()]=p
    problems=[]
    if 'manifest.json' in local:
        m=json.loads(local['manifest.json'].read_text(encoding='utf-8-sig'))
        archives=m['archives']
        if not isinstance(archives,dict) or not archives:raise ValueError('空白清單')
        if m.get('errors'):problems.append('來源備份報告有未解決問題')
    else:
        archives={k:None for k in local if k.lower().endswith('.zip')}
        if not archives:raise ValueError('沒有可核對的 ZIP')
    folders={'':remote['root']}
    seen={remote['root']}
    for d in sorted(remote['dirs'],key=lambda d:d['path'].count('/')):
        path=d['path']
        if path in folders or d['id'] in seen or d['parent']!=folders.get(path.rpartition('/')[0]):
            problems.append('重複或錯置目錄 '+path)
        folders[path]=d['id']
        seen.add(d['id'])
    files=defaultdict(list)
    for f in remote['files']:
        path=f['path']
        if f['id'] in seen or not f['id'] or f['title']!=path.rpartition('/')[2] or f['parent']!=folders.get(path.rpartition('/')[0]):
            problems.append('重複或錯置檔案 '+path)
        seen.add(f['id'])
        files[path].append(f)
    rows=[]
    for path in sorted(set(files)|set(archives)|set(local)):
        p=local.get(path)
        group=files[path]
        row={'path':path,'archive':path.lower().endswith('.zip'),'issues':[]}
        issues=row['issues']
        if row['archive'] and path not in archives:issues.append('清單以外 ZIP')
        if path.endswith('.partial'):issues.append('未完成暫存檔')
        if not p:issues.append('本機缺檔')
        else:
            row.update(size=p.stat().st_size,sha256=digest(p))
            if path in archives and 'manifest.json' in local and archives[path]!=row['sha256']:
                issues.append('與備份清單不符')
        if not group:issues.append('雲端缺檔')
        elif len(group)!=1:issues.append('雲端重複')
        else:
            f=group[0]
            row.update(driveId=f['id'],driveSize=f.get('size'),driveSha256=f.get('sha256'))
            if p and str(row['size'])!=str(f.get('size')):issues.append('大小不同或未知')
            if not f.get('sha256'):issues.append('雲端未提供 SHA-256')
            elif p and f['sha256'].lower()!=row['sha256']:issues.append('雜湊不符')
        rows.append(row)
    good=[r for r in rows if not r['issues']]
    return dict(verified=not problems and len(good)==len(rows),folder=str(folder),url=remote['url'],
                checked=remote['checked'],manifest='manifest.json' in local,expected=len(archives),
                matched=sum(r['archive'] for r in good),archiveBytes=sum(r['size'] for r in good if r['archive']),
                other=sum(not r['archive'] for r in good),problems=problems,rows=rows)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('inventory',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    if a.output.resolve().is_relative_to(a.folder.resolve()):parser.error('報告必須放在備份目錄外')
    r=compare(a.folder,json.loads(a.inventory.read_text(encoding='utf-8-sig')))
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'verification.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
    verdict='已核對' if r['verified'] else '未通過'
    t=datetime.fromisoformat(r['checked'].replace('Z','+00:00')).astimezone(timezone(timedelta(hours=8)))
    lines=['# Google Drive 雲端校驗結果',f"{verdict}　{t:%Y-%m-%d %H:%M:%S}（臺北）",
           f"[開啟雲端備份]({r['url']})",r['folder'],
           f"ZIP 通過 {r['matched']} / {r['expected']}，合計 {r['archiveBytes']:,} bytes。另核對 {r['other']} 份檔案。",
           '依相對路徑、父資料夾、大小及雲端 SHA-256 比對。'+('另核對原始 manifest.json。' if r['manifest'] else '舊版備份無清單，僅以本機現存檔案為準。'),
           '結果限上述雲端讀取時間。逐檔識別、大小與雜湊見 verification.json。','## 差異']
    lines+=r['problems']+[x['path']+'　'+'、'.join(x['issues']) for x in r['rows'] if x['issues']] or ['無']
    (a.output/'verification.md').write_text('\n\n'.join(lines),encoding='utf8')
    print(verdict,r['matched'],r['expected'],r['other'],r['archiveBytes'])
    return 0 if r['verified'] else 2

if __name__=='__main__':sys.exit(main())
