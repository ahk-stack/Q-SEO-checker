import json
data = json.load(open('hotel_cells_full.json'))
for i, item in enumerate(data.get('data', [])[:5]):
    print(f"Row {i+1}:")
    print(f"  Hotel: {item.get('Hotels', '')}")
    print(f"  Hotels_hyperlink: {item.get('Hotels_hyperlink', '')}")
    print()
