"""Stream only small, explicitly selected acquisition manifests to the laptop."""
import io
import json
from pathlib import Path
import sys
import tarfile

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
FILES=['dataset_registry.json','verified_file_manifest.jsonl','live_status.json',
       'priority_download_plan.json','legacy_download_plan.json','legacy_zip_plan.json',
       'technical_extension_plan.json','technical_snapshot_extension_plan.json','technical_c_zip_plan.json',
       'wx_usenet_extension_plan.json','wx_usenet_crc_summary.json','cypherpunks_retry_plan.json',
       'hacker_news_2011_2014/coverage_summary.json','reddit_2011_2014/schema_sample_audit.json',
       'bitcointalk_2013_2014/summary.json','gmane_pre2009/summary.json',
       'cryptography_mbox/summary.json','cypherpunks_zenodo/coverage_audit.json',
       'u9_public_usenet/summary.json','u9_python_mirror/summary.json',
       'stackoverflow_normalized/users_summary.json','stackoverflow_normalized/comments_summary.json',
       'stackoverflow_normalized/posts_summary.json',
       'commoncrawl_offline/captures_2008_2009/plan_summary.json',
       'commoncrawl_offline/captures_all_2008_2012/plan_summary.json']


def add_json(tar,name,data):
    body=json.dumps(data,indent=2).encode();info=tarfile.TarInfo(name);info.size=len(body);info.mode=0o644
    tar.addfile(info,io.BytesIO(body))


def main():
    with tarfile.open(fileobj=sys.stdout.buffer,mode='w|') as tar:
        for name in FILES:
            path=BASE/name
            if path.exists():tar.add(path,arcname=name,recursive=False)
        for name in ['commoncrawl_offline/plan.json','commoncrawl_offline/captures_2008_2009/summary.json',
                     'commoncrawl_offline/captures_all_2008_2012/summary.json']:
            path=BASE/name
            if path.exists():
                d=json.loads(path.read_text());d.pop('jobs',None);d.pop('failures',None);add_json(tar,name,d)


if __name__=='__main__':main()
