import requests
from bs4 import BeautifulSoup
import re
import concurrent.futures
from supabase_client import supabase
import urllib3
import time

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Standard User-Agent to avoid simple blocks
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Cache-Control': 'max-age=0'
}

# Common dummy / false-positive emails to ignore
DUMMY_EMAILS = {
    'you@company.com', 'name@email.com', 'example@example.com', 
    'admin@example.com', 'info@example.com', 'yourname@domain.com',
    'sales@company.com', 'support@company.com', 'mail@company.com',
    'you@example.com', 'user@example.com', 'test@test.com'
}

BLACKLIST_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.css', '.js', '.svg', '.webp', '.pdf', '.docx', '.eps', '.woff', '.ttf')

# Keywords that indicate a recruitment-related email (high priority)
HR_KEYWORDS = ['career', 'hr', 'job', 'intern', 'recruit', 'people', 'talent', 'vacancy', 'hiring', 'join']

def get_emails_from_text(text):
    """Extract emails using regex from text, filtering noise and dummies."""
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    
    filtered = [
        e for e in emails 
        if not e.lower().endswith(BLACKLIST_EXT) and e.lower() not in DUMMY_EMAILS
    ]
    
    def score(email):
        email_lower = email.lower()
        if any(kw in email_lower for kw in HR_KEYWORDS):
            return 3
        if 'hello@' in email_lower or 'contact@' in email_lower:
            return 1
        if 'info@' in email_lower or 'sales@' in email_lower or 'support@' in email_lower or 'noreply@' in email_lower:
            return 0
        return 2
    
    return sorted(list(set(filtered)), key=score, reverse=True)

def find_email_on_website(url):
    """
    Deep-crawl a company website searching for HR/career emails.
    Priority: career/hr pages > contact/about pages > homepage.
    """
    if not url or not url.startswith('http'):
        return None
    
    s = requests.Session()
    s.headers.update(HEADERS)
    
    try:
        response = s.get(url, timeout=15, verify=False, allow_redirects=True)
        if response.status_code != 200:
            return None
            
        homepage_emails = get_emails_from_text(response.text)
        
        # If we find a high-priority recruitment email on homepage, take it immediately
        for email in homepage_emails:
            if any(kw in email.lower() for kw in HR_KEYWORDS):
                return email
            
        # Extract links from the page
        soup = BeautifulSoup(response.text, 'html.parser')
        career_links = []
        general_links = []
        
        from urllib.parse import urljoin
        for a in soup.find_all('a', href=True):
            href = a['href'].lower()
            text = a.get_text().lower()
            full_url = urljoin(url, a['href'])
            
            # Skip external links, social media, etc.
            if 'javascript:' in href or 'mailto:' in href or '#' == href:
                continue
            
            if any(kw in href or kw in text for kw in ['career', 'job', 'hr', 'join', 'vacancy', 'recruit', 'work-with-us', 'life-at']):
                career_links.append(full_url)
            elif any(kw in href or kw in text for kw in ['contact', 'about', 'reach', 'get-in-touch']):
                general_links.append(full_url)
        
        # Search Career links first (max 3)
        all_found = list(homepage_emails)
        for link in list(set(career_links))[:3]:
            try:
                res = s.get(link, timeout=12, verify=False)
                if res.status_code == 200:
                    pg_emails = get_emails_from_text(res.text)
                    all_found.extend(pg_emails)
                    for email in pg_emails:
                        if any(kw in email.lower() for kw in HR_KEYWORDS):
                            return email
            except:
                continue
        
        # Then search Contact / About pages (max 2)
        for link in list(set(general_links))[:2]:
            try:
                res = s.get(link, timeout=12, verify=False)
                if res.status_code == 200:
                    pg_emails = get_emails_from_text(res.text)
                    all_found.extend(pg_emails)
            except:
                continue
                
        # Fallback: return the best scoring email from everything we found
        final_list = sorted(list(set(all_found)), key=lambda e: (
            3 if any(kw in e.lower() for kw in HR_KEYWORDS) else (
                1 if any(kw in e.lower() for kw in ['hello', 'contact', 'reach']) else (
                    0 if any(kw in e.lower() for kw in ['info', 'sales', 'support', 'noreply']) else 2
                )
            )
        ), reverse=True)
        
        return final_list[0] if final_list else None
                
    except Exception as e:
        pass
        
    return None


