"""Summarize explicit acquisition plans without reading bulk message bodies."""
import json
from pathlib import Path
import time

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
PLANS={'priority':'priority_download_plan.json','requested_usenet_snapshots':'legacy_download_plan.json',
       'independent_usenet_histories':'legacy_zip_plan.json','technical_zip_extension':'technical_extension_plan.json',
       'technical_snapshot_extension':'technical_snapshot_extension_plan.json','c_history':'technical_c_zip_plan.json',
       'cypherpunks':'cypherpunks_retry_plan.json','wx_usenet':'wx_usenet_extension_plan.json'}


def main():
    result=dict(generated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),plans={},completed_exports={},jobs={})
    seen={}
    for name,filename in PLANS.items():
        path=BASE/filename
        if not path.exists():continue
        rows=json.loads(path.read_text())['files'];verified=[];remaining=[]
        for row in rows:
            receipt=BASE/(row['path']+'.receipt.json')
            if receipt.exists():
                r=json.loads(receipt.read_text())
                if r.get('status')=='verified':verified.append(r);seen[row['path']]=r;continue
            remaining.append(row['path'])
        result['plans'][name]=dict(planned=len(rows),verified=len(verified),verified_bytes=sum(r['size'] for r in verified),remaining=remaining)
    for name,filename in {'hn':'hacker_news_2011_2014/coverage_summary.json',
        'forum_extension':'bitcointalk_2013_2014/summary.json','cryptography':'cryptography_mbox/summary.json',
        'u9':'u9_public_usenet/summary.json','mailing_lists':'gmane_pre2009/summary.json',
        'u9_python_mirror':'u9_python_mirror/summary.json',
        'reddit_sample_audit':'reddit_2011_2014/schema_sample_audit.json',
        'cypherpunks_audit':'cypherpunks_zenodo/coverage_audit.json',
        'stack_users':'stackoverflow_normalized/users_summary.json',
        'stack_comments':'stackoverflow_normalized/comments_summary.json',
        'stack_posts':'stackoverflow_normalized/posts_summary.json',
        'historical_pages':'commoncrawl_offline/captures_2008_2009/summary.json',
        'historical_pages_paced':'commoncrawl_offline/captures_all_2008_2012/summary.json'}.items():
        path=BASE/filename
        if path.exists():
            data=json.loads(path.read_text());data.pop('processed_archive_urls',None)
            if name=='cryptography':data.pop('results',None)
            if name.startswith('historical_pages'):data.pop('failures',None)
            result['completed_exports'][name]=data
    for name in ['priority_resume','legacy_zip_resume','technical_extension','technical_snapshot_extension','technical_c_zip',
                 'cypherpunks_resume','monthly_mail','gmane_retry','u9_delta','hn_audit','commoncrawl_early_resume',
                 'commoncrawl_offline_resume','stack_users_ram','stack_comments','stack_posts']:
        path=BASE/(name+'.exit');result['jobs'][name]=path.read_text().strip() if path.exists() else 'running_or_not_started'
    for name in ['commoncrawl_paced','u9_python_mirror','reddit_audit_fixed','cypherpunks_audit','wx_usenet_extension']:
        path=BASE/(name+'.exit');result['jobs'][name]=path.read_text().strip() if path.exists() else 'running_or_not_started'
    result['verified_raw_files']=len(seen);result['verified_raw_bytes']=sum(r['size'] for r in seen.values())
    result['known_source_limits']=['ArchiveBot CodeProject/GameDev payload/index resources returned 401; not bypassed.',
                                 'Boost official HyperKitty export explicitly disabled; independently public Gmane used.',
                                 'Common Crawl HTTP 503 SlowDown persisted after cooldown and reduced-rate retry; collection stopped, 933 captures verified.',
                                 'Usenet/list retention and website capture coverage do not establish literal full histories.',
                                 'Matching handles are unverified candidate links, not supervised identity ground truth.']
    temp=BASE/'live_status.json.tmp';temp.write_text(json.dumps(result,indent=2));temp.replace(BASE/'live_status.json')
    print(json.dumps(dict(verified_raw_files=result['verified_raw_files'],verified_raw_bytes=result['verified_raw_bytes'],
                         plans={k:{a:b for a,b in v.items() if a!='remaining'} for k,v in result['plans'].items()},jobs=result['jobs'])),flush=True)


if __name__=='__main__':main()
