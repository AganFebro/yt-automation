"""
Manual Authentication Helper to bypass Google's "This browser is not secure" error.
Usage:
1. Run this script.
2. A real Chrome window will open.
3. Log in to YouTube Studio.
4. Return to this terminal and press ENTER to save the auth file.
"""

from playwright.sync_api import sync_playwright
import time
import os

AUTH_FILE = "auth/yt_auth.json"

def run():
    print("Launching Chrome for manual authentication...")
    print("NOTE: You must have Google Chrome installed on your system.")
    
    with sync_playwright() as p:
        # Launch real Chrome (channel="chrome") 
        # Disable automation flags that trigger Google's security check
        browser = p.chromium.launch(
            headless=False,
            channel="chrome",  # Uses your installed Chrome
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars"
            ],
            ignore_default_args=["--enable-automation"]
        )
        
        # Create context
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        page = context.new_page()
        
        print("\n--- ACTION REQUIRED ---")
        print(f"1. Navigate to https://studio.youtube.com in the opened window.")
        print("2. Log in to your Google account.")
        print("3. Wait until you see the YouTube Studio dashboard.")
        print("4. Come back here and press ENTER to save the login session.")
        print("-----------------------")
        
        page.goto("https://stackoverflow.com") # Start on neutral page
        
        # specific navigation to youtube
        page.goto("https://studio.youtube.com")
        
        input("\nPress ENTER after you have successfully logged in...")
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)
        
        # Save storage state
        context.storage_state(path=AUTH_FILE)
        print(f"\nSUCCESS: Linked account saved to '{AUTH_FILE}'")
        print("You can now close the browser.")
        
        browser.close()

if __name__ == "__main__":
    run()
