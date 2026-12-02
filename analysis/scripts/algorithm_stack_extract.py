"""Stream public Stack Overflow XML into minimal author labels and 2008–2014 text."""
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tempfile
import shutil
import xml.etree.ElementTree as ET

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')


def main(kind):
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    source=BASE/'stackoverflow'/f'stackoverflow.com-{kind}.7z'
    receipt=source.with_name(source.name+'.receipt.json')
    if not receipt.exists() or json.loads(receipt.read_text())['status']!='verified':raise RuntimeError('Verify source archive first')
    original_source=source
    out=BASE/'stackoverflow_normalized';out.mkdir(exist_ok=True)
    summary_path=out/f'{kind.lower()}_summary.json'
    if summary_path.exists():raise RuntimeError('Completed export already exists')
    stage=None
    if os.environ.get('ALGO_STAGE_SHM')=='1':
        if shutil.disk_usage('/dev/shm').free<source.stat().st_size+2*1024**3:raise RuntimeError('Insufficient shared-memory reserve')
        stage=tempfile.TemporaryDirectory(prefix='satoshi_stack_stage_',dir='/dev/shm')
        staged=Path(stage.name)/source.name;shutil.copyfile(source,staged);source=staged
    path=out/(kind.lower()+('_labels.tsv.gz' if kind=='Users' else '_2008_2014.jsonl.gz'))
    temporary=path.with_name(path.name+'.part');rows=kept=0;earliest=latest=None;started=time.monotonic()
    with subprocess.Popen(['7z','x','-so',str(source)],stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc, gzip.open(temporary,'wt',encoding='utf8',compresslevel=3) as f:
        writer=None
        if kind=='Users':
            writer=csv.writer(f,delimiter='\t');writer.writerow(['user_id','display_name','account_id','created_at'])
        parser=ET.iterparse(proc.stdout,events=('start','end'));_,root=next(parser)
        for event,element in parser:
            if event!='end' or element.tag!='row':continue
            rows+=1;r=element.attrib;date=r.get('CreationDate','')
            if kind=='Users':
                writer.writerow([r.get('Id',''),r.get('DisplayName',''),r.get('AccountId',''),date]);kept+=1
            elif date and '2008-01-01'<=date<'2015-01-01':
                record=dict(source='stackoverflow public data dump',genre='qa_post' if kind=='Posts' else 'qa_comment',
                            id=r.get('Id'),datetime_utc=date,user_id=r.get('OwnerUserId') if kind=='Posts' else r.get('UserId'),
                            text=r.get('Body','') if kind=='Posts' else r.get('Text',''),
                            text_format='HTML as supplied by public XML; quotes/code not removed')
                if kind=='Posts':
                    record.update(post_type=r.get('PostTypeId'),parent_id=r.get('ParentId'),title=r.get('Title'),
                                  last_edit_date=r.get('LastEditDate'),last_editor_user_id=r.get('LastEditorUserId'),
                                  community_owned_date=r.get('CommunityOwnedDate'),content_license=r.get('ContentLicense'),
                                  tags=r.get('Tags'),source_url='https://stackoverflow.com/'+('a/' if r.get('PostTypeId')=='2' else 'q/')+r.get('Id',''))
                else:record.update(post_id=r.get('PostId'),source_url='https://stackoverflow.com/posts/'+r.get('PostId','')+'#comment'+r.get('Id','')+'_'+r.get('PostId',''))
                f.write(json.dumps(record,ensure_ascii=False)+'\n');kept+=1
                earliest=date if earliest is None else min(earliest,date);latest=date if latest is None else max(latest,date)
            element.clear()
            if rows%5000==0:root.clear()
            if rows%1000000==0:print(json.dumps(dict(kind=kind,scanned=rows,kept=kept)),flush=True)
        stderr=proc.stderr.read().decode('utf8','replace');rc=proc.wait()
        if rc:raise RuntimeError('7z failed: '+stderr[-800:])
    temporary.replace(path)
    summary=dict(state='complete',kind=kind,source=str(original_source),source_rows=rows,exported_rows=kept,
                 path=str(path),bytes=path.stat().st_size,first=earliest,last=latest,elapsed_seconds=round(time.monotonic()-started),
                 limits='User table export contains public IDs/display names only, no locations, biographies, contact fields or email hashes. Text retains HTML/code/quotes; preprocess before stylometry. Matching names are unverified candidate links.')
    summary_path.write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
    if stage:stage.cleanup()


if __name__=='__main__':main(sys.argv[1])
