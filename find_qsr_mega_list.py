#!/usr/bin/env python3
"""
QSR Franchise Conference Sourcing Tool
DIRECT APPROACH: Fetches known conference websites directly.
"""

import time
import random
import os
import re
import warnings
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import gspread
from urllib.parse import urljoin

warnings.filterwarnings("ignore")

# =============================================================================
# CONFIGURATION
# =============================================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_FILE = os.path.join(SCRIPT_DIR, "service_account.json")
SPREADSHEET_ID = "1ppP9_QjXcu1DPxSR0PUhLwG636x5CVcjE3OSVMhD1h8"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

# =============================================================================
# KNOWN CONFERENCES AND THEIR DIRECT URLS
# These are verified franchise/QSR conferences - we'll fetch directly
# =============================================================================

KNOWN_CONFERENCES = [
    # IFA - International Franchise Association
    {
        "name": "IFA Annual Convention",
        "org": "International Franchise Association",
        "urls": [
            "https://www.franchise.org/convention",
            "https://www.franchise.org/events",
        ],
        "category": "Industry - Major",
        "typical_date": "February",
        "typical_location": "Las Vegas, NV"
    },
    # Multi-Unit Franchising Conference
    {
        "name": "Multi-Unit Franchising Conference (MUFC)",
        "org": "Franchise Update Media",
        "urls": [
            "https://www.multiunitfranchisingconference.com/",
            "https://franchiseupdate.com/mufc",
        ],
        "category": "Industry - Major",
        "typical_date": "March/April",
        "typical_location": "Las Vegas, NV"
    },
    # Franchise Expos
    {
        "name": "International Franchise Expo (IFE)",
        "org": "MFV Expositions",
        "urls": [
            "https://www.ifeinfo.com/",
            "https://www.franchiseexpo.com/",
        ],
        "category": "Expo",
        "typical_date": "May/June",
        "typical_location": "New York, NY"
    },
    {
        "name": "Franchise Expo South",
        "org": "MFV Expositions",
        "urls": [
            "https://www.franchiseexposouth.com/",
        ],
        "category": "Expo",
        "typical_date": "January/February",
        "typical_location": "Houston, TX"
    },
    {
        "name": "Franchise Expo West",
        "org": "MFV Expositions",
        "urls": [
            "https://www.franchiseexpowest.com/",
        ],
        "category": "Expo",
        "typical_date": "November",
        "typical_location": "Phoenix, AZ"
    },
    # Restaurant Industry Events
    {
        "name": "National Restaurant Association Show",
        "org": "National Restaurant Association",
        "urls": [
            "https://www.nationalrestaurantshow.com/",
            "https://restaurant.org/events/",
        ],
        "category": "Industry - Restaurant",
        "typical_date": "May",
        "typical_location": "Chicago, IL"
    },
    {
        "name": "MUFSO (Multi-Unit Foodservice Operators)",
        "org": "Nation's Restaurant News",
        "urls": [
            "https://www.mufso.com/",
            "https://www.nrn.com/mufso",
        ],
        "category": "Industry - Restaurant",
        "typical_date": "October",
        "typical_location": "Various"
    },
    {
        "name": "Restaurant Leadership Conference",
        "org": "TDn2K",
        "urls": [
            "https://www.restaurantleadershipconference.com/",
            "https://www.tdn2k.com/events",
        ],
        "category": "Industry - Restaurant",
        "typical_date": "March/April",
        "typical_location": "Various"
    },
    # QSR/Fast Casual Events
    {
        "name": "Fast Casual Executive Summit",
        "org": "Networld Media Group",
        "urls": [
            "https://www.fastcasual.com/events/",
            "https://www.fastcasualexecutivesummit.com/",
        ],
        "category": "Industry - QSR",
        "typical_date": "October",
        "typical_location": "Various"
    },
    # Franchise Trade Publications
    {
        "name": "Franchise Times Events",
        "org": "Franchise Times",
        "urls": [
            "https://www.franchisetimes.com/events/",
        ],
        "category": "Industry",
        "typical_date": "Various",
        "typical_location": "Various"
    },
    # Coalition Events
    {
        "name": "Coalition of Franchisee Associations (CFA)",
        "org": "CFA",
        "urls": [
            "https://www.thecfainc.com/",
            "https://www.thecfainc.com/events",
        ],
        "category": "Franchisee Association",
        "typical_date": "Various",
        "typical_location": "Various"
    },
]

# =============================================================================
# BRAND-SPECIFIC FRANCHISEE ASSOCIATIONS
# =============================================================================

