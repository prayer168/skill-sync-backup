"""Cross-platform sync using a verified Skill Atlas inventory. Python 3.10+."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
import argparse, json, hashlib, re, shutil, subprocess, zipfile, os, sys
from tempfile import TemporaryDirectory

def require(ok,msg):
    if not ok: raise ValueError(msg)

def sha(data): return hashlib.sha256(data).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def now(): return datetime.now(timezone(timedelta(hours=8)))
def git(p,*args):
    return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.PIPE).decode().strip()
def safe(s):
    require(re.fullmatch(r'[a-zA-Z0-9_-][a-zA-Z0-9._-]*',s) and not s.endswith('.'),s)
    return s
def tree(p,raw=False):
    require(p.is_dir() and not p.is_symlink() and not getattr(p,'is_junction',lambda:False)(),p)
    result={}
    for root,dirs,names in os.walk(p,onerror=lambda e: (_ for _ in ()).throw(e)):
        dirs[:]=[k for k in dirs if k!='.git' and (raw or k!='__pycache__')]
        for name in dirs+names:
            f=Path(root)/name
            require(not f.is_symlink() and not getattr(f,'is_junction',lambda:False)(),f)
        for name in names:
            if name=='.git':continue
            f=Path(root)/name
            require(name.lower() not in ('.env','.env.local','credentials.json','token.json','id_rsa') and not name.endswith(('.pem','.pfx')),f)
            data=f.read_bytes()
            result[f.relative_to(p).as_posix()]=sha(data if raw or b'\0' in data else data.replace(b'\r\n',b'\n'))
    return result

def repo_archive(p,z):
    z.parent.mkdir(exist_ok=True,parents=True)
    require(not z.exists(),z)
    temp=z.with_suffix('.partial')
    git(p,'-c','core.autocrlf=false','archive','--format=zip','--output='+str(temp.resolve()),'HEAD')
    expected={row.split('\t',1)[1]:row.split()[1] for row in git(p,'-c','core.quotePath=false','ls-files','-s').splitlines()}
    with zipfile.ZipFile(temp) as a:
        actual={}
        for entry in a.infolist():
            if entry.is_dir():continue
            b=a.read(entry)
            actual[entry.filename]=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        if actual!=expected:
            # Honor the complete tracked tree even if export-ignore or export-subst applied.
            with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED) as fixed:
                for name,digest in expected.items():
                    b=a.read(name) if actual.get(name)==digest else subprocess.check_output(['git','-C',str(p),'cat-file','blob',digest])
                    require(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==digest,name)
                    fixed.writestr(name,b)
    if not z.exists():temp.rename(z)
    else:temp.unlink()
    with zipfile.ZipFile(z) as a:require(a.testzip() is None,z)
    return sha(z.read_bytes())

def archive(p,z):
    files=tree(p,True)
    z.parent.mkdir(exist_ok=True,parents=True)
    require(not z.exists(),z)
    temp=z.with_suffix('.partial')
    with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED,strict_timestamps=False) as a:
        for k in sorted(files):a.write(p/k,k)
    with zipfile.ZipFile(temp) as a:
        require({n:sha(a.read(n)) for n in a.namelist()}==files,z)
    temp.rename(z)
    return sha(z.read_bytes())

def deliver(src,dest,writer):
    # Random-access ZIP writes can be inconsistent on streamed drives.
    import time
    dest.parent.mkdir(parents=True,exist_ok=True)
    require(not dest.exists(),dest)
    with TemporaryDirectory() as tmp:
        staged=Path(tmp)/dest.name
        digest=writer(src,staged)
        for attempt in range(3):
            pending=dest.with_suffix('.'+str(attempt)+'.partial')
            require(not pending.exists(),pending)
            try:
                shutil.copyfile(staged,pending)
                require(sha(pending.read_bytes())==digest,'copy checksum '+str(pending))
                pending.rename(dest)
                break
            except (OSError,ValueError):
                if attempt==2:raise
                if pending.exists():pending.unlink()
                time.sleep(1+attempt)
        require(sha(dest.read_bytes())==digest,'final checksum '+str(dest))
        return digest

def repositories(atlas,cache):
    records=read(atlas/'.private/v2/candidate.json')['records']
    grouped={}
    for r in records:
        full=r['repo']
        owner,n=map(safe,full.split('/'))
        require(owner.lower()=='prayer168',full)
        grouped.setdefault(n,[]).append(r)
    cache.mkdir(parents=True,exist_ok=True)
    def fetch(n):
        p=cache/n
        url='https://github.com/prayer168/'+n+'.git'
        if not p.exists():git(cache,'clone','-q','--depth','1',url,n)
        require(git(p,'remote','get-url','origin')==url and not git(p,'status','--porcelain','--ignored'),n+' cache changes')
        head=git(p,'rev-parse','HEAD')
        require(git(p,'ls-remote','origin','HEAD').split()[0]==head,n+' remote changed, refresh inventory and cache')
        tracked=set(git(p,'-c','core.quotePath=false','ls-files').splitlines())
        require(set(tree(p,True))==tracked,n+' tracked files differ')
        require({k for k in tracked if k.split('/')[-1]=='SKILL.md'}=={r['path'] for r in grouped[n]},n+' incomplete inventory')
        for r in grouped[n]:
            require(r['commit']==head and git(p,'rev-parse','HEAD:'+r['path'])==r['git_blob_sha'],n+' stale Atlas')
    with ThreadPoolExecutor(6) as pool:list(pool.map(fetch,grouped))
    return grouped

def packages(groups,cache):
    for n,rs in groups.items():
        for r in rs:
            path=Path(r['path']).parent
            if 'backups' in path.parts or '-old-' in n:continue
            if path.parts and any(x['path']=='SKILL.md' for x in rs):continue
            name=path.name or n
            if n=='science-fair-report-workflow':name='update-shared-drive-document'
            if name=='skill-creator':name='claude-skill-creator'
            yield safe(name),cache/n/path,n

def align(src,dst,repo,apply):
    if dst.name in ('claude-skill-creator','digital-teaching-material-claude','kahoot-import-file-auditor','ai-science-inquiry-writer-deploy-github') and src.name!='alias':
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'alias'
            tree(src)
            shutil.copytree(src,p,ignore=shutil.ignore_patterns('.git'))
            f=p/'SKILL.md'
            f.write_text(re.sub(r'(?m)^name:.*$', 'name: '+dst.name,f.read_text(encoding='utf-8-sig'),count=1),encoding='utf8')
            return align(p,dst,repo,apply)
    new=tree(src)
    if not dst.exists():
        if apply:
            dst.parent.mkdir(parents=True,exist_ok=True)
            with TemporaryDirectory(dir=dst.parent) as tmp:
                staged=Path(tmp)/'package'
                shutil.copytree(src,staged,ignore=shutil.ignore_patterns('.git','__pycache__'))
                require(tree(staged)==new,src)
                staged.rename(dst)
        return '新增'
    old=tree(dst)
    if new==old:return '一致'
    # Only upgrade unmanaged copies from an exact, previously verified tree.
    if repo=='skill-sync-backup' and not (dst/'.git').exists() and (src/'.git').exists():
        history=git(src,'log','-2','--format=%H').splitlines()
        if len(history)>1:
            prev=history[1]
            baseline={}
            for key in git(src,'-c','core.quotePath=false','ls-tree','-r','--name-only',prev).splitlines():
                data=subprocess.check_output(['git','-C',str(src),'show',prev+':'+key])
                baseline[key]=sha(data if b'\0' in data else data.replace(b'\r\n',b'\n'))
            if baseline==old and old.keys()<=new.keys():
                if apply:
                    require(tree(dst)==old,dst)
                    shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git','__pycache__'))
                    require(tree(dst)==new,dst)
                return '舊版比對後更新'
    if repo=='presentation-slides-skill-bear':
        # Preserve a separately updated Impeccable runtime, never mix native binaries.
        sub='upstream/impeccable/'
        version=Path(sub)/'scripts/VERSION'
        if all(k.startswith(sub) for k in old.keys()|new.keys() if old.get(k)!=new.get(k)) and (dst/version).is_file() and (src/version).is_file():
            a,b=[(d/version).read_text(encoding='utf8').strip() for d in (dst,src)]
            if all(re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+',v) for v in (a,b)) and tuple(map(int,a.split('.')))>tuple(map(int,b.split('.'))):
                return f'主套件一致，保留本機 Impeccable {a}（來源 {b}）'
    if repo=='trello-excel-organizer' and all(k in new for k in old):
        text=(dst/'SKILL.md').read_text(encoding='utf-8-sig')
        if ''.join(x for x in text.splitlines(True) if not x.startswith('使用者指定的預設工作路徑'))==(src/'SKILL.md').read_text(encoding='utf-8-sig') and all(old[k]==new[k] for k in old if k!='SKILL.md'):
            if apply:
                for k in new.keys()-old.keys():shutil.copy2(src/k,dst/k)
            return '保留本機路徑'
    if (dst/'.git').exists():
        remote=git(dst,'remote','get-url','origin')
        if (remote=='https://github.com/prayer168/'+repo+'.git' and not git(dst,'status','--porcelain')
                and (src/'.git').exists() and git(dst,'branch','--show-current')==git(src,'branch','--show-current')):
            if apply:
                head=git(src,'rev-parse','HEAD')
                git(dst,'fetch','-q','origin',git(src,'branch','--show-current'))
                require(git(dst,'rev-parse','FETCH_HEAD')==head,dst)
                git(dst,'merge','--ff-only',head)
                require(tree(dst)==new,dst)
            return '快轉'
    return '保留差異'

def root_packages(root):
    if root.exists():
        for p in sorted(root.iterdir()):
            if p.name!='.system' and ((p/'SKILL.md').is_file() or p.name=='synced' and p.is_dir()):
                yield p

def categories(atlas):
    result={}
    for label,path in [('public','src/data/public-catalog.json'),('private','.private/github/private-catalog.json')]:
        catalog=read(atlas/path)
        ids={c['id']:dict(name=c['name'],skills=[]) for c in catalog['categories']}
        require(len(ids)==len(catalog['categories']),label+' duplicate categories')
        for s in catalog['skills']:
            require(s['categoryId'] in ids,s['id'])
            require(all(x['visibility']==label for x in s['sources']),s['id'])
            ids[s['categoryId']]['skills'].append(s['id'])
        result[label]=ids
    return result

def main():
    parser=argparse.ArgumentParser()
    for k in ('atlas','cache','dest'):parser.add_argument('--'+k,type=Path,required=True)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--local',action='append',default=[])
    parser.add_argument('--home',type=Path,default=Path.home())
    a=parser.parse_args()
    roots={k:a.home/f'.{v}/skills' for k,v in [('local','codex'),('claude','claude'),('agents','agents')]}
    out=a.dest/now().strftime('%Y-%m-%d-%H%M%S')
    for i in range(1,1000):
        if not out.exists():break
        out=a.dest/(out.name[:17]+'-'+str(i))
    out.mkdir(parents=True)
    report=out/('skill-backup-report_'+out.name+'.md')
    archives={}; changes=[]; errors=[]; groups={}; status='部分完成';step='開始'
    print(out,flush=True)
    def pack(p,name,kind):
        key=name+'/'+name+'-'+kind+'.zip'
        archives[key]=deliver(p,out/key,repo_archive if kind=='github' else archive)
    try:
        for k,root in roots.items():
            for p in root_packages(root):pack(p,p.name,k+'-before')
        step='同步前備份'
        groups=repositories(a.atlas,a.cache)
        for n in groups:pack(a.cache/n,n,'github')
        step='GitHub 主分支與 Atlas 來源核對'
        tasks=list(packages(groups,a.cache))
        for name in a.local:
            safe(name)
            source=next(root/name for root in roots.values() if (root/name/'SKILL.md').is_file())
            tasks.append((name,source,'local'))
        require(len({x[0].casefold() for x in tasks})==len(tasks),'duplicate installation path')
        for name,src,n in tasks:
            for k,root in roots.items():
                if k=='agents' and not (root/name).exists():continue
                try:
                    result=align(src,root/name,n,a.apply)
                    changes.append([k,name,result,n])
                    if result=='保留差異':errors.append(k+'/'+name+' 保留差異')
                except Exception as ex:errors.append(k+'/'+name+' '+str(ex))
        step='套件核對'
        for k,root in roots.items():
            for p in root_packages(root):pack(p,p.name,k)
        step='安裝版本備份'
        with TemporaryDirectory() as temp:
            t=Path(temp)
            files=('src/data/public-catalog.json','src/data/v2-public.json','.private/github/private-catalog.json','.private/v2/candidate.json','.private/v2/candidate.sha256','.private/sync/deployed.json')
            for path in files:
                f=t/path
                f.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(a.atlas/path,f)
            require(sha((t/files[3]).read_bytes())==(t/files[4]).read_text().strip(),'candidate checksum')
            dep=read(t/files[-1])
            pending=read(a.atlas/'.private/sync/pending.json')
            require(dep.get('deploymentId') and all(dep[x]==pending[x] for x in ['fingerprint','applicationFingerprint']),'Atlas not confirmed')
            require(read(t/files[3])['records']==[r for g in groups.values() for r in g] or sorted(read(t/files[3])['records'],key=lambda r:r['id'])==sorted([r for g in groups.values() for r in g],key=lambda r:r['id']),'Atlas changed')
            save(t/'categories.json',categories(t))
            pack(t,'skill-atlas','atlas')
        step='全部 ZIP 逐檔解壓雜湊核對'
        if not errors:status='已完成'
    except Exception as ex:
        errors.append(str(ex))
        raise
    finally:
        save(out/'manifest.json',dict(archives=archives,changes=changes,errors=errors,github={n:[(r['path'],r['commit']) for r in g] for n,g in groups.items()}))
        lines=['# 技能備份整體報告',f'報告資料夾：{out}',f'報告檔名：{report.name}',f'完成時間：{now().isoformat()}', '備份模式：'+('跨平台同步備份' if a.apply else '比對備份'),f'本機執行狀態：{status}','雲端狀態另見 Google Drive 雲端校驗結果。',f'最後完成步驟：{step}',f'已核對 {len(archives)} 份 ZIP。SHA-256 與各來源路徑見 manifest.json。','僅供私人還原。不要公開此資料夾。']
        for k,title in [('local','本地 Codex'),('claude','Claude Code'),('agents','共用技能'),('github','GitHub'),('atlas','Skill Atlas'),('before','同步前')]:
            items=[s for s in archives if s.endswith('-'+k+'.zip')]
            lines+=['## '+title+'（'+str(len(items))+'）']
            for s in items:
                n=s.split('/')[0]
                lines.append('- ['+n+']('+s+') '+(groups[n][0]['commit'] if k=='github' else ''))
            if not items:lines.append('無')
        lines+=['## 同步紀錄']+['- '+' / '.join(c) for c in changes]+['## 問題']+(errors or ['無'])
        report.write_text('\n\n'.join(lines),encoding='utf8')
        print(status,step,len(archives),errors[:10])
    print('下一步請依 references/drive-verification.md 驗證 Google Drive 雲端副本。')
    if errors:sys.exit(2)
if __name__=='__main__':main()
