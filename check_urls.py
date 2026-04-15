import json
data = json.load(open('sample_data_100.json'))
urls_found = []
for i, item in enumerate(data['data']):
    url = item.get('URL', '')
    if url:
        urls_found.append((i+1, item.get('Hotels', ''), url))

print(f"Found {len(urls_found)} URLs in 100 rows")
if urls_found:
    for row, hotel, url in urls_found[:10]:  # Show first 10
        print(f"Row {row}: {hotel} -> {url}")
