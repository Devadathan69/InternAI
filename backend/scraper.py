import requests
from bs4 import BeautifulSoup
import re
import concurrent.futures
from supabase_client import supabase
import urllib3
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

def get_emails_from_text(text):
    """Extract emails using regex from text, filtering noise and dummies."""
    # Strict regex for actual emails
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    
    # Filter out common false positives and dummy template emails
    blacklist_ext = ('.png', '.jpg', '.jpeg', '.gif', '.css', '.js', '.svg', '.webp', '.pdf', '.docx', '.eps')
    dummy_emails = [
        'you@company.com', 'name@email.com', 'example@example.com', 
        'admin@example.com', 'info@example.com', 'yourname@domain.com',
        'sales@company.com', 'support@company.com', 'mail@company.com'
    ]
    
    filtered = [
        e for e in emails 
        if not e.lower().endswith(blacklist_ext) and e.lower() not in dummy_emails
    ]
    
    # Prioritize recruitment-focused keywords
    pri_keywords = ['career', 'hr', 'job', 'intern', 'recruit', 'people', 'talent', 'vacancy']
    
    def score(email):
        email_lower = email.lower()
        if any(kw in email_lower for kw in pri_keywords):
            return 3
        if 'hello@' in email_lower or 'contact@' in email_lower:
            return 1
        if 'info@' in email_lower or 'sales@' in email_lower:
            return 0
        return 2
    
    # Sort by priority score (descending)
    return sorted(list(set(filtered)), key=score, reverse=True)

def find_email_on_website(url):
    """
    Search homepage and deep-crawl career pages, prioritizing recruitment contacts.
    """
    if not url or not url.startswith('http'):
        return None
    
    # Create thread-local session for safety
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
    }
    s = requests.Session()
    s.headers.update(headers)
    
    try:
        # Check homepage
        response = s.get(url, timeout=15, verify=False)
        if response.status_code != 200:
            return None
            
        homepage_emails = get_emails_from_text(response.text)
        
        # If we find a high-priority recruitment email on homepage, take it immediately
        for email in homepage_emails:
            if any(kw in email.lower() for kw in ['career', 'hr', 'job', 'intern', 'recruit']):
                return email
            
        # Extract links
        soup = BeautifulSoup(response.text, 'html.parser')
        career_links = []
        general_links = []
        
        for a in soup.find_all('a', href=True):
            href = a['href'].lower()
            text = a.get_text().lower()
            from urllib.parse import urljoin
            full_url = urljoin(url, a['href'])
            
            if any(kw in href or kw in text for kw in ['career', 'job', 'hr', 'join', 'vacancy', 'recruit', 'work']):
                career_links.append(full_url)
            elif any(kw in href or kw in text for kw in ['contact', 'about', 'reach']):
                general_links.append(full_url)
        
        # Search Career links first
        all_found = homepage_emails
        for link in list(set(career_links))[:3]:
            try:
                res = s.get(link, timeout=12, verify=False)
                if res.status_code == 200:
                    pg_emails = get_emails_from_text(res.text)
                    all_found.extend(pg_emails)
                    for email in pg_emails:
                        if any(kw in email.lower() for kw in ['career', 'hr', 'job', 'intern']):
                            return email
            except:
                continue
                
        # Fallback to the best overall
        final_list = sorted(list(set(all_found)), key=lambda e: (
            3 if any(kw in e.lower() for kw in ['career', 'hr', 'job', 'intern']) else (
                1 if any(kw in e.lower() for kw in ['hello', 'contact', 'reach']) else (
                    0 if any(kw in e.lower() for kw in ['info', 'sales', 'support']) else 2
                )
            )
        ), reverse=True)
        
        return final_list[0] if final_list else None
                
    except Exception as e:
        # Silently fail for individual sites to keep the loop going
        pass
        
    return None

