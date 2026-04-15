import pandas as pd

def check_corrections():
    df = pd.read_excel('corrections_sheet.xlsx')
    print(f"Shape: {df.shape}")
    print(f"Columns: {df.columns.tolist()}")
    
    print("\nFirst 10 rows with all data:")
    for i in range(10):
        print(f"\nRow {i}:")
        for col in df.columns:
            value = df.iloc[i][col]
            if pd.notna(value):
                print(f"  {col}: {value}")
    
    # Look for any rows that might have correction notes
    print("\nLooking for correction notes...")
    for i in range(min(20, len(df))):
        for col in df.columns:
            value = str(df.iloc[i][col])
            if any(keyword in value.lower() for keyword in ['mistake', 'error', 'wrong', 'incorrect', 'should be', 'actually']):
                print(f"\nPotential correction found in row {i}, column {col}:")
                print(f"  {value}")

if __name__ == "__main__":
    check_corrections()
