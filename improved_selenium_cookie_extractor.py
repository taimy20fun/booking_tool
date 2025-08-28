import urllib3
urllib3.disable_warnings(urllib3.exceptions.NotOpenSSLWarning)

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import time
import requests
import json

def get_cookies_selenium(headless=False, timeout=30):
    """
    Extract cookies from the golf booking site using Selenium
    
    Args:
        headless (bool): Run in headless mode
        timeout (int): Maximum time to wait for page load
    
    Returns:
        tuple: (cookie_string, cookie_dict)
    """
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    if headless:
        chrome_options.add_argument("--headless")
    
    # Add realistic window size
    chrome_options.add_argument("--window-size=1920,1080")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        
        # Execute script to hide webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        print("Navigating to golf booking site...")
        driver.get("https://hardingparkspecialsa.ezlinksgolf.com/index.html")
        
        # Check if we hit Cloudflare challenge
        if "Checking your browser" in driver.page_source or "Just a moment" in driver.page_source:
            print("Cloudflare challenge detected. Waiting for completion...")
            
            # Wait for Cloudflare to complete (look for specific elements)
            try:
                WebDriverWait(driver, timeout).until(
                    lambda d: "Checking your browser" not in d.page_source and 
                             "Just a moment" not in d.page_source
                )
                print("Cloudflare challenge completed!")
            except TimeoutException:
                print("Warning: Cloudflare challenge may not have completed")
        
        # Wait a bit more for the page to fully load
        time.sleep(5)
        
        # Try to find booking-related elements to ensure page is loaded
        try:
            # Look for common booking elements (adjust selectors as needed)
            WebDriverWait(driver, 10).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            print("Page fully loaded!")
        except TimeoutException:
            print("Warning: Page may not have fully loaded")
        
        # Get all cookies
        cookies = driver.get_cookies()
        
        if not cookies:
            print("Warning: No cookies found!")
            return None, None
        
        print(f"Found {len(cookies)} cookies")
        
        # Print important cookies for debugging
        important_cookies = ['cf_clearance', '__cf_bm', 'EZBookPro.SessionId', '_cfuvid']
        for cookie_name in important_cookies:
            cookie_found = next((c for c in cookies if c['name'] == cookie_name), None)
            if cookie_found:
                print(f"✓ Found {cookie_name}")
            else:
                print(f"✗ Missing {cookie_name}")
        
        # Create cookie dictionary
        cookie_dict = {cookie['name']: cookie['value'] for cookie in cookies}
        
        # Format for requests
        cookie_string = '; '.join([f"{name}={value}" for name, value in cookie_dict.items()])
        
        return cookie_string, cookie_dict
        
    except WebDriverException as e:
        print(f"WebDriver error: {e}")
        return None, None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None, None
    finally:
        try:
            driver.quit()
        except:
            pass

def make_api_request(cookie_string, date="08/28/2025", players=2):
    """
    Make the golf booking API request with extracted cookies
    """
    if not cookie_string:
        print("No cookies available for API request")
        return None
    
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "no-cache",
        "Content-Type": "application/json; charset=utf-8",
        "DNT": "1",
        "Origin": "https://hardingparkspecialsa.ezlinksgolf.com",
        "Pragma": "no-cache",
        "Priority": "u=1, i",
        "Referer": "https://hardingparkspecialsa.ezlinksgolf.com/index.html",
        "Sec-CH-UA": '"Not)A;Brand";v="99", "Google Chrome";v="127", "Chromium";v="127"',
        "Sec-CH-UA-Mobile": "?0",
        "Sec-CH-UA-Platform": '"macOS"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
        "X-Requested-With": "XMLHttpRequest",
        "Cookie": cookie_string
    }
    
    payload = {
        "p01": [6000, 5999],
        "p02": date,
        "p03": "5:00 AM",
        "p04": "7:00 PM",
        "p05": 0,
        "p06": players,
        "p07": False
    }
    
    try:
        print(f"Making API request for {players} players on {date}...")
        response = requests.post(
            "https://hardingparkspecialsa.ezlinksgolf.com/api/search/search",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        print(f"API Response Status: {response.status_code}")
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 403:
            print("403 Forbidden - Cookies may have expired or been detected")
            return None
        else:
            print(f"Unexpected status code: {response.status_code}")
            print(f"Response: {response.text[:200]}...")
            return None
            
    except requests.exceptions.Timeout:
        print("Request timed out")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Request error: {e}")
        return None
    except json.JSONDecodeError:
        print("Invalid JSON response")
        return None

def main():
    """
    Main function to extract cookies and make API request
    """
    print("Starting cookie extraction...")
    
    # Extract cookies (set headless=True for background operation)
    cookie_string, cookie_dict = get_cookies_selenium(headless=False, timeout=30)
    
    if cookie_string:
        print("\n✓ Cookies extracted successfully!")
        
        # Save cookies to file for reuse
        if cookie_dict:
            with open('golf_cookies.json', 'w') as f:
                json.dump(cookie_dict, f, indent=2)
            print("✓ Cookies saved to golf_cookies.json")
        
        # Make API request
        result = make_api_request(cookie_string)
        
        if result:
            print("\n✓ API request successful!")
            print(json.dumps(result, indent=2))
        else:
            print("\n✗ API request failed")
    else:
        print("\n✗ Failed to extract cookies")

if __name__ == "__main__":
    main()