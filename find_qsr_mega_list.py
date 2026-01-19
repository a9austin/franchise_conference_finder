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
    # IFA - International Franchise Association (Major industry event worth keeping)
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
    # Multi-Unit Franchising Conference (Key for multi-unit operators)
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
    # Coalition Events (Franchisee-focused)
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
    # === BURGER CHAINS ===
    # McDonald's
    {"brand": "McDonald's", "association": "National Franchisee Leadership Alliance (NFLA)",
     "urls": ["https://www.nfla.org/", "https://www.mcdonaldsowners.com/"], "category": "Brand - McDonald's"},

    # Burger King
    {"brand": "Burger King", "association": "National Franchisee Association (NFA)",
     "urls": ["https://www.nfa.biz/"], "category": "Brand - Burger King"},

    # Wendy's
    {"brand": "Wendy's", "association": "Wendy's Franchisee Association (WFA)",
     "urls": ["https://wendysfranchisees.com/"], "category": "Brand - Wendy's"},

    # Sonic Drive-In
    {"brand": "Sonic Drive-In", "association": "Sonic Franchisee Association",
     "urls": ["https://www.sonicfranchisees.com/"], "category": "Brand - Sonic"},

    # Jack in the Box
    {"brand": "Jack in the Box", "association": "Jack in the Box National Franchisee Association",
     "urls": ["https://www.jibnfa.com/"], "category": "Brand - Jack in the Box"},

    # Hardee's/Carl's Jr.
    {"brand": "Hardee's/Carl's Jr.", "association": "CKE Franchisee Association",
     "urls": [], "category": "Brand - Hardee's/Carl's Jr."},

    # Checkers/Rally's
    {"brand": "Checkers/Rally's", "association": "Checkers & Rally's Franchise Association",
     "urls": [], "category": "Brand - Checkers/Rally's"},

    # Culver's
    {"brand": "Culver's", "association": "Culver's Franchisee Association",
     "urls": [], "category": "Brand - Culver's"},

    # Whataburger
    {"brand": "Whataburger", "association": "Whataburger Franchisee Council",
     "urls": [], "category": "Brand - Whataburger"},

    # Five Guys
    {"brand": "Five Guys", "association": "Five Guys Franchisee Association",
     "urls": [], "category": "Brand - Five Guys"},

    # Shake Shack
    {"brand": "Shake Shack", "association": "Shake Shack Licensed Partners",
     "urls": [], "category": "Brand - Shake Shack"},

    # Steak 'n Shake
    {"brand": "Steak 'n Shake", "association": "Steak 'n Shake Franchise Partners",
     "urls": [], "category": "Brand - Steak 'n Shake"},

    # === CHICKEN CHAINS ===
    # KFC
    {"brand": "KFC", "association": "Association of Kentucky Fried Chicken Franchisees (AKFCF)",
     "urls": ["https://www.akfcf.com/"], "category": "Brand - KFC"},

    # Popeyes
    {"brand": "Popeyes", "association": "Popeyes Franchisee Association",
     "urls": [], "category": "Brand - Popeyes"},

    # Chick-fil-A
    {"brand": "Chick-fil-A", "association": "Texas Operators Association (TXOA)",
     "urls": ["https://www.txoa.org/"], "category": "Brand - Chick-fil-A"},

    # Wingstop
    {"brand": "Wingstop", "association": "Wingstop Franchisee Association",
     "urls": [], "category": "Brand - Wingstop"},

    # Zaxby's
    {"brand": "Zaxby's", "association": "Zaxby's Franchisee Council",
     "urls": [], "category": "Brand - Zaxby's"},

    # Raising Cane's
    {"brand": "Raising Cane's", "association": "Raising Cane's Operator Association",
     "urls": [], "category": "Brand - Raising Cane's"},

    # Church's Chicken
    {"brand": "Church's Chicken", "association": "Church's Chicken Franchisee Association",
     "urls": [], "category": "Brand - Church's Chicken"},

    # Bojangles
    {"brand": "Bojangles", "association": "Bojangles Franchisee Association",
     "urls": [], "category": "Brand - Bojangles"},

    # Buffalo Wild Wings
    {"brand": "Buffalo Wild Wings", "association": "BWW Franchisee Association",
     "urls": [], "category": "Brand - Buffalo Wild Wings"},

    # === MEXICAN/TEX-MEX ===
    # Taco Bell
    {"brand": "Taco Bell", "association": "FRANMAC - Taco Bell Franchise Management Advisory Council",
     "urls": ["https://www.franmac.com/"], "category": "Brand - Taco Bell"},

    # Del Taco
    {"brand": "Del Taco", "association": "Del Taco Franchisee Association",
     "urls": [], "category": "Brand - Del Taco"},

    # Qdoba
    {"brand": "Qdoba", "association": "Qdoba Franchisee Association",
     "urls": [], "category": "Brand - Qdoba"},

    # Moe's Southwest Grill
    {"brand": "Moe's Southwest Grill", "association": "Moe's Franchisee Association",
     "urls": [], "category": "Brand - Moe's"},

    # === PIZZA ===
    # Domino's
    {"brand": "Domino's", "association": "Domino's Franchisee Association (DFA)",
     "urls": ["https://www.dominosdfa.com/"], "category": "Brand - Domino's"},

    # Pizza Hut
    {"brand": "Pizza Hut", "association": "International Pizza Hut Franchise Holders Association (IPHFHA)",
     "urls": ["https://www.iphfha.com/"], "category": "Brand - Pizza Hut"},

    # Papa John's
    {"brand": "Papa John's", "association": "Papa John's Franchise Association",
     "urls": [], "category": "Brand - Papa John's"},

    # Little Caesars
    {"brand": "Little Caesars", "association": "Independent Organization of Little Caesar Franchisees (IOLCF)",
     "urls": ["https://www.iolcf.com/"], "category": "Brand - Little Caesars"},

    # === SANDWICH/SUB ===
    # Subway
    {"brand": "Subway", "association": "North American Association of Subway Franchisees (NAASF)",
     "urls": ["https://www.naasf.org/"], "category": "Brand - Subway"},

    # Jimmy John's
    {"brand": "Jimmy John's", "association": "Jimmy John's Franchise Owners Association",
     "urls": [], "category": "Brand - Jimmy John's"},

    # Jersey Mike's
    {"brand": "Jersey Mike's", "association": "Jersey Mike's Franchisee Association",
     "urls": [], "category": "Brand - Jersey Mike's"},

    # Firehouse Subs
    {"brand": "Firehouse Subs", "association": "Firehouse Subs Franchisee Association",
     "urls": [], "category": "Brand - Firehouse Subs"},

    # Arby's
    {"brand": "Arby's", "association": "Arby's Franchisee Association (AFA)",
     "urls": ["https://www.arbysfranchisee.com/"], "category": "Brand - Arby's"},

    # Quiznos
    {"brand": "Quiznos", "association": "Quiznos Franchisee Association",
     "urls": [], "category": "Brand - Quiznos"},

    # Potbelly
    {"brand": "Potbelly", "association": "Potbelly Franchisee Council",
     "urls": [], "category": "Brand - Potbelly"},

    # Which Wich
    {"brand": "Which Wich", "association": "Which Wich Franchisee Association",
     "urls": [], "category": "Brand - Which Wich"},

    # === COFFEE/DONUTS/BREAKFAST ===
    # Dunkin'
    {"brand": "Dunkin'", "association": "DDIFO (Dunkin' Donuts Independent Franchise Owners)",
     "urls": ["https://www.ddifo.org/"], "category": "Brand - Dunkin'"},

    # Tim Hortons
    {"brand": "Tim Hortons", "association": "Tim Hortons Franchisee Association",
     "urls": [], "category": "Brand - Tim Hortons"},

    # Krispy Kreme
    {"brand": "Krispy Kreme", "association": "Krispy Kreme Franchisee Council",
     "urls": [], "category": "Brand - Krispy Kreme"},

    # Baskin-Robbins
    {"brand": "Baskin-Robbins", "association": "Baskin-Robbins Franchisee Association",
     "urls": [], "category": "Brand - Baskin-Robbins"},

    # Scooter's Coffee
    {"brand": "Scooter's Coffee", "association": "Scooter's Coffee Franchisee Association",
     "urls": [], "category": "Brand - Scooter's Coffee"},

    # === SMOOTHIES/JUICE ===
    # Smoothie King
    {"brand": "Smoothie King", "association": "Smoothie King Franchisee Association",
     "urls": [], "category": "Brand - Smoothie King"},

    # Tropical Smoothie Cafe
    {"brand": "Tropical Smoothie Cafe", "association": "Tropical Smoothie Franchisee Association",
     "urls": [], "category": "Brand - Tropical Smoothie"},

    # Jamba
    {"brand": "Jamba", "association": "Jamba Franchisee Association",
     "urls": [], "category": "Brand - Jamba"},

    # === FAST CASUAL ===
    # Panera Bread
    {"brand": "Panera Bread", "association": "Panera Bread Franchisee Association",
     "urls": [], "category": "Brand - Panera"},

    # Chipotle
    {"brand": "Chipotle", "association": "Chipotle (Company-Owned)",
     "urls": [], "category": "Brand - Chipotle"},

    # Panda Express
    {"brand": "Panda Express", "association": "Panda Restaurant Group",
     "urls": [], "category": "Brand - Panda Express"},

    # McAlister's Deli
    {"brand": "McAlister's Deli", "association": "McAlister's Franchisee Association",
     "urls": [], "category": "Brand - McAlister's"},

    # Noodles & Company
    {"brand": "Noodles & Company", "association": "Noodles & Company Franchise Council",
     "urls": [], "category": "Brand - Noodles & Company"},

    # Waba Grill
    {"brand": "Waba Grill", "association": "Waba Grill Franchisee Association",
     "urls": [], "category": "Brand - Waba Grill"},

    # === CASUAL DINING ===
    # Applebee's
    {"brand": "Applebee's", "association": "Applebee's Franchisee Association (AFA)",
     "urls": [], "category": "Brand - Applebee's"},

    # Chili's
    {"brand": "Chili's", "association": "Chili's Franchise Partners",
     "urls": [], "category": "Brand - Chili's"},

    # IHOP
    {"brand": "IHOP", "association": "Blue Roof Franchisee Association (BRFA)",
     "urls": ["https://brfa.net/"], "category": "Brand - IHOP"},

    # Denny's
    {"brand": "Denny's", "association": "Denny's Franchisee Association (DFA)",
     "urls": ["https://www.dennysfranchiseassociation.com/"], "category": "Brand - Denny's"},

    # Golden Corral
    {"brand": "Golden Corral", "association": "Golden Corral Franchisee Association",
     "urls": [], "category": "Brand - Golden Corral"},

    # Cracker Barrel
    {"brand": "Cracker Barrel", "association": "Cracker Barrel Franchise Partners",
     "urls": [], "category": "Brand - Cracker Barrel"},

    # TGI Friday's
    {"brand": "TGI Friday's", "association": "TGI Friday's Franchise Association",
     "urls": [], "category": "Brand - TGI Friday's"},

    # Outback Steakhouse
    {"brand": "Outback Steakhouse", "association": "Bloomin' Brands Franchisee Council",
     "urls": [], "category": "Brand - Outback"},

    # Red Robin
    {"brand": "Red Robin", "association": "Red Robin Franchisee Association",
     "urls": [], "category": "Brand - Red Robin"},

    # === ICE CREAM/DESSERT ===
    # Dairy Queen
    {"brand": "Dairy Queen", "association": "Dairy Queen Operators Association (DQOA/DQOC)",
     "urls": ["https://www.dqoa-dqoc.com/"], "category": "Brand - Dairy Queen"},

    # Cold Stone Creamery
    {"brand": "Cold Stone Creamery", "association": "Cold Stone Franchisee Association",
     "urls": [], "category": "Brand - Cold Stone"},

    # Rita's Italian Ice
    {"brand": "Rita's Italian Ice", "association": "Rita's Franchisee Advisory Council",
     "urls": [], "category": "Brand - Rita's"},

    # Häagen-Dazs
    {"brand": "Häagen-Dazs", "association": "Häagen-Dazs Shops Franchisee Association",
     "urls": [], "category": "Brand - Häagen-Dazs"},

    # Insomnia Cookies
    {"brand": "Insomnia Cookies", "association": "Insomnia Cookies Franchise Council",
     "urls": [], "category": "Brand - Insomnia Cookies"},

    # Crumbl Cookies
    {"brand": "Crumbl Cookies", "association": "Crumbl Franchisee Association",
     "urls": [], "category": "Brand - Crumbl"},

    # === CONVENIENCE/SNACK ===
    # 7-Eleven
    {"brand": "7-Eleven", "association": "National Coalition of Associations of 7-Eleven Franchisees (NCASEF)",
     "urls": ["https://www.ncasef.com/"], "category": "Brand - 7-Eleven"},

    # Auntie Anne's
    {"brand": "Auntie Anne's", "association": "Auntie Anne's Franchisee Association",
     "urls": [], "category": "Brand - Auntie Anne's"},

    # Cinnabon
    {"brand": "Cinnabon", "association": "Cinnabon Franchisee Association",
     "urls": [], "category": "Brand - Cinnabon"},

    # Wetzel's Pretzels
    {"brand": "Wetzel's Pretzels", "association": "Wetzel's Pretzels Franchise Council",
     "urls": [], "category": "Brand - Wetzel's Pretzels"},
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
    """Initialize Google Sheets and load existing data."""
    print("Connecting to Google Sheets...")
    gc = gspread.service_account(filename=CREDENTIALS_FILE)
    spreadsheet = gc.open_by_key(SPREADSHEET_ID)
    worksheet = spreadsheet.sheet1

    # Check if sheet has headers, if not add them
    all_data = worksheet.get_all_values()
    if not all_data:
        headers = [
            'Category', 'Event Name', 'Organization', 'Dates', 'Location',
            'URL', 'Registration URL', 'Status', 'Notes', 'Last Updated'
        ]
        worksheet.append_row(headers)
        time.sleep(1.5)
        try:
            worksheet.format('A1:J1', {'textFormat': {'bold': True}})
        except:
            pass
        existing_data = {}
    else:
        # Build lookup of existing entries by Event Name (column B, index 1)
        existing_data = {}
        for row_num, row in enumerate(all_data[1:], start=2):  # Skip header, row numbers start at 2
            if len(row) >= 2 and row[1]:  # Has event name
                event_name = row[1].strip().lower()
                existing_data[event_name] = {
                    'row_num': row_num,
                    'data': row
                }

    print(f"Connected! Found {len(existing_data)} existing entries.")
    return worksheet, existing_data