BRAND_ASSOCIATIONS = [
    # McDonald's
    {"brand": "McDonald's", "association": "National Franchisee Leadership Alliance (NFLA)",
     "urls": ["https://www.nfrn.org/", "https://www.mcdonaldsowners.com/"], "category": "Brand - McDonald's"},

    # Dunkin'
    {"brand": "Dunkin'", "association": "DDIFO (Dunkin' Donuts Independent Franchise Owners)",
     "urls": ["https://www.ddifo.org/"], "category": "Brand - Dunkin'"},

    # Subway
    {"brand": "Subway", "association": "North American Association of Subway Franchisees (NAASF)",
     "urls": ["https://www.naasf.org/"], "category": "Brand - Subway"},

    # Burger King
    {"brand": "Burger King", "association": "National Franchisee Association (NFA)",
     "urls": ["https://www.nfa.biz/"], "category": "Brand - Burger King"},

    # Taco Bell
    {"brand": "Taco Bell", "association": "Taco Bell Franchise Management Advisory Council",
     "urls": [], "category": "Brand - Taco Bell"},

    # Wendy's
    {"brand": "Wendy's", "association": "Wendy's Franchisee Association",
     "urls": [], "category": "Brand - Wendy's"},

    # KFC/Pizza Hut/Yum
    {"brand": "KFC/Pizza Hut", "association": "Association of KFC Franchisees (AKFC)",
     "urls": [], "category": "Brand - KFC"},
]

# =============================================================================
# EVENT LISTING SITES TO SCRAPE
# =============================================================================

