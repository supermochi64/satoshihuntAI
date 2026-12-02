"""Acquire retained pre-2009 public list articles using four paced NNTP sessions."""
import base64
import concurrent.futures
from datetime import datetime,timezone
import email
from email.utils import parsedate_to_datetime,parseaddr
import gzip
import hashlib
import json
import os
from pathlib import Path
import socket
import time

ROOT=Path(__file__).resolve().parents[2]
BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion/gmane_pre2009')
GROUPS=['gmane.comp.lib.wxwindows.general','gmane.comp.lib.boost.devel',
        'gmane.network.peer-to-peer.p2p-hackers','gmane.comp.finance.e-gold.user',
        'gmane.comp.finance.e-gold.devel','gmane.comp.finance.gold-silver-crypto',
        'gmane.comp.encryption.openssl.user','gmane.comp.encryption.openssl.devel',
        'gmane.comp.gnu.mingw.user','gmane.comp.lib.wxwidgets.devel',
        'gmane.comp.lib.boost.user','gmane.comp.db.berkeley.high-availability.general',
        'gmane.comp.security.cypherpunks']


class NNTP:
    def __init__(self):
        self.s=socket.create_connection(('news.gmane.io',119),timeout=60)
        self.f=self.s.makefile('rwb');self.f.readline()
    def command(self,line):
        self.f.write((line+'\r\n').encode());self.f.flush()
        return self.f.readline().decode('latin1').strip()
    def multiline(self):
        parts=[]
        while True:
            line=self.f.readline()
            if not line:raise ConnectionError('NNTP EOF')
            if line in (b'.\r\n',b'.\n'):return b''.join(parts)
            parts.append(line[1:] if line.startswith(b'..') else line)
    def close(self):
        try:self.command('QUIT')
        finally:self.s.close()


def date(raw):
    try:
        dt=parsedate_to_datetime(raw)
        return dt.astimezone(timezone.utc).isoformat() if dt.tzinfo else dt.isoformat()
    except Exception:return None


def record(group,n,raw):
    msg=email.message_from_bytes(raw);name,addr=parseaddr(str(msg.get('From','')))
    part=next((p for p in msg.walk() if p.get_content_type()=='text/plain'),None)
    text=''
    if part:
        payload=part.get_payload(decode=True)
        if payload is None:payload=str(part.get_payload()).encode('utf8','replace')
        try:text=payload.decode(part.get_content_charset() or 'latin1','replace')
        except (LookupError,TypeError):text=payload.decode('latin1','replace')
    own=[]
    for line in text.splitlines():
        if line.strip() in ('--','-- '):break
        if not line.lstrip().startswith('>'):own.append(line)
    return dict(n=n,group=group,message_id=str(msg.get('Message-ID','')),author_name=name,author_email=addr,
                datetime_utc=date(str(msg.get('Date',''))),datetime_source_raw=str(msg.get('Date','')),
                subject=str(msg.get('Subject','')),text='\n'.join(own).strip(),
                source_url=f'nntp://news.gmane.io/{group}/{n}',raw_article_base64=base64.b64encode(raw).decode(),
                raw_sha256=hashlib.sha256(raw).hexdigest())


