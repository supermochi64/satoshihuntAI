"""Coverage audits without printing public authors' contact fields or text."""
import collections
import csv
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
import hashlib
import io
import json
from pathlib import Path
import sys
import subprocess

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')


def reddit():
    rows=[]
    for path in sorted((BASE/'reddit_2011_2014').glob('RC_*.zst')):
        receipt=json.loads(path.with_name(path.name+'.receipt.json').read_text())
        if receipt['status']!='verified':raise RuntimeError('Unverified raw archive')
        dates=[];fields=set();authors=deleted=0
        with subprocess.Popen(['zstd','-dc','--long=31',str(path)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
            try:
                with io.TextIOWrapper(proc.stdout,encoding='utf8') as f:
                    for i,line in enumerate(f):
                        r=json.loads(line);fields.update(r)
                        if r.get('author') not in (None,'','[deleted]','[removed]'):authors+=1
                        if r.get('body') in ('[deleted]','[removed]'):deleted+=1
                        value=r.get('created_utc')
                        if value is not None:dates.append(datetime.fromtimestamp(float(value),timezone.utc).isoformat())
                        if i==999:break
            finally:
                if proc.poll() is None:proc.terminate()
                proc.wait()
        month=path.stem.removeprefix('RC_')
        rows.append(dict(month=month,sampled_records=i+1,first_sample_date=min(dates) if dates else None,
                         last_sample_date=max(dates) if dates else None,off_month_sample_records=sum(x[:7]!=month for x in dates),
                         sample_rows_with_author=authors,sample_deleted_removed_bodies=deleted,fields=sorted(fields)))
        print(json.dumps({k:v for k,v in rows[-1].items() if k!='fields'}),flush=True)
    result=dict(state='complete_sample_audit',files=len(rows),sampled_records=sum(r['sampled_records'] for r in rows),
                off_month_sample_records=sum(r['off_month_sample_records'] for r in rows),months=rows,
                limits='First 1,000 JSON records per monthly archive only. Full files independently match publisher SHA256; this is not a full JSON/CRC/count audit. Deleted authors and bodies must be excluded from author linkage.')
    (BASE/'reddit_2011_2014/schema_sample_audit.json').write_text(json.dumps(result,indent=2))


def cypherpunks():
    csv.field_size_limit(256*1024**2)
    summaries=[]
    for path in sorted((BASE/'cypherpunks_zenodo').glob('*.csv')):
        counts=collections.Counter();years=collections.Counter();ids=set();dups=0;first=last=None;fields=None
        with path.open(encoding='utf8',errors='replace',newline='') as f:
            reader=csv.DictReader(f);fields=reader.fieldnames
            for r in reader:
                counts['rows']+=1
                rawdate=r.get('parsed_dates_uct') or r.get('parsed_dates') or r.get('Date') or ''
                try:
                    try:dt=datetime.fromisoformat(rawdate.replace('Z','+00:00'))
                    except ValueError:dt=parsedate_to_datetime(rawdate)
                    if dt.tzinfo:dt=dt.astimezone(timezone.utc)
                    stamp=dt.isoformat();years[str(dt.year)]+=1
                    first=min(first,stamp) if first else stamp;last=max(last,stamp) if last else stamp
                    counts['pre_nov2008']+=stamp[:10]<'2008-11-01'
                except (ValueError,TypeError,OverflowError):counts['unparsed_dates']+=1
                if not r.get('Body'):counts['empty_bodies']+=1
                mid=r.get('Message-ID') or ''
                if mid:
                    key=hashlib.sha256(mid.strip().encode()).digest();dups+=key in ids;ids.add(key)
        summary=dict(file=path.name,fields=fields,**dict(counts),first=first,last=last,years=dict(sorted(years.items())),
                     distinct_nonempty_message_ids=len(ids),duplicate_message_id_rows=dups)
        summaries.append(summary);print(json.dumps(summary),flush=True)
    (BASE/'cypherpunks_zenodo/coverage_audit.json').write_text(json.dumps(dict(state='complete',variants=summaries,
        limits='CSV variants overlap and must not be concatenated as independent messages. Dates are archive metadata, sometimes malformed or implausible; they do not guarantee publication chronology. No contact fields exported by this audit.'),indent=2))


if __name__=='__main__':{'reddit':reddit,'cypherpunks':cypherpunks}[sys.argv[1]]()
