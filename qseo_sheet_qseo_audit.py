import argparse
import concurrent.futures
import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from openpyxl import load_workbook
import urllib3

REQUEST_TIMEOUT = 20
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

FAQ_KEYWORDS = [
    "faq",
    "f.a.q",
    "frequently asked questions",
    "questions",
    "preguntas",
    "domande",
    "fragen",
    "perguntas",
    "help",
    "support",
]

OFFICIAL_KEYWORDS = [
    "official",
    "officiale",
    "officiel",
    "oficial",
    "ufficiale",
    "offiziell",
    "oficiais",
]

QUESTION_WORD_KEYWORDS = [
    "questions",
    "preguntas",
    "domande",
    "fragen",
    "perguntas",
]

QUICKTEXT_SCRIPT_MARKERS = [
    "snippets.quicktext.im/static/faq-dom.min.js",
    "snippets.quicktext.im/static/snippets.min.js",
    "snippets.quicktext.im/v2/get/snippets",
]

QUICKTEXT_WATERMARK_MARKERS = [
    "dynamic faq for hotels powered by quicktext",
    "dynamic faq for hotels powered by quinta",
    "faq dynamique pour hotels generee par quicktext",
    "preguntas frecuentes dinamicas para hoteles desarrolladas por quicktext",
    "powered by quinta",
    "powered by quicktext",
    "generee par quinta",
    "generee par quicktext",
    "desarrolladas por quinta",
    "desarrolladas por quicktext",
    "generato da quinta",
    "generato da quicktext",
    "entwickelt von quinta",
    "desenvolvida por quinta",
    "desenvolvida por quicktext",
]

COMMON_FAQ_PATHS = [
    "/official-faq",
    "/faq",
    "/faqs",
    "/en/faq",
    "/fr/faq",
    "/es/faq",
    "/it/faq",
    "/de/faq",
    "/pt/faq",
    "/questions",
]


@dataclass
class HotelTarget:
    row: int
    hotel_name: str
    website_url: str


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def normalize_url(url: str) -> str:
    if not url:
        return ""
    url = url.strip()
    if not re.match(r"^https?://", url, flags=re.IGNORECASE):
        url = "https://" + url
    return url


def extract_hyperlink_formula(formula: str) -> Optional[str]:
    if not formula or "HYPERLINK" not in formula.upper():
        return None
    match = re.search(r'HYPERLINK\("([^"]+)"', formula, flags=re.IGNORECASE)
    return match.group(1) if match else None


def find_sheet_name(workbook, preferred_name: str) -> str:
    for name in workbook.sheetnames:
        if name.strip().lower() == preferred_name.strip().lower():
            return name
    raise KeyError(f"Sheet '{preferred_name}' not found. Available sheets: {workbook.sheetnames}")


def extract_hotels_from_sheet(xlsx_path: str, sheet_name: str, max_rows: Optional[int] = None) -> List[HotelTarget]:
    wb = load_workbook(xlsx_path, data_only=False)
    actual_sheet = find_sheet_name(wb, sheet_name)
    ws = wb[actual_sheet]

    hotels: List[HotelTarget] = []
    for row in range(2, ws.max_row + 1):
        cell = ws.cell(row=row, column=1)
        hotel_name = normalize_space(str(cell.value)) if cell.value is not None else ""
        if not hotel_name:
            continue

        hyperlink = cell.hyperlink.target if cell.hyperlink else None

        if not hyperlink and isinstance(cell.value, str):
            hyperlink = extract_hyperlink_formula(cell.value)

        if not hyperlink:
            continue

        website_url = normalize_url(str(hyperlink))
        if not website_url:
            continue

        hotels.append(HotelTarget(row=row, hotel_name=hotel_name, website_url=website_url))

        if max_rows and len(hotels) >= max_rows:
            break

    return hotels


def fetch_html(url: str) -> Tuple[Optional[requests.Response], Optional[str]]:
    headers = {"User-Agent": USER_AGENT}
    try:
        resp = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers=headers,
            allow_redirects=True,
            verify=False,
        )
        content_type = (resp.headers.get("Content-Type") or "").lower()
        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
            return resp, ""
        return resp, resp.text or ""
    except Exception:
        return None, None