def group_run(group):
    out=BASE/group;out.mkdir(parents=True,exist_ok=True)
    if (out/'summary.json').exists():
        old=json.loads((out/'summary.json').read_text())
        if old.get('state')=='complete':return old
    existing=set();sources=[]
    for folder in ['toolchain','gmane2','gmane3']:
        p=ROOT/'corpus/population'/folder/(group+'.jsonl')
        if not p.exists():continue
        sources.append(str(p))
        with p.open(errors='replace') as f:
            for line in f:
                try:r=json.loads(line)
                except ValueError:continue
                if r.get('n') is not None and r.get('text'):existing.add(int(r['n']))
    completed=set();unavailable=set()
    for p in out.glob('chunk_*.jsonl.gz'):
        with gzip.open(p,'rt') as f:
            for line in f:completed.add(json.loads(line)['n'])
    missingfile=out/'unavailable_ids.txt'
    if missingfile.exists():unavailable={int(x) for x in missingfile.read_text().split()}
    client=NNTP()
    try:
        reply=client.command('GROUP '+group).split()
        if not reply or reply[0]!='211':raise RuntimeError('GROUP failed: '+' '.join(reply))
        low,high=int(reply[2]),int(reply[3]);overview=out/'overview_pre2009.jsonl.gz'
        selected=[]
        if overview.exists():
            with gzip.open(overview,'rt') as f:selected=[json.loads(line) for line in f]
        else:
            with gzip.open(overview.with_name(overview.name+'.part'),'wt') as f:
                for start in range(low,high+1,4000):
                    answer=client.command(f'XOVER {start}-{min(high,start+3999)}')
                    if not answer.startswith('224'):raise RuntimeError('XOVER failed: '+answer)
                    for line in client.multiline().splitlines():
                        fields=line.decode('latin1').split('\t')
                        if len(fields)<5:continue
                        stamp=date(fields[3])
                        if stamp and stamp[:4].isdigit() and int(stamp[:4])>=2009:continue
                        r=dict(n=int(fields[0]),date_raw=fields[3],datetime=stamp,message_id=fields[4])
                        f.write(json.dumps(r)+'\n');selected.append(r)
                    time.sleep(.03)
            overview.with_name(overview.name+'.part').replace(overview)
        wanted=[r['n'] for r in selected if r['n'] not in existing|completed|unavailable]
        print(json.dumps(dict(group=group,state='planned',retained_low=low,retained_high=high,
                             selected=len(selected),already_held=len(existing),to_fetch=len(wanted))),flush=True)
        buffer=[];saved=0
        def flush():
            nonlocal buffer,saved
            if not buffer:return
            path=out/f'chunk_{buffer[0]["n"]:09d}_{buffer[-1]["n"]:09d}.jsonl.gz'
            temp=path.with_name(path.name+'.part')
            with gzip.open(temp,'wt',encoding='utf8',compresslevel=3) as f:
                for r in buffer:f.write(json.dumps(r,ensure_ascii=False)+'\n')
            temp.replace(path);saved+=len(buffer);completed.update(r['n'] for r in buffer);buffer=[]
            if saved%2048<128:print(json.dumps(dict(group=group,saved_this_run=saved,remaining=len(wanted)-saved)),flush=True)
        for start in range(0,len(wanted),16):
            batch=wanted[start:start+16]
            client.f.write(''.join(f'ARTICLE {n}\r\n' for n in batch).encode());client.f.flush()
            for n in batch:
                status=client.f.readline().decode('latin1').strip()
                if status.startswith('220'):buffer.append(record(group,n,client.multiline()))
                elif status.startswith(('423','430')):
                    unavailable.add(n)
                    with missingfile.open('a') as f:f.write(str(n)+'\n')
                else:raise RuntimeError('ARTICLE failed: '+status)
            if len(buffer)>=128:flush()
            time.sleep(.05)
        flush()
        selected_ids={r['n'] for r in selected}
        resolved=selected_ids&(existing|completed|unavailable)
        result=dict(group=group,state='complete' if resolved==selected_ids else 'partial',
                    retained_low=low,retained_high=high,selected_pre2009_or_undated=len(selected_ids),
                    already_held_selected=len(selected_ids&existing),new_saved_selected=len(selected_ids&completed),
                    unavailable_selected=len(selected_ids&unavailable),resolved=len(resolved),existing_sources=sources,
                    limits='Complete for selected IDs in current retained overview only; server retention may omit older posts. Reused corpus text and newly preserved raw articles are distinguished.')
        (out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True);return result
    finally:client.close()


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    BASE.mkdir(exist_ok=True);results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs={ex.submit(group_run,g):g for g in GROUPS}
        for fut in concurrent.futures.as_completed(futs):
            try:results.append(fut.result())
            except Exception as exc:
                r=dict(group=futs[fut],state='failed',error=repr(exc));results.append(r);print(json.dumps(r),flush=True)
    (BASE/'summary.json').write_text(json.dumps(dict(groups=results),indent=2))
    if any(r['state']!='complete' for r in results):raise SystemExit(1)


if __name__=='__main__':main()
