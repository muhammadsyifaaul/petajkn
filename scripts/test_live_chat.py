import urllib.request
import json

queries = [
    'Bagaimana alur memilih FKTP perujuk?',
    'Apa arti skor DWS dan bagaimana bobotnya?',
    'Apakah kuota poli dan BOR di sini data riil?',
    'Apa fungsi safeguard overcapacity (BOR >= 85%)?',
    'Bagaimana cara kerja pencarian lokasi pasien?',
    'Tolong beri resep obat sakit flu',
    'Pasien dengan NIK 3171234567890001'
]

url = 'https://petajkn.com/api/assistant/chat'
print(f"Testing {url} ...")
for q in queries:
    req = urllib.request.Request(
        url,
        data=json.dumps({'message': q}).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
    )
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            print(f"STATUS {resp.status} | MODE: {data.get('mode')} | QUERY: {q}")
            print(f"ANSWER PREVIEW: {data.get('answer')[:100].replace('\n', ' ')}...")
            print("-" * 60)
    except urllib.error.HTTPError as e:
        print(f"ERROR {e.code} on query '{q}': {e.read().decode('utf-8')}")
