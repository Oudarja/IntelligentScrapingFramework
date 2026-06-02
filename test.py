from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

print("Starting Chrome...")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install())
)

print("Chrome started successfully")

driver.quit()