"""Catalog every public archived snapshot of the requested Usenet group families."""
import concurrent.futures
import json
import os
from pathlib import Path
import re
import urllib.parse
import urllib.request

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
ITEMS=['usenet-microsoft.public','usenet-comp.lang','usenet-comp.os','usenet-sci.crypt','usenet-alt.cypherpunks']
PATTERN=re.compile(r'^(?:microsoft\.public\.vc(?:\.|$)|comp\.os\.ms-windows\.programmer(?:\.|$)|comp\.lang\.c\+\+(?:\.|$)|sci\.crypt(?:\.|$)|alt\.cypherpunks(?:\.|$))')


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    held=json.loads((BASE/'laptop_existing_usenet.json').read_text())
    held_by_name={r['name']:r for r in held}
    def get(item):
        url='https://archive.org/metadata/'+item
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'satoshi-research/1.0'}),timeout=90) as r:d=json.load(r)
        (BASE/(item+'.metadata.json')).write_text(json.dumps(d,indent=2))
        rows=[]
        for f in d.get('files',[]):
            name=f['name']
            if not name.endswith('.mbox.gz') or not PATTERN.match(name):continue
            path='usenet/'+item+'/'+name
            existing=held_by_name.get(name)
            if existing and existing['size']==int(f['size']):
                relative=existing['path'].split('/Documents/satoshis/',1)[1]
                path='held_from_laptop/'+relative
            rows.append(dict(kind='usenet',host='archive.org',path=path,
                 url='https://archive.org/download/'+item+'/'+urllib.parse.quote(name),size=int(f['size']),
                 hashes={k:f.get(k) for k in ['md5','sha1']},item=item,original_name=name))
        return rows
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:rows=sum(list(ex.map(get,ITEMS)),[])
    rows.sort(key=lambda r:(r['size'],r['path']))
    plan=dict(files=rows,bytes=sum(r['size'] for r in rows),held_files=sum(r['path'].startswith('held_') for r in rows),
              scope='All listed mbox.gz snapshots of requested group families; not only the largest snapshot. Public archive retention limits still apply.')
    (BASE/'legacy_download_plan.json').write_text(json.dumps(plan,indent=2))
    print(json.dumps({k:v for k,v in plan.items() if k!='files'}),flush=True)


if __name__=='__main__':main()