def scrape_infopark():
    print("Scraping Infopark...")
    all_companies = []
    # Infopark has 15+ pages now
    for page in range(1, 16):
        url = f"https://infopark.in/companies/company?page={page}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            if response.status_code != 200: break
                
            soup = BeautifulSoup(response.text, 'html.parser')
            company_divs = soup.select('.company-con-deatil .compy')
            
            for div in company_divs:
                name_tag = div.select_one('h5')
                web_div = div.select_one('.web')
                
                if name_tag:
                    name = name_tag.get_text(strip=True)
                    website = None
                    if web_div:
                        # Extract text and remove the globe icon/spaces
                        web_text = web_div.get_text(strip=True)
                        if web_text:
                            website = web_text
                            # Ensure it's a URL
                            if not website.startswith('http'):
                                website = 'http://' + website
                                
                    all_companies.append({'name': name, 'website': website, 'source': 'Infopark'})
            print(f"Scraped Infopark Page {page}...")
        except Exception as e:
            print(f"Infopark Page {page} error: {e}")
            break
            
    return all_companies

def scrape_smartcity():
    print("Scraping SmartCity...")
    all_companies = []
    # Categories for SmartCity
    categories = ['it-ites', 'financial', 'educational', 'consulting', 'retail-banking', 'research-and-development']
    
    for cat in categories:
        url = f"https://smartcity-kochi.in/companies/{cat}/"
        try:
            response = requests.get(url, headers=HEADERS, timeout=30, verify=False)
            if response.status_code != 200: continue
                
            soup = BeautifulSoup(response.text, 'html.parser')
            teasers = soup.select('.vcex-module.vcex-teaser')
            
            for teaser in teasers:
                name_tag = teaser.select_one('.vcex-teaser-heading a')
                web_tag = teaser.select_one('.vcex-button')
                
                if name_tag:
                    name = name_tag.get_text(strip=True)
                    website = web_tag['href'] if web_tag and web_tag.has_attr('href') else None
                    if not website and name_tag.has_attr('href'):
                        website = name_tag['href']
                        
                    all_companies.append({'name': name, 'website': website, 'source': 'SmartCity'})
            print(f"Scraped SmartCity {cat}...")
        except Exception as e:
            print(f"SmartCity {cat} error: {e}")
            
    return all_companies

import time

def process_company(company):
    """Attempt to find email and store in Supabase if found with retry logic."""
    name = company['name']
    website = company['website']
    
    dummy_emails = [
        'you@company.com', 'name@email.com', 'example@example.com', 
        'yourname@domain.com', 'you@example.com'
    ]
    
    for attempt in range(3):
        try:
            # Check if exists in DB
            existing = supabase.table('companies').select('*').eq('name', name).execute()
            existing_email = existing.data[0].get('email') if existing.data else None
            
            # If it exists and the email is valid (not dummy), skip it
            if existing_email and existing_email.lower() not in dummy_emails:
                return None
                
            email = find_email_on_website(website)
            
            if email and email.lower() not in dummy_emails:
                print(f"[SUCCESS] Found email for {name}: {email}")
                return {
                    'name': name,
                    'website': website,
                    'email': email,
                    'domain': 'Kochi IT'
                }
            else:
                print(f"[INFO] No valid email found for {name} ({website})")
            break # Success (none found or valid found)
        except Exception as e:
            if "10035" in str(e) and attempt < 2:
                time.sleep(1) # Wait and retry for socket issues
                continue
            print(f"Error processing {name}: {e}")
            break
        
    return None

def run_scraper_task():
    """Main task to run scraping and upload results."""
    if not supabase:
        return False, "Supabase Client not configured."
        
    # 1. Scrape lists
    infopark_list = scrape_infopark()
    smartcity_list = scrape_smartcity()
    all_raw = infopark_list + smartcity_list
    
    # Deduplicate by name
    unique_companies = {c['name']: c for c in all_raw}.values()
    print(f"Found {len(unique_companies)} unique companies. Starting email search...")
    
    # 2. Find emails concurrently for speed
    processed_results = []
    # Using 4 workers for multi-threaded safety with local sessions
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        future_to_company = {executor.submit(process_company, c): c for c in unique_companies}
        for future in concurrent.futures.as_completed(future_to_company):
            try:
                res = future.result()
                if res:
                    processed_results.append(res)
                    # Use upsert to update existing dummy records with better data
                    supabase.table('companies').upsert(res, on_conflict='name').execute()
            except Exception as e:
                print(f"Future error: {e}")
                    
    return True, f"Scraping completed. Found {len(processed_results)} companies with emails."
                    
    return True, f"Scraping completed. Found {len(processed_results)} companies with emails."

if __name__ == "__main__":
    # Test run
    run_scraper_task()