# ========== INFOPARK SCRAPER ==========
def scrape_infopark():
    """
    Deep scrape Infopark: 
    1. Crawl all 10 listing pages to get company names + profile IDs
    2. Visit each profile page to extract the real website URL
    """
    print("[SCRAPER] === Starting Infopark Deep Scrape ===")
    all_companies = []
    
    for page in range(1, 11):
        url = f"https://infopark.in/companies/company?page={page}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            if response.status_code != 200: 
                print(f"[SCRAPER] Page {page} returned {response.status_code}, stopping.")
                break
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Each company has an h5 with name, and a "Company Profile" link with the ID
            company_blocks = soup.select('.company-con-deatil .compy')
            
            for block in company_blocks:
                name_tag = block.select_one('h5')
                if not name_tag:
                    continue
                name = name_tag.get_text(strip=True)
                
                # Find the profile link to get the ID
                profile_link = None
                for a in block.find_all('a', href=True):
                    if '/companies/profile/' in a['href']:
                        profile_link = a['href']
                        break
                
                # Also try to find a website link directly on the listing
                web_div = block.select_one('.web')
                website = None
                if web_div:
                    web_text = web_div.get_text(strip=True)
                    if web_text and '.' in web_text:
                        website = web_text
                        if not website.startswith('http'):
                            website = 'http://' + website
                
                all_companies.append({
                    'name': name, 
                    'website': website, 
                    'profile_url': f"https://infopark.in{profile_link}" if profile_link else None,
                    'source': 'Infopark'
                })
                
            print(f"[SCRAPER] Infopark Page {page}: Found {len(company_blocks)} companies")
        except Exception as e:
            print(f"[SCRAPER] Infopark Page {page} error: {e}")
            break
    
    print(f"[SCRAPER] Infopark listing done. {len(all_companies)} total found.")
    
    # Phase 2: Visit profile pages to get real website URLs for companies
    # that don't have them yet
    missing_count = sum(1 for c in all_companies if not c.get('website'))
    print(f"[SCRAPER] {missing_count} companies missing websites. Fetching profiles...")
    
    for i, company in enumerate(all_companies):
        if company.get('website') or not company.get('profile_url'):
            continue
        try:
            res = requests.get(company['profile_url'], headers=HEADERS, timeout=15, verify=False)
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                # The profile page has links like: [www.2hatslogic.com](http://www.2hatslogic.com)
                # Look for the website link near the company name
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    text = a.get_text(strip=True)
                    # Skip Infopark internal links
                    if 'infopark.in' in href:
                        continue
                    if href.startswith('http') and '.' in text and 'infopark' not in text.lower():
                        company['website'] = href
                        break
            time.sleep(0.3)  # Be polite
        except:
            continue
    
    return all_companies

