"""Validate all 2011–2014 HN partitions and inventory public author labels."""
import collections
import csv
import gzip
import json
import os
from pathlib import Path
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    out=BASE/'hacker_news_2011_2014';files=sorted(out.glob('*.parquet'))
    if len(files)!=48:raise RuntimeError('All 48 months must be available')
    authors=collections.Counter();words=collections.Counter();results=[]
    for path in files:
        receipt=path.with_name(path.name+'.receipt.json')
        if not receipt.exists() or json.loads(receipt.read_text())['status']!='verified':raise RuntimeError('Unverified input')
        # One small sequential read per month avoids HDD seeks across Parquet columns.
        reader=pq.ParquetFile(pa.BufferReader(path.read_bytes()))
        count=0;off_month=0;minimum=maximum=None;types=collections.Counter()
        for batch in reader.iter_batches(batch_size=32768,columns=['by','time','type','text']):
            labels=batch.column('by').to_pylist();times=batch.column('time').to_pylist();codes=batch.column('type').to_pylist()
            lengths=pc.list_value_length(pc.utf8_split_whitespace(batch.column('text'))).to_pylist()
            for name,stamp,code,nwords in zip(labels,times,codes,lengths):
                count+=1;types[str(code)]+=1
                if stamp is not None:
                    day=stamp.isoformat();minimum=day if minimum is None else min(minimum,day);maximum=day if maximum is None else max(maximum,day)
                    off_month+=day[:7]!=path.stem
                if name and name not in ('[deleted]','deleted'):
                    authors[name]+=1;words[name]+=nwords or 0
        assert count==reader.metadata.num_rows
        row=dict(month=path.stem,records=count,first=minimum,last=maximum,off_month_records=off_month,type_codes=dict(types))
        results.append(row);print(json.dumps(row),flush=True)
    with gzip.open(out/'author_counts.tsv.gz','wt') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['handle','records','raw_whitespace_words'])
        for name in sorted(authors):w.writerow([name,authors[name],words[name]])
    summary=dict(state='complete',months=len(files),records=sum(r['records'] for r in results),
                 distinct_public_author_handles=len(authors),authors_with_5000_raw_words=sum(w>=5000 for w in words.values()),
                 off_month_records=sum(r['off_month_records'] for r in results),monthly=results,
                 limits='Raw whitespace word counts include HTML/code/quotes and are not clean-prose eligibility or authorship scores. Same handles across sites are unverified candidate links.')
    (out/'coverage_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!='monthly'}),flush=True)


if __name__=='__main__':main()
