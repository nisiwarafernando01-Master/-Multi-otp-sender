import json
import time
from flask import Flask, request, jsonify
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

app = Flask(__name__)

# --- Load Configuration ---
def load_config():
    with open('sites.json', 'r') as f:
        return json.load(f)

CONFIG = load_config()

# --- Core Automation Function ---
def trigger_otp(site_key, phone_number):
    if site_key not in CONFIG:
        return {"status": "error", "message": "Site not configured"}

    site_config = CONFIG[site_key]
    url = site_config['url']
    phone_selector = site_config['phone_input_selector']
    submit_selector = site_config['submit_button_selector']

    # Setup Chrome options for headless mode
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    # For Kali, you might need to specify the path to chromedriver
    # service = Service(executable_path='/usr/bin/chromedriver') 
    # driver = webdriver.Chrome(service=service, options=chrome_options)
    driver = webdriver.Chrome(options=chrome_options)

    try:
        print(f"[*] Navigating to {url}")
        driver.get(url)

        wait = WebDriverWait(driver, 15)

        # Enter phone number
        print(f"[*] Entering phone number: {phone_number}")
        phone_field = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, phone_selector)))
        phone_field.send_keys(phone_number)

        # Click submit button
        print("[*] Clicking submit button...")
        submit_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, submit_selector)))
        submit_button.click()
        
        # Wait a moment for the request to be sent
        time.sleep(5)

        return {"status": "success", "message": f"OTP request likely sent to {phone_number} via {site_config['name']}"}

    except TimeoutException:
        return {"status": "error", "message": "Failed: A page element was not found in time. The website may have changed."}
    except Exception as e:
        return {"status": "error", "message": f"An error occurred: {str(e)}"}
    finally:
        driver.quit()

# --- API Endpoints ---
@app.route('/send_otp', methods=['POST'])
def send_otp_route():
    data = request.json
    site_key = data.get('site')
    phone_number = data.get('phone')

    if not site_key or not phone_number:
        return jsonify({"status": "error", "message": "Missing 'site' or 'phone' in request"}), 400

    result = trigger_otp(site_key, phone_number)
    if result['status'] == 'success':
        return jsonify(result), 200
    else:
        return jsonify(result), 500

@app.route('/sites', methods=['GET'])
def list_sites():
    return jsonify({"available_sites": list(CONFIG.keys())})

if __name__ == '__main__':
    # Run on all network interfaces so it can be accessed from other devices on the network
    app.run(host='0.0.0.0', port=5000, debug=True)