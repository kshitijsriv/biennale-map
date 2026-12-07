import re, json, sys
html = open(sys.argv[1], encoding='utf-8').read()
chunks = re.findall(r'self\.__next_f\.push\((\[.*?\])\)</script>', html, re.S)
payload = ''
for c in chunks:
    try:
        arr = json.loads(c)
        if len(arr) > 1 and isinstance(arr[1], str): payload += arr[1]
    except Exception as e:
        print('fail', e, c[:80], file=sys.stderr)
open(sys.argv[2], 'w').write(payload)
print(len(chunks), len(payload))