EVENT_LISTING_SITES = [
    {
        "name": "10times.com - Franchise Events",
        "url": "https://10times.com/franchise-events",
        "category": "Event Listing"
    },
    {
        "name": "10times.com - Restaurant Events USA",
        "url": "https://10times.com/usa/restaurants",
        "category": "Event Listing"
    },
    {
        "name": "Eventbrite - Franchise Conferences",
        "url": "https://www.eventbrite.com/d/united-states/franchise-conference/",
        "category": "Event Listing"
    },
]

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def fetch_page(url, timeout=15):
    """Fetch a webpage and return soup object."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        response.raise_for_status()
        return BeautifulSoup(response.text, 'html.parser'), response.url
    except Exception as e:
        return None, str(e)

def extract_dates(text):
    """Extract date patterns from text."""
    patterns = [
        r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}[-–,\s]+\d{1,2}?,?\s*202[56]',
        r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}[-–,\s]+\d{1,2}?,?\s*202[56]',
        r'\d{1,2}[-–/]\d{1,2}[-–/]202[56]',
        r'202[56]',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    return ""

def extract_location(text):
    """Extract location from text."""
    cities = [
        'las vegas', 'orlando', 'chicago', 'dallas', 'houston', 'phoenix',
        'san diego', 'atlanta', 'nashville', 'new orleans', 'new york',
        'los angeles', 'san francisco', 'denver', 'miami', 'boston'
    ]

    text_lower = text.lower()
    for city in cities:
        if city in text_lower:
            return city.title()
    return ""

def extract_event_info(soup, base_url):
    """Extract event information from a page."""
    info = {
        "dates": "",
        "location": "",
        "description": "",
        "registration_url": ""
    }

    if not soup:
        return info

    # Get all text
    text = soup.get_text(separator=' ', strip=True)

    # Extract dates
    info["dates"] = extract_dates(text)

    # Extract location
    info["location"] = extract_location(text)

    # Get meta description
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    if meta_desc and meta_desc.get('content'):
        info["description"] = meta_desc['content'][:200]

    # Find registration links
    for link in soup.find_all('a', href=True):
        link_text = link.get_text().lower()
        if any(word in link_text for word in ['register', 'registration', 'sign up', 'tickets']):
            info["registration_url"] = urljoin(base_url, link['href'])
            break

    return info

# =============================================================================
# GOOGLE SHEETS
# =============================================================================

def setup_google_sheet():
    """Initialize Google Sheets."""
    print("Connecting to Google Sheets...")
    gc = gspread.service_account(filename=CREDENTIALS_FILE)
    spreadsheet = gc.open_by_key(SPREADSHEET_ID)
    worksheet = spreadsheet.sheet1

    worksheet.clear()
    headers = [
        'Category', 'Event Name', 'Organization', 'Dates', 'Location',
        'URL', 'Registration URL', 'Status', 'Notes', 'Last Updated'
    ]
    worksheet.append_row(headers)

    try:
        worksheet.format('A1:J1', {'textFormat': {'bold': True}})
        # Set column widths
        worksheet.columns_auto_resize(0, 10)
    except:
        pass

    print("Connected!")
    return worksheet

def append_to_sheet(worksheet, row_data):
    """Append row to sheet."""
    try:
        worksheet.append_row(row_data, value_input_option='USER_ENTERED')
        return True
    except Exception as e:
        print(f"    [Sheet error: {e}]")
        time.sleep(2)
        try:
            worksheet.append_row(row_data, value_input_option='USER_ENTERED')
            return True
        except:
            return False

# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 70)
    print("QSR FRANCHISE CONFERENCE FINDER")
    print("Direct Website Scraping Approach")
    print("=" * 70)

    worksheet = setup_google_sheet()

    print(f"\nLive results: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 70)

    total_found = 0
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    # =========================================================================
    # PHASE 1: Scrape Known Conference Websites
    # =========================================================================
    print("\n[PHASE 1] Fetching Known Conference Websites...")
    print("-" * 70)

    for conf in KNOWN_CONFERENCES:
        print(f"\n  Checking: {conf['name']}...")

        found_info = False
        best_url = ""
        event_info = {"dates": "", "location": "", "description": "", "registration_url": ""}

        for url in conf['urls']:
            print(f"    Trying: {url[:50]}...")
            soup, final_url = fetch_page(url)

            if soup:
                info = extract_event_info(soup, final_url)

                # Check if we found useful info
                if info['dates'] or info['registration_url']:
                    event_info = info
                    best_url = final_url
                    found_info = True
                    print(f"    ✓ Found info! Dates: {info['dates']}, Location: {info['location']}")
                    break
                else:
                    # Still save the URL even without specific dates
                    if not best_url:
                        best_url = final_url
                    print(f"    ~ Page loaded, no specific dates found")
            else:
                print(f"    ✗ Failed to load: {final_url[:30]}")

            time.sleep(random.uniform(1, 2))

        # Determine status
        if event_info['dates'] and '2026' in event_info['dates']:
            status = "2026 Confirmed"
        elif event_info['dates'] and '2025' in event_info['dates']:
            status = "2025 (Check for 2026)"
        elif found_info:
            status = "Active - Check Dates"
        else:
            status = "URL Available - Verify"

        # Build notes
        notes = conf.get('typical_date', '')
        if conf.get('typical_location'):
            notes += f" | Usually in {conf['typical_location']}"

        row = [
            conf['category'],
            conf['name'],
            conf['org'],
            event_info['dates'] if event_info['dates'] else f"Typically {conf.get('typical_date', 'TBD')}",
            event_info['location'] if event_info['location'] else conf.get('typical_location', ''),
            best_url if best_url else conf['urls'][0] if conf['urls'] else '',
            event_info['registration_url'],
            status,
            notes,
            timestamp
        ]

        if append_to_sheet(worksheet, row):
            total_found += 1
            print(f"    → Added to sheet: {conf['name']}")

    # =========================================================================
    # PHASE 2: Add Brand Franchisee Associations
    # =========================================================================
    print("\n[PHASE 2] Adding Brand Franchisee Associations...")
    print("-" * 70)

    for assoc in BRAND_ASSOCIATIONS:
        print(f"\n  Adding: {assoc['brand']} - {assoc['association']}...")

        best_url = ""
        event_info = {"dates": "", "location": "", "description": "", "registration_url": ""}

        for url in assoc.get('urls', []):
            soup, final_url = fetch_page(url)
            if soup:
                event_info = extract_event_info(soup, final_url)
                best_url = final_url
                print(f"    ✓ Site accessible: {url[:40]}")
                break
            time.sleep(random.uniform(1, 2))

        row = [
            assoc['category'],
            f"{assoc['brand']} Franchisee Conference",
            assoc['association'],
            event_info['dates'] if event_info['dates'] else "TBD - Contact Association",
            event_info['location'],
            best_url if best_url else (assoc['urls'][0] if assoc['urls'] else "Search Required"),
            event_info['registration_url'],
            "Research Needed" if not best_url else "Association Found",
            f"Franchisee association for {assoc['brand']}",
            timestamp
        ]

        if append_to_sheet(worksheet, row):
            total_found += 1

    # =========================================================================
    # PHASE 3: Check Event Listing Sites
    # =========================================================================
    print("\n[PHASE 3] Checking Event Listing Sites...")
    print("-" * 70)

    for site in EVENT_LISTING_SITES:
        print(f"\n  Checking: {site['name']}...")

        soup, final_url = fetch_page(site['url'])

        if soup:
            # Just add the listing site as a resource
            row = [
                site['category'],
                site['name'],
                "Event Listing Platform",
                "Multiple Events Listed",
                "Various",
                final_url,
                "",
                "Resource - Browse for Events",
                "Check this site for additional franchise events",
                timestamp
            ]

            if append_to_sheet(worksheet, row):
                total_found += 1
                print(f"    ✓ Added as resource")
        else:
            print(f"    ✗ Could not access")

        time.sleep(random.uniform(1, 2))

    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "=" * 70)
    print("SEARCH COMPLETE!")
    print("=" * 70)
    print(f"Total entries added: {total_found}")
    print(f"\nView results: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 70)
    print("\nNOTE: Some dates may not be announced yet for 2026.")
    print("Check URLs directly and contact associations for latest info.")
    print("=" * 70)

if __name__ == "__main__":
    main()
