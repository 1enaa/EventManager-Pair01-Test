"""End-to-end tests. They run only when E2E_BASE_URL is set."""
import json
import os
import uuid
from urllib.parse import quote
from urllib.request import urlopen

import pytest

BASE_URL = os.getenv("E2E_BASE_URL")
if not BASE_URL:
    pytest.skip("E2E_BASE_URL is not set", allow_module_level=True)

API_URL = os.getenv("E2E_API_URL", BASE_URL)

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    browser = webdriver.Chrome(options=options)
    yield browser
    browser.quit()


def test_catalog_title_and_header(driver):
    driver.get(f"{BASE_URL}/index.html")
    assert "Event" in driver.title
    assert "Event" in driver.find_element(By.TAG_NAME, "h1").text


def test_create_event_workflow(driver):
    title = f"DevOps Summit {uuid.uuid4().hex[:6]}"

    driver.get(f"{BASE_URL}/create-event.html")
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "location").send_keys("Constantine")
    driver.find_element(By.ID, "capacity").send_keys("150")
    driver.find_element(By.ID, "submit-btn").click()

    WebDriverWait(driver, 15).until(
        lambda d: "event-details" in d.current_url
        or d.find_elements(By.ID, "success-msg")
    )

    # Confirm through the API that the event was saved in PostgreSQL
    with urlopen(f"{API_URL}/events/?search={quote(title)}", timeout=10) as r:
        assert [event["title"] for event in json.load(r)] == [title]
