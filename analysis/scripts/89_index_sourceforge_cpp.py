"""Build the C/C++ project union with row-level historical date evidence."""
import bz2
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'corpus/population/sourceforge_pre2009'
OUT = ROOT / 'analysis/results/sourceforge_pre2009'

def main():
    projects = defaultdict(lambda: {'languages': set(), 'observations': [], 'pre2009_language_evidence': False})
    files = sorted(BASE.rglob('*ProgLang*.txt.bz2'))
    rows = 0
    for path in files:
        with bz2.open(path, 'rt', errors='replace') as stream:
            reader = csv.DictReader((line for line in stream if line.strip() and not line.startswith('#')), delimiter='\t')
            for row in reader:
                language = row.get('description', '').strip()
                if language not in ('C', 'C++'):
                    continue
                name = row.get('proj_unixname', '').strip()
                if not name:
                    continue
                observed = row.get('date_collected', '')
                project = projects[name]
                project['languages'].add(language)
                project['observations'].append({'language': language, 'date_collected': observed,
                                                'source': str(path.relative_to(ROOT))})
                if observed and observed[:10] < '2009-01-01':
                    project['pre2009_language_evidence'] = True
                rows += 1
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'c_cpp_projects.jsonl').open('w') as output:
        for name, row in sorted(projects.items()):
            row['languages'] = sorted(row['languages'])
            output.write(json.dumps({'project': name, **row}, sort_keys=True)+'\n')
    summary = {'language_files': len(files), 'language_observations': rows, 'projects': len(projects),
               'projects_with_pre2009_language_evidence': sum(p['pre2009_language_evidence'] for p in projects.values()),
               'note': 'Project inventory only. Source releases/commits require independent pre-2009 dating. December labels may contain January 2009 observations.'}
    (OUT / 'summary89.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))

if __name__ == '__main__':
    main()