def contains_faq_keyword(text: str) -> bool:
    text_l = (text or "").lower()
    return any(keyword in text_l for keyword in FAQ_KEYWORDS)


def clean_text_for_match(text: str) -> str:
    text = (text or "").lower()
    text = text.replace("\n", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return normalize_space(text)


def has_any_keyword(text: str, keywords: List[str]) -> bool:
    text_l = clean_text_for_match(text)
    return any(keyword in text_l for keyword in keywords)


def is_title_content_compliant(text: str) -> bool:
    text_l = clean_text_for_match(text)
    has_official = any(keyword in text_l for keyword in OFFICIAL_KEYWORDS)
    has_faq = "faq" in text_l or any(keyword in text_l for keyword in QUESTION_WORD_KEYWORDS)
    return has_official and has_faq


def find_faq_title_and_tag(soup: BeautifulSoup) -> Tuple[str, str]:
    for tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
        for el in soup.find_all(tag):
            txt = normalize_space(el.get_text(" ", strip=True))
            if txt and (has_any_keyword(txt, FAQ_KEYWORDS) or has_any_keyword(txt, QUESTION_WORD_KEYWORDS)):
                return txt, tag.upper()
    return "", ""


def detect_question_heading_info(soup: BeautifulSoup) -> Tuple[int, str]:
    heading_tags = ["h1", "h2", "h3", "h4", "h5", "h6"]
    count_by_tag = {tag.upper(): 0 for tag in heading_tags}
    first_tag = ""

    for tag in heading_tags:
        for el in soup.find_all(tag):
            txt = normalize_space(el.get_text(" ", strip=True))
            if "?" in txt:
                tag_u = tag.upper()
                count_by_tag[tag_u] += 1
                if not first_tag:
                    first_tag = tag_u

    # Prefer H2 as default check, but preserve total question count.
    total_questions = sum(count_by_tag.values())
    return total_questions, first_tag


def get_host(url: str) -> str:
    try:
        return urlparse(url).netloc.lower()
    except Exception:
        return ""


def is_same_host(url_a: str, url_b: str) -> bool:
    return get_host(url_a) == get_host(url_b)


def detect_quicktext_script(html: str) -> bool:
    text = (html or "").lower()
    return any(marker in text for marker in QUICKTEXT_SCRIPT_MARKERS)


def detect_quicktext_watermark(text: str) -> bool:
    text_l = clean_text_for_match(text)
    if any(marker in text_l for marker in QUICKTEXT_WATERMARK_MARKERS):
        return True

    has_brand = ("quinta" in text_l) or ("quicktext" in text_l)
    has_faq = "faq" in text_l or any(keyword in text_l for keyword in QUESTION_WORD_KEYWORDS)
    has_powered = (
        "powered by" in text_l
        or "generee par" in text_l
        or "desarrolladas por" in text_l
        or "generato da" in text_l
        or "desenvolvida por" in text_l
        or "entwickelt von" in text_l
    )
    return has_brand and has_faq and has_powered


def find_candidate_faq_links(soup: BeautifulSoup, base_url: str) -> Tuple[List[str], bool, bool]:
    links: List[str] = []
    faq_in_nav = False
    faq_in_footer = False

    for a in soup.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if not href:
            continue

        text = normalize_space(a.get_text(" ", strip=True)).lower()
        href_l = href.lower()
        joined = urljoin(base_url, href)

        if not is_same_host(base_url, joined):
            continue

        has_faq_signal = contains_faq_keyword(text) or contains_faq_keyword(href_l)
        if not has_faq_signal:
            continue

        links.append(joined)

        parent = a.parent
        in_footer = False
        in_nav = False
        for _ in range(6):
            if parent is None:
                break
            tag_name = (parent.name or "").lower()
            classes = " ".join(parent.get("class", [])) if hasattr(parent, "get") else ""
            node_id = parent.get("id", "") if hasattr(parent, "get") else ""
            node_text = f"{tag_name} {classes} {node_id}".lower()
            if "footer" in node_text:
                in_footer = True
            if "nav" in node_text or "menu" in node_text or tag_name in {"nav", "header"}:
                in_nav = True
            parent = getattr(parent, "parent", None)

        faq_in_footer = faq_in_footer or in_footer
        faq_in_nav = faq_in_nav or in_nav

    links = list(dict.fromkeys(links))
    links.sort(key=lambda x: ("official-faq" not in x.lower(), "faq" not in x.lower(), len(x)))
    return links, faq_in_nav, faq_in_footer


def find_best_faq_page(home_url: str, candidate_links: List[str]) -> Tuple[Optional[str], Dict[str, str]]:
    checked: Dict[str, str] = {}

    all_candidates = list(candidate_links)
    for path in COMMON_FAQ_PATHS:
        all_candidates.append(urljoin(home_url, path))

    all_candidates = list(dict.fromkeys(all_candidates))

    for candidate in all_candidates:
        resp, html = fetch_html(candidate)
        if not resp:
            checked[candidate] = "request_failed"
            continue
        if resp.status_code >= 400:
            checked[candidate] = f"http_{resp.status_code}"
            continue

        page_text = ""
        if html:
            soup = BeautifulSoup(html, "html.parser")
            page_text = normalize_space(soup.get_text(" ", strip=True))
            has_schema = "faqpage" in (html or "").lower()
            h2_questions = sum(1 for h in soup.find_all("h2") if "?" in h.get_text(" ", strip=True))
            if contains_faq_keyword(page_text) or has_schema or h2_questions >= 2:
                checked[candidate] = "selected"
                return candidate, checked

        checked[candidate] = "no_faq_signal"

    return None, checked


def analyze_single_hotel(hotel: HotelTarget) -> Dict[str, object]:
    started = time.time()
    base_result: Dict[str, object] = {
        "Row": hotel.row,
        "Hotel Name": hotel.hotel_name,
        "Website URL": hotel.website_url,
        "Final Homepage URL": "",
        "Homepage HTTP Status": "",
        "FAQ Page URL": "",
        "FAQ Page HTTP Status": "",
        "FAQ Location": "homepage",
        "FAQ URL Contains faq": "No",
        "FAQ Link In Navigation": "No",
        "FAQ Link In Footer": "No",
        "Quicktext/Quinta Script Found": "No",
        "Quicktext/Quinta Watermark Found": "No",
        "Visible FAQ Content": "No",
        "FAQ Title Text": "",
        "FAQ Title Tag": "",
        "FAQ Title Tag Is H1": "No",
        "FAQ Title Structure Compliant": "No",
        "FAQ Questions Count": 0,
        "FAQ Questions Primary Tag": "",
        "FAQ Questions Tag Is H2": "No",
        "Meta Title": "",
        "Meta Description": "",
        "Meta Title Structure Compliant": "No",
        "Meta Description FAQ Signal": "No",
        "Best Practice Notes": "",
        "Compliance Score": 0,
        "Compliance Level": "Non-compliant",
        "Error": "",
        "Analysis Seconds": 0.0,
    }

    try:
        home_resp, home_html = fetch_html(hotel.website_url)
        if not home_resp:
            base_result["Error"] = "Homepage request failed"
            base_result["Analysis Seconds"] = round(time.time() - started, 2)
            return base_result

        base_result["Final Homepage URL"] = home_resp.url
        base_result["Homepage HTTP Status"] = home_resp.status_code

        home_html = home_html or ""
        home_soup = BeautifulSoup(home_html, "html.parser")
        home_text = normalize_space(home_soup.get_text(" ", strip=True))

        has_quicktext_script_home = detect_quicktext_script(home_html)
        has_watermark_home = detect_quicktext_watermark(home_text)

        faq_links, faq_in_nav, faq_in_footer = find_candidate_faq_links(home_soup, home_resp.url)

        base_result["FAQ Link In Navigation"] = "Yes" if faq_in_nav else "No"
        base_result["FAQ Link In Footer"] = "Yes" if faq_in_footer else "No"

        faq_url, _checked = find_best_faq_page(home_resp.url, faq_links)

        if faq_url:
            faq_resp, faq_html = fetch_html(faq_url)
            if faq_resp:
                faq_html = faq_html or ""
                faq_soup = BeautifulSoup(faq_html, "html.parser")
                faq_text = normalize_space(faq_soup.get_text(" ", strip=True))

                base_result["FAQ Page URL"] = faq_resp.url
                base_result["FAQ Page HTTP Status"] = faq_resp.status_code
                base_result["FAQ URL Contains faq"] = "Yes" if "faq" in faq_resp.url.lower() else "No"
                base_result["FAQ Location"] = "dedicated_page"

                has_quicktext_script_faq = detect_quicktext_script(faq_html)
                has_watermark_faq = detect_quicktext_watermark(faq_text)

                base_result["Quicktext/Quinta Script Found"] = "Yes" if (has_quicktext_script_home or has_quicktext_script_faq) else "No"
                base_result["Quicktext/Quinta Watermark Found"] = "Yes" if (has_watermark_home or has_watermark_faq) else "No"

                faq_title_text, faq_title_tag = find_faq_title_and_tag(faq_soup)
                question_count, question_primary_tag = detect_question_heading_info(faq_soup)

                meta_title = normalize_space(faq_soup.title.get_text(" ", strip=True)) if faq_soup.title else ""
                meta_desc_tag = faq_soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
                meta_desc = normalize_space(meta_desc_tag.get("content", "")) if meta_desc_tag else ""

                title_structure_ok = is_title_content_compliant(faq_title_text)
                meta_title_ok = is_title_content_compliant(meta_title)
                meta_desc_has_faq = has_any_keyword(meta_desc, FAQ_KEYWORDS) or has_any_keyword(meta_desc, QUESTION_WORD_KEYWORDS)
                visible_faq_content = question_count >= 2 or len(re.findall(r"\?", faq_text)) >= 3

                base_result["Visible FAQ Content"] = "Yes" if visible_faq_content else "No"
                base_result["FAQ Title Text"] = faq_title_text
                base_result["FAQ Title Tag"] = faq_title_tag
                base_result["FAQ Title Tag Is H1"] = "Yes" if faq_title_tag == "H1" else "No"
                base_result["FAQ Title Structure Compliant"] = "Yes" if title_structure_ok else "No"
                base_result["FAQ Questions Count"] = question_count
                base_result["FAQ Questions Primary Tag"] = question_primary_tag
                base_result["FAQ Questions Tag Is H2"] = "Yes" if question_primary_tag == "H2" else "No"
                base_result["Meta Title"] = meta_title
                base_result["Meta Description"] = meta_desc
                base_result["Meta Title Structure Compliant"] = "Yes" if meta_title_ok else "No"
                base_result["Meta Description FAQ Signal"] = "Yes" if meta_desc_has_faq else "No"
        else:
            # Fallback to homepage implementation.
            faq_title_text, faq_title_tag = find_faq_title_and_tag(home_soup)
            question_count, question_primary_tag = detect_question_heading_info(home_soup)

            base_result["FAQ Location"] = "homepage"
            base_result["Quicktext/Quinta Script Found"] = "Yes" if has_quicktext_script_home else "No"
            base_result["Quicktext/Quinta Watermark Found"] = "Yes" if has_watermark_home else "No"
            base_result["Visible FAQ Content"] = "Yes" if (question_count >= 2 or len(re.findall(r"\?", home_text)) >= 3) else "No"
            base_result["FAQ Title Text"] = faq_title_text
            base_result["FAQ Title Tag"] = faq_title_tag
            base_result["FAQ Title Tag Is H1"] = "Yes" if faq_title_tag == "H1" else "No"
            base_result["FAQ Title Structure Compliant"] = "Yes" if is_title_content_compliant(faq_title_text) else "No"
            base_result["FAQ Questions Count"] = question_count
            base_result["FAQ Questions Primary Tag"] = question_primary_tag
            base_result["FAQ Questions Tag Is H2"] = "Yes" if question_primary_tag == "H2" else "No"
            base_result["Meta Title"] = normalize_space(home_soup.title.get_text(" ", strip=True)) if home_soup.title else ""
            meta_desc_tag = home_soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
            base_result["Meta Description"] = normalize_space(meta_desc_tag.get("content", "")) if meta_desc_tag else ""
            base_result["Meta Title Structure Compliant"] = "Yes" if is_title_content_compliant(base_result["Meta Title"]) else "No"
            base_result["Meta Description FAQ Signal"] = "Yes" if has_any_keyword(base_result["Meta Description"], FAQ_KEYWORDS) else "No"

        # Scoring based on Quinta best practices.
        score = 0
        if base_result["FAQ Location"] == "dedicated_page":
            score += 15
        if base_result["FAQ URL Contains faq"] == "Yes":
            score += 10
        if base_result["FAQ Link In Navigation"] == "Yes":
            score += 10
        if base_result["FAQ Link In Footer"] == "Yes":
            score += 10
        if base_result["FAQ Title Structure Compliant"] == "Yes":
            score += 15
        if base_result["FAQ Title Tag Is H1"] == "Yes":
            score += 10
        if base_result["FAQ Questions Tag Is H2"] == "Yes":
            score += 10
        if int(base_result["FAQ Questions Count"] or 0) >= 3:
            score += 10
        if base_result["Meta Title Structure Compliant"] == "Yes":
            score += 10
        if base_result["Meta Description FAQ Signal"] == "Yes":
            score += 5
        if base_result["Quicktext/Quinta Script Found"] == "Yes":
            score += 5
        if base_result["Visible FAQ Content"] == "Yes":
            score += 10

        base_result["Compliance Score"] = score
        if score >= 80:
            level = "Strong"
        elif score >= 60:
            level = "Partial"
        elif score >= 35:
            level = "Weak"
        else:
            level = "Non-compliant"
        base_result["Compliance Level"] = level

        notes: List[str] = []
        if base_result["FAQ Location"] != "dedicated_page":
            notes.append("Dedicated FAQ page not detected (classified as Homepage)")
        if base_result["FAQ Link In Navigation"] == "No":
            notes.append("FAQ link not found in main navigation")
        if base_result["FAQ Link In Footer"] == "No":
            notes.append("FAQ link not found in footer")
        if base_result["FAQ Title Structure Compliant"] == "No":
            notes.append("FAQ title text does not contain Official+FAQ semantics")
        if base_result["FAQ Title Tag Is H1"] == "No":
            notes.append("FAQ title tag is not H1")
        if int(base_result["FAQ Questions Count"] or 0) == 0:
            notes.append("No FAQ question headings detected")
        elif base_result["FAQ Questions Tag Is H2"] == "No":
            notes.append("FAQ questions are not primarily in H2 tags")

        base_result["Best Practice Notes"] = "; ".join(notes)

    except Exception as exc:
        base_result["Error"] = str(exc)

    base_result["Analysis Seconds"] = round(time.time() - started, 2)
    return base_result


def run_audit(
    input_xlsx: str,
    sheet_name: str,
    max_workers: int,
    limit: Optional[int],
    output_file: Optional[str],
) -> str:
    hotels = extract_hotels_from_sheet(input_xlsx, sheet_name, max_rows=limit)
    if not hotels:
        raise RuntimeError("No hotel hyperlinks found in column A.")

    print(f"Found {len(hotels)} hotel hyperlinks in column A.")

    results: List[Dict[str, object]] = []
    completed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_hotel = {executor.submit(analyze_single_hotel, hotel): hotel for hotel in hotels}
        for future in concurrent.futures.as_completed(future_to_hotel):
            hotel = future_to_hotel[future]
            try:
                result = future.result()
            except Exception as exc:
                result = {
                    "Row": hotel.row,
                    "Hotel Name": hotel.hotel_name,
                    "Website URL": hotel.website_url,
                    "Error": str(exc),
                }
            results.append(result)
            completed += 1
            if completed % 10 == 0 or completed == len(hotels):
                print(f"Progress: {completed}/{len(hotels)}")

    df = pd.DataFrame(results)
    df.sort_values(by=["Compliance Score", "Hotel Name"], ascending=[False, True], inplace=True)

    summary_rows = [
        {"Metric": "Generated At", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        {"Metric": "Total Hotels Analyzed", "Value": len(df)},
        {"Metric": "Average Compliance Score", "Value": round(float(df["Compliance Score"].mean()), 2)},
        {"Metric": "Strong (>=80)", "Value": int((df["Compliance Level"] == "Strong").sum())},
        {"Metric": "Partial (60-79)", "Value": int((df["Compliance Level"] == "Partial").sum())},
        {"Metric": "Weak (35-59)", "Value": int((df["Compliance Level"] == "Weak").sum())},
        {"Metric": "Non-compliant (<35)", "Value": int((df["Compliance Level"] == "Non-compliant").sum())},
        {"Metric": "Dedicated FAQ Page Detected", "Value": int((df["FAQ Location"] == "dedicated_page").sum())},
        {"Metric": "Homepage FAQ (non-dedicated)", "Value": int((df["FAQ Location"] == "homepage").sum())},
        {"Metric": "Quicktext/Quinta Script Found", "Value": int((df["Quicktext/Quinta Script Found"] == "Yes").sum())},
        {"Metric": "Quicktext/Quinta Watermark Found", "Value": int((df["Quicktext/Quinta Watermark Found"] == "Yes").sum())},
        {"Metric": "FAQ Linked in Navigation", "Value": int((df["FAQ Link In Navigation"] == "Yes").sum())},
        {"Metric": "FAQ Linked in Footer", "Value": int((df["FAQ Link In Footer"] == "Yes").sum())},
        {"Metric": "FAQ Title Tag Is H1", "Value": int((df["FAQ Title Tag Is H1"] == "Yes").sum())},
        {"Metric": "FAQ Questions Tag Is H2", "Value": int((df["FAQ Questions Tag Is H2"] == "Yes").sum())},
    ]
    summary_df = pd.DataFrame(summary_rows)

    best_practice_df = pd.DataFrame(
        [
            {
                "Best Practice": "Dedicated FAQ page",
                "Audit Check": "FAQ Location == dedicated_page",
            },
            {
                "Best Practice": "FAQ URL includes faq/official-faq",
                "Audit Check": "FAQ URL Contains faq == Yes",
            },
            {
                "Best Practice": "FAQ linked from navigation and footer",
                "Audit Check": "FAQ Link In Navigation / FAQ Link In Footer",
            },
            {
                "Best Practice": "H1 pattern: Official FAQ of [Hotel Name]",
                "Audit Check": "FAQ Title Structure Compliant == Yes (content), FAQ Title Tag Is H1 == Yes (tag)",
            },
            {
                "Best Practice": "Questions structured with H2",
                "Audit Check": "FAQ Questions Tag Is H2 == Yes and FAQ Questions Count >= 3",
            },
            {
                "Best Practice": "Meta title + meta description optimized",
                "Audit Check": "Meta Title Structure Compliant / Meta Description FAQ Signal",
            },
            {
                "Best Practice": "Quicktext/Quinta implementation markers present",
                "Audit Check": "Quicktext/Quinta Script Found or Watermark Found",
            },
        ]
    )

    if not output_file:
        output_file = f"qseo_quinta_audit_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    ordered_columns = [
        "Row",
        "Hotel Name",
        "Website URL",
        "Final Homepage URL",
        "Homepage HTTP Status",
        "FAQ Location",
        "FAQ Page URL",
        "FAQ Page HTTP Status",
        "FAQ URL Contains faq",
        "Quicktext/Quinta Script Found",
        "Quicktext/Quinta Watermark Found",
        "FAQ Link In Navigation",
        "FAQ Link In Footer",
        "FAQ Title Text",
        "FAQ Title Tag",
        "FAQ Title Tag Is H1",
        "FAQ Title Structure Compliant",
        "FAQ Questions Count",
        "FAQ Questions Primary Tag",
        "FAQ Questions Tag Is H2",
        "Meta Title",
        "Meta Description",
        "Meta Title Structure Compliant",
        "Meta Description FAQ Signal",
        "Visible FAQ Content",
        "Compliance Score",
        "Compliance Level",
        "Best Practice Notes",
        "Error",
        "Analysis Seconds",
    ]
    df = df[[col for col in ordered_columns if col in df.columns]]

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Audit Results")
        summary_df.to_excel(writer, index=False, sheet_name="Summary")
        best_practice_df.to_excel(writer, index=False, sheet_name="Criteria")

    print(f"Audit complete. Output: {output_file}")
    return output_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit Q-SEO implementation from a sheet with hyperlink URLs in column A.")
    parser.add_argument("--input", default="qseo_updated_source.xlsx", help="Input XLSX file")
    parser.add_argument("--sheet", default="Q-SEO updated", help="Sheet name (case-insensitive)")
    parser.add_argument("--max-workers", type=int, default=12, help="Parallel workers")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit for number of hotels")
    parser.add_argument("--output", default=None, help="Output XLSX path")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_audit(
        input_xlsx=args.input,
        sheet_name=args.sheet,
        max_workers=args.max_workers,
        limit=args.limit,
        output_file=args.output,
    )
