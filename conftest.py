"""Shared Selenium setup: one headless Chrome browser for the whole test run."""
import os
import time
import uuid

import pytest
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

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


def click_and_wait_reload(driver, element):
    """Click a submit button and wait until the NEW page has fully loaded."""
    driver.execute_script("window.__oldPage = true;")   # mark the current page
    element.click()

    def new_page_ready(drv):
        try:
            return drv.execute_script(
                "return window.__oldPage !== true && document.readyState === 'complete'"
                " && document.getElementById('record-count') !== null;")
        except WebDriverException:
            return False                                 # page is changing - check again
    WebDriverWait(driver, 20, poll_frequency=0.2).until(new_page_ready)


def add_student(driver, base_url, name, roll_no, course):
    open_home(driver, base_url)
    driver.find_element(By.ID, "name").send_keys(name)
    driver.find_element(By.ID, "roll_no").send_keys(roll_no)
    driver.find_element(By.ID, "course").send_keys(course)
    click_and_wait_reload(driver, driver.find_element(By.ID, "save-btn"))


def rows(driver):
    return driver.find_elements(By.CSS_SELECTOR, "#records tr.record-row")


def find_row(driver, text):
    """Return the table row that contains `text` (one direct lookup), or None."""
    xpath = "//table[@id='records']//tr[contains(@class,'record-row')][contains(., %s)]" % xpath_literal(text)
    driver.implicitly_wait(0)          # answer at once, even when the row is not there
    try:
        found = driver.find_elements(By.XPATH, xpath)
    finally:
        driver.implicitly_wait(5)
    return found[0] if found else None


def xpath_literal(text):
    if "'" not in text:
        return "'%s'" % text
    if '"' not in text:
        return '"%s"' % text
    parts = text.split("'")
    return "concat(" + ", \"'\", ".join("'%s'" % p for p in parts) + ")"


def delete_rows_with_text(driver, base_url, text):
    """Delete every row containing `text`. Retries, so cleanup never breaks a test run."""
    for _ in range(20):
        try:
            open_home(driver, base_url)
            row = find_row(driver, text)
            if row is None:
                return
            click_and_wait_reload(driver, row.find_element(By.CSS_SELECTOR, "button.del"))
        except WebDriverException:
            time.sleep(1)      # page was reloading - try again
