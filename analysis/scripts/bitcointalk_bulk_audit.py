"""Stream a verified public thread archive; export 2009–2012 posts and coverage."""
import collections
import csv
import gzip
import json
import os
from pathlib import Path
import tarfile
import time

BASE = Path('/mnt/usb/satoshis_data/bitcointalk_bulk')


def save(name, obj):
    p = BASE / name
    temp = p.with_name(p.name + '.tmp')
    temp.write_text(json.dumps(obj, indent=2))
    temp.replace(p)


def main():
    if not os.path.ismount('/mnt/usb'):
        raise RuntimeError('USB disk is unmounted')
    if json.loads((BASE / 'download_status.json').read_text())['state'] != 'verified':
        raise RuntimeError('Download must be checksum-verified first')
    if (BASE / 'coverage_summary.json').exists():
        raise RuntimeError('Completed audit already exists; refusing to overwrite')
    counts = collections.Counter()
    years = collections.Counter()
    months = collections.Counter()
    early_authors = {str(y): set() for y in range(2009, 2013)}
    thread_ids = set()
    bounds = [None, None]
    declared_sum = 0
    declared_mismatches = 0
    started = time.monotonic()
    outdir = BASE / 'early_posts'
    outdir.mkdir(exist_ok=True)
    paths = {str(y): outdir / f'posts_{y}.jsonl.gz' for y in range(2009, 2013)}
    if any(p.exists() for p in paths.values()):
        raise RuntimeError('Existing year exports found; preserving them')
    outputs = {y: gzip.open(p.with_name(p.name + '.part'), 'wt', encoding='utf-8', compresslevel=3)
               for y, p in paths.items()}
    try:
        with tarfile.open(BASE / 'BitcoinTalkThreads.tar.gz', mode='r|gz') as archive:
            for member in archive:
                counts['tar_members'] += 1
                if not member.isfile() or not member.name.endswith('.json'):
                    continue
                if member.size > 256 * 1024**2:
                    counts['oversized_members_skipped'] += 1
                    continue
                try:
                    data = json.load(archive.extractfile(member))
                except (ValueError, UnicodeError):
                    counts['invalid_json_members'] += 1
                    continue
                counts['thread_records'] += 1
                thread = str(data.get('thread_number', Path(member.name).stem))
                if thread in thread_ids:
                    counts['duplicate_thread_records'] += 1
                thread_ids.add(thread)
                actual = 0
                for key, post in data.items():
                    if not isinstance(post, dict) or 'message' not in post:
                        continue
                    counts['post_records'] += 1
                    actual += 1
                    date = str(post.get('date', ''))
                    # Source uses YYYY-MM-DD HH:MM:SS; retain its clock without assuming UTC.
                    if len(date) < 19 or date[4:5] != '-' or date[7:8] != '-' or not date[:4].isdigit():
                        counts['undated_posts'] += 1
                        continue
                    year, month = date[:4], date[:7]
                    years[year] += 1
                    months[month] += 1
                    if bounds[0] is None or date < bounds[0]: bounds[0] = date
                    if bounds[1] is None or date > bounds[1]: bounds[1] = date
                    if year in outputs:
                        author = str(post.get('poster_id', ''))
                        if author: early_authors[year].add(author)
                        record = dict(source='figshare:26305093.v1:48130462',
                                      archive_member=member.name, thread_id=thread,
                                      source_position=str(key), author_handle=post.get('poster'),
                                      author_id=post.get('poster_id'), datetime_source=date,
                                      title=data.get('title'), text=post['message'],
                                      source_url=data.get('thread_url'),
                                      text_format='as supplied by dataset; publisher preprocessing may alter quotes and whitespace')
                        outputs[year].write(json.dumps(record, ensure_ascii=False) + '\n')
                        counts['early_post_records'] += 1
                declared = data.get('num_messages', data.get('number_messages'))
                if isinstance(declared, int):
                    declared_sum += declared
                    declared_mismatches += declared != actual
                if counts['thread_records'] % 20000 == 0:
                    status = dict(state='auditing', counts=dict(counts), years=dict(sorted(years.items())),
                                  elapsed_seconds=round(time.monotonic()-started))
                    save('audit_status.json', status)
                    print(json.dumps(status), flush=True)
    finally:
        for f in outputs.values(): f.close()
    for p in paths.values(): p.with_name(p.name + '.part').replace(p)
    summary = dict(state='complete', counts=dict(counts), unique_thread_ids=len(thread_ids),
                   yearly_posts=dict(sorted(years.items())), monthly_posts=dict(sorted(months.items())),
                   earliest_source_date=bounds[0], latest_source_date=bounds[1],
                   early_distinct_author_ids={y: len(v) for y,v in early_authors.items()},
                   declared_message_sum=declared_sum, declared_count_mismatches=declared_mismatches,
                   elapsed_seconds=round(time.monotonic()-started),
                   early_exports={y: dict(path=str(p), compressed_bytes=p.stat().st_size)
                                  for y,p in paths.items()},
                   limits=['Date clock preserved as supplied; timezone not independently established.',
                           'Dataset is a public scrape, not the original forum database or a completeness guarantee.',
                           'Thread positions are source keys, not verified forum message IDs.',
                           'Text preserved as supplied by publisher; public scraper removes quote blocks and uses Selenium visible text, but exact dataset pipeline version is unverified.',
                           'Counts are source records; duplicate-thread count is reported separately.'])
    save('coverage_summary.json', summary)
    save('audit_status.json', summary)
    with (BASE / 'yearly_coverage.csv').open('w', newline='') as f:
        w = csv.writer(f); w.writerow(['year','post_records'])
        w.writerows(sorted(years.items()))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
