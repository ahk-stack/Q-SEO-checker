import pandas as pd

def show_differences():
    df = pd.read_excel('verification_comparison_first_10_20260113_120732.xlsx')
    
    print("SITES WITH DIFFERENCES:")
    print("=" * 50)
    
    for idx, row in df.iterrows():
        if row['Differences'] != 'No differences':
            print(f"\n{idx+1}. {row['Hotel Name']}")
            print(f"   URL: {row['Website URL']}")
            print(f"   Differences: {row['Differences']}")
            print(f"   Sheet Data: {row['Sheet_Data']}")
            print(f"   Verified Data: {row['Notes']}")
    
    print(f"\nSUMMARY:")
    print(f"- Total sites: {len(df)}")
    differences_count = sum(1 for _, row in df.iterrows() if row['Differences'] != 'No differences')
    print(f"- Sites with differences: {differences_count}")
    print(f"- Sites matching: {len(df) - differences_count}")

if __name__ == "__main__":
    show_differences()
