from datetime import date, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def test_create_event_e2e():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=options)

    try:
        driver.get("http://localhost:8080/index.html")
        assert "Event Manager" in driver.title

        driver.get("http://localhost:8080/create-event.html")
        driver.find_element(By.ID, "title").send_keys("Selenium Test Event")
        driver.find_element(By.ID, "description").send_keys("E2E test")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "date"),
            (date.today() + timedelta(days=10)).isoformat(),
        )
        driver.find_element(By.ID, "location").send_keys("Constantine")
        driver.find_element(By.ID, "capacity").send_keys("50")
        driver.find_element(By.ID, "submit-btn").click()

        WebDriverWait(driver, 10).until(EC.url_contains("event-details.html?id="))
        assert "Event Details" in driver.title
    finally:
        driver.quit()