# ========== SMARTCITY SCRAPER ==========
def scrape_smartcity():
    """
    Deep scrape SmartCity Kochi:
    Scrape all category pages + the 'all' page for maximum coverage.
    """
    print("[SCRAPER] === Starting SmartCity Deep Scrape ===")
    all_companies = []
    
    # Use the "all" page plus individual category pages
    urls = [
        'https://smartcity-kochi.in/companies/all/',
        'https://smartcity-kochi.in/companies/it-ites/',
        'https://smartcity-kochi.in/companies/financial/',
        'https://smartcity-kochi.in/companies/educational/',
        'https://smartcity-kochi.in/companies/r-d/',
        'https://smartcity-kochi.in/companies/ict/',
        'https://smartcity-kochi.in/companies/food-beverages/',
    ]
    
    seen_names = set()
    
    for url in urls:
        try:
            response = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            if response.status_code != 200: 
                continue
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # SmartCity uses h2 headings with anchor links for company names
            # and "DETAILS" buttons with the website URL
            teasers = soup.select('.vcex-module.vcex-teaser')
            
            for teaser in teasers:
                name_tag = teaser.select_one('.vcex-teaser-heading a')
                detail_link = teaser.select_one('.vcex-button')
                
                if name_tag:
                    name = name_tag.get_text(strip=True)
                    if name in seen_names:
                        continue
                    seen_names.add(name)
                    
                    # Get website: prefer DETAILS button, fallback to heading link
                    website = None
                    if detail_link and detail_link.has_attr('href'):
                        href = detail_link['href']
                        if 'smartcity-kochi.in' not in href:
                            website = href
                    
                    if not website and name_tag.has_attr('href'):
                        href = name_tag['href']
                        if 'smartcity-kochi.in' not in href:
                            website = href
                    
                    all_companies.append({
                        'name': name, 
                        'website': website, 
                        'source': 'SmartCity'
                    })
            
            cat_name = url.split('/')[-2]
            print(f"[SCRAPER] SmartCity {cat_name}: Found {len(teasers)} entries")
        except Exception as e:
            print(f"[SCRAPER] SmartCity {url} error: {e}")
    
    print(f"[SCRAPER] SmartCity done. {len(all_companies)} unique companies found.")
    return all_companies


# ========== COMPANY PROCESSING ==========
def process_company(company):
    """Find the email address for a company and upsert to the database."""
    name = company['name']
    website = company.get('website')
    
    for attempt in range(3):
        try:
            # Check if already exists in DB with a valid email
            existing = supabase.table('companies').select('*').eq('name', name).execute()
            existing_email = existing.data[0].get('email') if existing.data else None
            
            if existing_email and existing_email.lower() not in DUMMY_EMAILS:
                return None  # Already has a good email, skip
                
            email = find_email_on_website(website) if website else None
            
            if email and email.lower() not in DUMMY_EMAILS:
                print(f"[SUCCESS] {name}: {email}")
                return {
                    'name': name,
                    'website': website,
                    'email': email,
                    'domain': 'Kochi IT'
                }
            else:
                print(f"[INFO] No email found for {name}")
            break
        except Exception as e:
            if "10035" in str(e) and attempt < 2:
                time.sleep(1)
                continue
            print(f"[ERROR] {name}: {e}")
            break
        
    return None

def run_scraper_task():
    """Main task to run scraping and upload results."""
    if not supabase:
        return False, "Supabase Client not configured."
        
    # 1. Scrape both directories
    infopark_list = scrape_infopark()
    smartcity_list = scrape_smartcity()
    all_raw = infopark_list + smartcity_list
    
    # Deduplicate by name
    unique_companies = {c['name']: c for c in all_raw}.values()
    total = len(list(unique_companies))
    print(f"[SCRAPER] Total unique companies: {total}. Starting email search...")
    
    # 2. Insert ALL companies first (even without emails) so users can see the full list
    for company in unique_companies:
        try:
            supabase.table('companies').upsert({
                'name': company['name'],
                'website': company.get('website'),
                'domain': 'Kochi IT'
            }, on_conflict='name').execute()
        except:
            pass
    
    print(f"[SCRAPER] Inserted/updated {total} companies. Now searching for emails...")
    
    # 3. Find emails concurrently (only for companies with websites)
    companies_with_sites = [c for c in unique_companies if c.get('website')]
    processed_results = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        future_to_company = {executor.submit(process_company, c): c for c in companies_with_sites}
        for future in concurrent.futures.as_completed(future_to_company):
            try:
                res = future.result()
                if res:
                    processed_results.append(res)
                    supabase.table('companies').upsert(res, on_conflict='name').execute()
            except Exception as e:
                print(f"[ERROR] Future: {e}")
                    
    return True, f"Scraping completed. {total} companies listed, {len(processed_results)} with emails."

if __name__ == "__main__":
    run_scraper_task()
