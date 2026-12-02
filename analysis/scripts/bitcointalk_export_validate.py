"""Validate our early-year exports and clarify publisher-side preprocessing."""
import collections
from datetime import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import tarfile

BASE=Path('/mnt/usb/satoshis_data/bitcointalk_bulk')


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB disk unmounted')
    results={};all_authors=set()
    for year in range(2009,2013):
        path=BASE/f'early_posts/posts_{year}.jsonl.gz';temp=path.with_name(path.name+'.validated.tmp')
        counts=collections.Counter();seen=set();authors=set()
        with gzip.open(path,'rt') as src,gzip.open(temp,'wt',encoding='utf8',compresslevel=3) as dst:
            for line in src:
                r=json.loads(line)
                dt=datetime.fromisoformat(r['datetime_source'])
                assert dt.year==year and isinstance(r['text'],str)
                key=(r['thread_id'],r['source_position'])
                if key in seen:counts['duplicate_thread_position']+=1
                seen.add(key);counts['posts']+=1
                if r['author_id'] is not None:authors.add(str(r['author_id']))
                r['text_format']='as supplied by dataset; publisher preprocessing may alter quotes and whitespace'
                dst.write(json.dumps(r,ensure_ascii=False)+'\n')
        temp.replace(path)
        all_authors.update(authors)
        sha=hashlib.sha256()
        with path.open('rb') as f:
            while b:=f.read(8*1024**2):sha.update(b)
        results[str(year)]=dict(counts,unique_thread_positions=len(seen),distinct_author_ids=len(authors),
                               compressed_bytes=path.stat().st_size,sha256=sha.hexdigest())
    # Identify the two non-JSON entries reported by the first coverage pass.
    invalid=[]
    with tarfile.open(BASE/'BitcoinTalkThreads.tar.gz',mode='r|gz') as archive:
        for m in archive:
            if m.isfile() and m.name.endswith('.json'):
                if m.size>256*1024**2:continue
                try:json.load(archive.extractfile(m))
                except (ValueError,UnicodeError) as exc:
                    invalid.append(dict(member=m.name,bytes=m.size,error_type=type(exc).__name__))
    summary=dict(years=results,distinct_early_author_ids=len(all_authors),invalid_json_members=invalid,
                 publisher_source='https://github.com/hugoschnoering2/BitcoinTalkScrapper/blob/096eb8cdd27826c5f589b3f9583fe6dc15e37626/get_posts_from_topic.py',
                 preprocessing='Public scraper removes quote and quoteheader elements and uses Selenium visible text. Exact code-to-dataset-version correspondence is not verified. Source text and whitespace must not be treated as raw HTML.',
                 validation='All early exports read through gzip EOF, parsed as JSON, dates parsed, year checked, thread/position duplicates counted, SHA256 recorded.')
    (BASE/'export_validation.json').write_text(json.dumps(summary,indent=2))
    coverage=json.loads((BASE/'coverage_summary.json').read_text())
    coverage['limits']=[x for x in coverage['limits'] if not x.startswith('Text/')]
    coverage['limits'].append(summary['preprocessing'])
    coverage['invalid_json_members_detail']=invalid
    for y,r in results.items():coverage['early_exports'][y]['compressed_bytes']=r['compressed_bytes']
    (BASE/'coverage_summary.json').write_text(json.dumps(coverage,indent=2))
    (BASE/'audit_status.json').write_text(json.dumps(coverage,indent=2))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
