import time
from playwright.sync_api import sync_playwright

# Test if browser opens with Firefox
print("Testing Firefox browser visibility...")
with sync_playwright() as p:
    browser = p.firefox.launch(headless=False)
    page = browser.new_page()
    page.goto("https://www.example.com")
    print("Firefox browser opened! Check your taskbar for the browser window.")
    time.sleep(10)  # Keep it open for 10 seconds
    browser.close()
    print("Browser closed.")