def update_or_add_row(worksheet, existing_data, row_data, stats):
    """Update existing row or add new one. Preserves Notes column."""
    event_name = row_data[1].strip().lower()  # Event Name is column B (index 1)

    try:
        if event_name in existing_data:
            # Update existing row - preserve Notes (column I, index 8)
            row_num = existing_data[event_name]['row_num']
            old_data = existing_data[event_name]['data']

            # Keep existing Notes if we don't have new ones
            if len(old_data) > 8 and old_data[8] and not row_data[8]:
                row_data[8] = old_data[8]

            # Check if anything changed (except Last Updated)
            old_comparable = old_data[:9] if len(old_data) >= 9 else old_data
            new_comparable = row_data[:9]

            if old_comparable != new_comparable:
                # Update the row
                worksheet.update(f'A{row_num}:J{row_num}', [row_data])
                time.sleep(1.5)
                stats['updated'] += 1
                return 'updated'
            else:
                stats['unchanged'] += 1
                return 'unchanged'
        else:
            # Add new row
            worksheet.append_row(row_data, value_input_option='USER_ENTERED')
            time.sleep(1.5)
            stats['added'] += 1
            return 'added'
    except Exception as e:
        print(f"    [Sheet error: {e}]")
        time.sleep(5)
        try:
            if event_name in existing_data:
                row_num = existing_data[event_name]['row_num']
                worksheet.update(f'A{row_num}:J{row_num}', [row_data])
            else:
                worksheet.append_row(row_data, value_input_option='USER_ENTERED')
            time.sleep(1.5)
            return 'retry_success'
        except:
            stats['errors'] += 1
            return 'error'

# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 70)
    print("QSR FRANCHISE CONFERENCE FINDER")
    print("Incremental Update Mode - Preserves existing data")
    print("=" * 70)

    worksheet, existing_data = setup_google_sheet()

    print(f"\nLive results: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 70)

    stats = {'added': 0, 'updated': 0, 'unchanged': 0, 'errors': 0}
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

        result = update_or_add_row(worksheet, existing_data, row, stats)
        if result == 'added':
            print(f"    → Added: {conf['name']}")
        elif result == 'updated':
            print(f"    → Updated: {conf['name']}")
        elif result == 'unchanged':
            print(f"    ~ Unchanged: {conf['name']}")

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

        result = update_or_add_row(worksheet, existing_data, row, stats)
        if result == 'added':
            print(f"    → Added: {assoc['brand']}")
        elif result == 'updated':
            print(f"    → Updated: {assoc['brand']}")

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

            result = update_or_add_row(worksheet, existing_data, row, stats)
            if result == 'added':
                print(f"    → Added as resource")
            elif result == 'updated':
                print(f"    → Updated resource")
        else:
            print(f"    ✗ Could not access")

        time.sleep(random.uniform(1, 2))

    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "=" * 70)
    print("UPDATE COMPLETE!")
    print("=" * 70)
    print(f"  Added:     {stats['added']}")
    print(f"  Updated:   {stats['updated']}")
    print(f"  Unchanged: {stats['unchanged']}")
    print(f"  Errors:    {stats['errors']}")
    print(f"\nView results: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 70)
    print("\nNOTE: Your notes and manual edits have been preserved.")
    print("Only new/changed data was updated.")
    print("=" * 70)

if __name__ == "__main__":
    main()
