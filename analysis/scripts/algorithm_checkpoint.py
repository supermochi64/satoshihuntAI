"""Publish a dataset manifest from verified receipts, without bulk rereads."""
import hashlib
import json
from pathlib import Path
import time

from algorithm_status import BASE,PLANS,main as refresh_status


def main():
    refresh_status();status=json.loads((BASE/'live_status.json').read_text());files={}
    for label,name in PLANS.items():
        path=BASE/name
        if not path.exists():continue
        for row in json.loads(path.read_text())['files']:
            receipt=BASE/(row['path']+'.receipt.json')
            if not receipt.exists():continue
            r=json.loads(receipt.read_text())
            if r.get('status')!='verified':continue
            files[row['path']]=dict(collection=label,relative_path=row['path'],source_url=row['url'],
                bytes=r['size'],publisher_hashes=row.get('hashes',{}),observed_hashes=r.get('observed_hashes',{}),
                receipt_path=str(receipt.relative_to(BASE)),verified_utc=r.get('verified_utc'),
                source_revision=row.get('revision') or row.get('source_revision'))
    path=BASE/'verified_file_manifest.jsonl'
    with path.open('w') as f:
        for r in sorted(files.values(),key=lambda r:r['relative_path']):f.write(json.dumps(r)+'\n')
    scripts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('algorithm_*.py')}
    registry=dict(generated_utc=status['generated_utc'],bulk_root=str(BASE),
        raw_file_manifest=path.name,raw_file_manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        publisher_hash_verified_files=len(files),publisher_hash_verified_bytes=sum(r['bytes'] for r in files.values()),
        datasets=[
          dict(name='Reddit comments 2011–2014',path='reddit_2011_2014/RC_YYYY-MM.zst',format='Zstandard JSONL',
               fields=['id','author','body','created_utc'],use='Later cross-genre controls',source='https://huggingface.co/datasets/Avni2110/pushshift-reddit',
               verification='All 48 compressed files match publisher SHA256; first 1,000 records/month schema/date audited, not fully counted.',
               reader='zstd -dc --long=31 FILE',limits='Exclude deleted/removed authors and bodies; matching handles need independent verification.'),
          dict(name='Hacker News 2011–2014',path='hacker_news_2011_2014/*.parquet',format='Parquet',
               fields=['id','by','time','text','title','type','deleted','dead'],use='Later cross-genre controls',source='https://huggingface.co/datasets/open-index/hacker-news',
               verification='48 publisher SHA256 matches; all 6,750,924 records date-audited.',
               reader='pyarrow.parquet; time is timestamp[ms, UTC]',limits='Text may contain HTML, quotes and code; do not treat raw word totals as eligible prose.'),
          dict(name='Stack Overflow',path='stackoverflow/stackoverflow.com-{Users,Comments,Posts}.7z',format='7z XML',
               use='QA genre and candidate public handle links',source='https://archive.org/details/stackexchange',
               reader='7z x -so FILE | streaming XML parser',derivatives='stackoverflow_normalized/',
               limits='Keep stable user IDs. Display names are current-dump labels, not historical identity proof. Post bodies can have later/community edits; retain last-edit/editor/ownership/license metadata. Quote/code removal required.'),
          dict(name='BitcoinTalk 2013–2014',path='bitcointalk_2013_2014/posts_YYYY.jsonl.gz',format='gzip JSONL',
               use='Forum controls',fields=['author_handle','author_id','datetime_source','thread_id','title','text'],
               source='../bitcointalk_bulk/BitcoinTalkThreads.tar.gz',limits='2,761,141 observed posts in publisher scrape; quotes/whitespace may be normalized. Not a complete forum database.'),
          dict(name='Requested Usenet families and technical extensions',plans=[v for k,v in PLANS.items() if k not in ('priority','cypherpunks')],
               format='mbox.gz / mbox.zip',use='Pre-Bitcoin technical writing and code',reader='gzip -dc FILE or unzip -p FILE *.mbox',
               limits='Every listed matching snapshot acquired. Overlapping snapshots and crossposts require Message-ID/body deduplication. Retention gaps remain.'),
          dict(name='Gmane toolchain, P2P and digital-gold lists',path='gmane_pre2009/',format='gzip JSONL chunks with raw RFC822 base64 and decoded text',
               use='Pre-2009 technical output',summary='gmane_pre2009/summary.json',
               limits='447,164 selected retained IDs: 413,576 newly preserved, 33,588 held references. Overview selection includes undated rows; validate dates before pre-2008 use. Retention is not full list history.'),
          dict(name='Metzdowd cryptography',path='cryptography_mbox/',format='monthly .txt.gz',source='https://www.metzdowd.com/pipermail/cryptography/',
               use='Pre-2009 crypto discussions',limits='95 linked monthly objects, including anomalous 1970 bucket; inspect message dates.'),
          dict(name='Cypherpunks merged public archive',path='cypherpunks_zenodo/',format='CSV',source='https://zenodo.org/records/7924881',
               use='Historical crypto discussions',limits='Overlapping variants: 256,795 raw-date rows and 251,799 normalized-date rows. Normalized file has 12,660 duplicate Message-ID rows. Preserve alternatives, do not sum as unique messages. Raw dates include malformed/implausible years.'),
          dict(name='Developer and digital-gold archived pages',path='commoncrawl_offline/',format='Selected compressed ARC records in indexed binary packs',
               source='https://commoncrawl.org/get-started',use='Public CodeProject/CodeGuru/GameDev/SourceForge/TalkGold article/thread captures',
               limits='339,380 captures selected, 4,882 captured before Nov 2008; selection is not acquired payload count. Read live capture summaries/ledgers. HTTP503 SlowDown respected. Capture date is not post date; profiles excluded.'),
          dict(name='U9 technical corpus',path='u9_python_mirror/combined_strict_pre2008_11_docs.jsonl',format='JSONL',
               use='Possible later calibrated retest only',limits='313 posts, 24,707 pre-Nov-2008 words; below 30k goal. Address/IP-redacted; uncertain handle matches separate. No new identity inference or stylometry verdict.')],
        scripts_sha256=scripts,model_changed=False,
        limitations=['Same handle is an unverified candidate link, not a supervised identity label.',
          'No model ingestion/training by this acquisition workstream. Split authors across evaluation sets and deduplicate quotations/mirrors before training.',
          'Pre-Nov-2008 evidence requires actual publication dates; later text is for controls and may quote or imitate Bitcoin.',
          'Public availability does not establish a redistribution license; retain publisher metadata and content licenses.',
          'No complete public database found for the developer forums; access-controlled ArchiveBot payloads remain unavailable.'])
    (BASE/'dataset_registry.json').write_text(json.dumps(registry,indent=2))
    print(json.dumps(dict(state='checkpoint_written',files=len(files),bytes=registry['publisher_hash_verified_bytes'])),flush=True)


if __name__=='__main__':main()
