"""Shared Selenium setup: one headless Chrome browser for the whole test run."""
import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By

BASE_URL = os.getenv("BASE_URL", "http://localhost").rstrip("/")


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def driver():
    opts = webdriver.ChromeOptions()
    opts.add_argument("--headless=new")           # no screen on the EC2 / Jenkins box
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1366,900")
    chrome_bin = os.getenv("CHROME_BIN")
    if chrome_bin:
        opts.binary_location = chrome_bin
    driver_path = os.getenv("CHROMEDRIVER")
    service = Service(driver_path) if driver_path else Service()
    drv = webdriver.Chrome(service=service, options=opts)
    drv.implicitly_wait(5)
    drv.set_page_load_timeout(30)
    yield drv
    drv.quit()


@pytest.fixture
def tag():
    """Unique text so each test can find (and later delete) its own rows."""
    return "SelTest-" + uuid.uuid4().hex[:8]


@pytest.fixture
def cleanup(driver, base_url):
    """Remembers test names and deletes those rows after the test (keeps the real DB clean)."""
    names = []
    yield names
    for name in names:
        delete_rows_with_text(driver, base_url, name)


# ---------- small helpers used by the tests ----------

def open_home(driver, base_url):
    driver.get(base_url + "/")
    return driver


def record_count(driver):
    return int(driver.find_element(By.ID, "record-count").text.strip())


def add_student(driver, base_url, name, roll_no, course):
    open_home(driver, base_url)
    driver.find_element(By.ID, "name").send_keys(name)
    driver.find_element(By.ID, "roll_no").send_keys(roll_no)
    driver.find_element(By.ID, "course").send_keys(course)
    driver.find_element(By.ID, "save-btn").click()
    driver.find_element(By.ID, "record-count")     # wait for the page to reload


def rows(driver):
    return driver.find_elements(By.CSS_SELECTOR, "#records tr.record-row")


def find_row(driver, text):
    for row in rows(driver):
        if text in row.text:
            return row
    return None


def delete_rows_with_text(driver, base_url, text):
    open_home(driver, base_url)
    for _ in range(20):
        row = find_row(driver, text)
        if row is None:
            return
        row.find_element(By.CSS_SELECTOR, "button.del").click()
        driver.find_element(By.ID, "record-count")
