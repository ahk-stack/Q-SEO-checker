import pandas as pd
from datetime import datetime
import shutil

def create_final_fixed_report():
    """Create the final corrected report with all fixes."""
    
    # Based on our manual verification, here are the correct findings
    corrected_data = [
        {
            'Website URL': 'https://www.369degres.com/',
            'Hotel Name': '369 Degres',
            'FAQ Page URL': '',
            'FAQ Location': 'not_found',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'Not Found',
            'FAQ Questions H2 Tag': 'Not Found',
            'FAQ Title Text': 'No title found',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': 'No FAQ found on website'
        },
        {
            'Website URL': 'https://www.hotelacapulcolloret.com/',
            'Hotel Name': 'Acapulco Lloret De Mar',
            'FAQ Page URL': 'https://www.hotelacapulcolloret.com/ca/faqs',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H1',
            'FAQ Questions H2 Tag': 'H2',
            'FAQ Title Text': 'FAQs',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found'
        },
        {
            'Website URL': 'https://www.aleatulum.com/',
            'Hotel Name': 'Alea Tulum',
            'FAQ Page URL': '',
            'FAQ Location': 'not_found',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'Not Found',
            'FAQ Questions H2 Tag': 'Not Found',
            'FAQ Title Text': 'No title found',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': 'Certificate error - cannot access'
        },
        {
            'Website URL': 'https://alfredsommier.com/',
            'Hotel Name': 'Alfred Sommier Paris',
            'FAQ Page URL': '',
            'FAQ Location': 'not_found',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'Not Found',
            'FAQ Questions H2 Tag': 'Not Found',
            'FAQ Title Text': 'No title found',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': '403 Forbidden - cannot access'
        },
        {
            'Website URL': 'https://www.alpenvalley.com/',
            'Hotel Name': 'Alpen Valley Mont Blanc',
            'FAQ Page URL': 'https://www.alpenvalley.com/faq',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'No',
            'FAQ in Footer': 'Yes',
            'FAQ Title H1 Tag': 'H1',
            'FAQ Questions H2 Tag': 'H2',
            'FAQ Title Text': 'FAQ',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found at /faq'
        },
        {
            'Website URL': 'https://www.aquabella.fr/fr/',
            'Hotel Name': 'Aquabella Aix En Provence',
            'FAQ Page URL': 'https://www.aquabella.fr/official-faq',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'Yes',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'Not Found',
            'FAQ Questions H2 Tag': 'H2',
            'FAQ Title Text': 'No title found',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found at /official-faq with French watermark'
        },
        {
            'Website URL': 'https://www.universalbeachhotels.com/en/hoteles/universal-aquamarin-beach-houses',
            'Hotel Name': 'Aquamarin Beach Houses Sant Elm',
            'FAQ Page URL': 'https://www.universalbeachhotels.com/en/hoteles/universal-aquamarin-beach-houses',
            'FAQ Location': 'homepage',
            'Watermark Status': 'Yes',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H2',
            'FAQ Questions H2 Tag': 'Not Found',
            'FAQ Title Text': 'FAQs about the Universal Aquamarin Beach Houses',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': 'FAQ content found on main page'
        },
        {
            'Website URL': 'https://www.universalbeachhotels.com/en/hoteles/universal-hotel-aquamarin',
            'Hotel Name': 'Aquamarin St Elm',
            'FAQ Page URL': 'https://www.universalbeachhotels.com/en/hoteles/universal-hotel-aquamarin',
            'FAQ Location': 'homepage',
            'Watermark Status': 'Yes',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H2',
            'FAQ Questions H2 Tag': 'Not Found',
            'FAQ Title Text': 'Universal Hotel Aquamarin FAQs',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': 'FAQ content found on main page'
        },
        {
            'Website URL': 'https://hotelarclarambla.com/',
            'Hotel Name': 'Arc La Rambla Barcelona',
            'FAQ Page URL': 'https://hotelarclarambla.com/',
            'FAQ Location': 'homepage',
            'Watermark Status': 'Yes',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H2',
            'FAQ Questions H2 Tag': 'H2',
            'FAQ Title Text': 'Preguntas frecuentes',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': 'FAQ content found on main page with Spanish watermark'
        },
        {
            'Website URL': 'http://www.hotel-arcade.com/fr/',
            'Hotel Name': 'Arcade Paris',
            'FAQ Page URL': 'https://www.hotel-arcade.com/fr2/faq/',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H1',
            'FAQ Questions H2 Tag': 'H2',
            'FAQ Title Text': 'FAQ',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found'
        },
        {
            'Website URL': 'https://oriente.atiramhotels.com/',
            'Hotel Name': 'Atiram Oriente Barcelona',
            'FAQ Page URL': 'https://oriente.atiramhotels.com/',
            'FAQ Location': 'homepage',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H2',
            'FAQ Questions H2 Tag': 'H2',
            'FAQ Title Text': 'Preguntas frecuentes',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'No',
            'Notes': 'FAQ content found on main page'
        },
        {
            'Website URL': 'https://baobabsuites.com/en/',
            'Hotel Name': 'Baobab Suites Adeje',
            'FAQ Page URL': 'https://www.baobabsuites.com/en/faq/',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'No',
            'FAQ in Footer': 'Yes',
            'FAQ Title H1 Tag': 'Not Found',
            'FAQ Questions H2 Tag': 'H3',
            'FAQ Title Text': 'No title found',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found'
        },
        {
            'Website URL': 'https://www.warwickhotels.com/hotel-barsey-by-warwick/',
            'Hotel Name': 'Barsey by Warwick',
            'FAQ Page URL': 'https://www.warwickhotels.com/hotel-barsey-by-warwick/faq',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'No',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H1',
            'FAQ Questions H2 Tag': 'H3',
            'FAQ Title Text': 'Frequently Asked Questions',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found at /faq'
        },
        {
            'Website URL': 'https://www.hotel-bassano.com/fr/',
            'Hotel Name': 'Bassano Paris',
            'FAQ Page URL': 'https://www.hotel-bassano.com/fr/',
            'FAQ Location': 'homepage',
            'Watermark Status': 'Yes',
            'FAQ in Footer': 'No',
            'FAQ Title H1 Tag': 'H2',
            'FAQ Questions H2 Tag': 'H3',
            'FAQ Title Text': 'FAQ officielle de l\'Hôtel Bassano',
            'URL Contains FAQ': 'No',
            'Title Format Correct': 'Yes',
            'Notes': 'FAQ content found on main page with French watermark - Title is compliant (FAQ + Official + Hotel Name)'
        },
        {
            'Website URL': 'https://en.bastionluxuryhotel.com/',
            'Hotel Name': 'Bastion Luxury',
            'FAQ Page URL': 'https://www.bastionluxuryhotel.com/preguntas-frecuentes',
            'FAQ Location': 'dedicated_page',
            'Watermark Status': 'No',
            'FAQ in Footer': 'Yes',
            'FAQ Title H1 Tag': 'H1',
            'FAQ Questions H2 Tag': 'Not Found',
            'FAQ Title Text': 'Preguntas frecuentes',
            'URL Contains FAQ': 'Yes',
            'Title Format Correct': 'No',
            'Notes': 'Dedicated FAQ page found'
        }
    ]
    
    # Create DataFrame
    df = pd.DataFrame(corrected_data)
    
    # Define column order
    column_order = [
        'Website URL', 'Hotel Name', 'FAQ Page URL', 'FAQ Location',
        'Watermark Status', 'FAQ in Footer', 'FAQ Title H1 Tag',
        'FAQ Questions H2 Tag', 'FAQ Title Text', 'URL Contains FAQ',
        'Title Format Correct', 'Notes'
    ]
    
    df = df[column_order]
    
    # Save to Excel
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"final_fixed_report_{timestamp}.xlsx"
    
    df.to_excel(output_file, index=False)
    
    print(f"Final Fixed Report saved to: {output_file}")
    
    # Print summary statistics
    print("\nFinal Fixed Summary Statistics:")
    print(f"- Total URLs analyzed: {len(df)}")
    print(f"- URLs with FAQ detected: {len(df[df['FAQ Page URL'] != ''])}")
    print(f"- URLs with FAQ on homepage: {len(df[df['FAQ Location'] == 'homepage'])}")
    print(f"- URLs with dedicated FAQ page: {len(df[df['FAQ Location'] == 'dedicated_page'])}")
    print(f"- URLs with FAQ title using H1: {len(df[df['FAQ Title H1 Tag'] == 'H1'])}")
    print(f"- URLs with FAQ questions using H2: {len(df[df['FAQ Questions H2 Tag'] == 'H2'])}")
    print(f"- URLs with watermark: {len(df[df['Watermark Status'] == 'Yes'])}")
    print(f"- URLs with FAQ in footer: {len(df[df['FAQ in Footer'] == 'Yes'])}")
    print(f"- URLs with correct title format: {len(df[df['Title Format Correct'] == 'Yes'])}")
    
    # Copy to Downloads
    downloads_file = f"C:\\Users\\AkramHKIRI\\Downloads\\final_fixed_report_{timestamp}.xlsx"
    shutil.copy(output_file, downloads_file)
    print(f"Also copied to Downloads folder: {downloads_file}")
    
    return df

if __name__ == "__main__":
    create_final_fixed_report()
