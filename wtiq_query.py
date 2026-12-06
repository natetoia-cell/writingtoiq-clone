import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
URL = 'https://www.writingtoiq.com/background_process'
HEADERS = {'User-Agent': 'Mozilla/5.0'}
DELAY_SECONDS = 2

def estimate(text: str) -> dict:
    url = URL + '?' + urllib.parse.urlencode({'textsample': text})
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        result = json.load(r).get('result', '')
    m = re.match('Estimated IQ:\\s*(\\d+)\\s*\\(([^)]+)\\)', result)
    return {'iq': int(m.group(1)) if m else None, 'label': m.group(2) if m else None, 'raw': result}

def main(argv):
    csv_path = None
    if len(argv) >= 2 and argv[0] == '--csv':
        csv_path, argv = (argv[1], argv[2:])
    if not argv:
        print('usage: python %s <text|file>' % sys.argv[0])
        return 1
    inputs = []
    for arg in argv:
        p = Path(arg)
        if p.is_file():
            inputs.append((p.name, p.read_text(encoding='utf-8')))
        else:
            inputs.append(('<arg>', arg))
    rows = []
    for i, (name, text) in enumerate(inputs):
        if i:
            time.sleep(DELAY_SECONDS)
        try:
            res = estimate(text)
        except Exception as e:
            res = {'iq': None, 'label': None, 'raw': f'ERROR: {e}'}
        words = len(text.split())
        print(f"{name}\t{words} words\t{res['raw']}")
        rows.append({'source': name, 'words': words, **res})
    if csv_path:
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=['source', 'words', 'iq', 'label', 'raw'])
            w.writeheader()
            w.writerows(rows)
        print(f'Saved {len(rows)} rows to {csv_path}')
    return 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
