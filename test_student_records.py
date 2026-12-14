"""
Selenium test cases for the Student Records web app (Flask + MySQL).
CSC418 Assignment 3 - Part I. Runs in headless Chrome.
"""
import json
import time

from selenium.webdriver.common.by import By

from conftest import add_student, click_and_wait_reload, find_row, open_home, record_count, rows


# ---------- 1. Page loads and shows the right content ----------

def test_01_home_page_title(driver, base_url):
    """Browser tab title is 'Student Records'."""
    open_home(driver, base_url)
    assert driver.title == "Student Records"


def test_02_main_heading(driver, base_url):
    """Main heading on the page says 'Student Records'."""
    open_home(driver, base_url)
    assert driver.find_element(By.ID, "title").text == "Student Records"


def test_03_database_connected_message(driver, base_url):
    """Page shows that the web server is connected to MySQL."""
    open_home(driver, base_url)
    status = driver.find_element(By.ID, "db-status")
    assert status.text == "DB connected"
    assert "studentdb" in driver.find_element(By.CLASS_NAME, "meta").text


def test_04_form_has_three_inputs_with_placeholders(driver, base_url):
    """Add form has Name, Roll no and Course boxes with helpful placeholders."""
    open_home(driver, base_url)
    assert driver.find_element(By.ID, "name").get_attribute("placeholder") == "Full name"
    assert "Roll no" in driver.find_element(By.ID, "roll_no").get_attribute("placeholder")
    assert driver.find_element(By.ID, "course").get_attribute("placeholder") == "Course"


def test_05_form_fields_are_required(driver, base_url):
    """All three form boxes are marked as required."""
    open_home(driver, base_url)
    for field in ("name", "roll_no", "course"):
        assert driver.find_element(By.ID, field).get_attribute("required") is not None


def test_06_save_button_visible(driver, base_url):
    """Save button is shown and enabled."""
    open_home(driver, base_url)
    btn = driver.find_element(By.ID, "save-btn")
    assert btn.is_displayed() and btn.is_enabled()
    assert btn.text == "Save"


# ---------- 2. Create / read records (data goes to MySQL) ----------

def test_07_add_student_shows_in_table(driver, base_url, tag, cleanup):
    """Adding a student makes a new row with the same name, roll no and course."""
    cleanup.append(tag)
    add_student(driver, base_url, tag, "FA23-BDS-048", "DevOps")
    row = find_row(driver, tag)
    assert row is not None
    assert "FA23-BDS-048" in row.text and "DevOps" in row.text


def test_08_record_count_goes_up_after_add(driver, base_url, tag, cleanup):
    """Records counter at the top increases by 1 after adding."""
    cleanup.append(tag)
    open_home(driver, base_url)
    before = record_count(driver)
    add_student(driver, base_url, tag, "FA23-BDS-001", "Cloud")
    assert record_count(driver) == before + 1


def test_09_table_headers(driver, base_url, tag, cleanup):
    """Records table shows the correct column headings."""
    cleanup.append(tag)
    add_student(driver, base_url, tag, "FA23-BDS-002", "AI")
    headers = [th.text for th in driver.find_elements(By.CSS_SELECTOR, "#records th")]
    assert headers[:5] == ["#", "Name", "Roll no", "Course", "Added"]


def test_10_newest_record_is_first(driver, base_url, tag, cleanup):
    """Newest record appears at the top of the table."""
    first, second = tag + "-A", tag + "-B"
    cleanup.extend([first, second])
    add_student(driver, base_url, first, "FA23-BDS-003", "Maths")
    add_student(driver, base_url, second, "FA23-BDS-004", "Stats")
    assert second in rows(driver)[0].text


def test_11_record_still_there_after_reload(driver, base_url, tag, cleanup):
    """Saved data comes from the database, so it is still there after a page refresh."""
    cleanup.append(tag)
    add_student(driver, base_url, tag, "FA23-BDS-005", "Databases")
    driver.refresh()
    assert find_row(driver, tag) is not None


def test_12_every_row_has_delete_button(driver, base_url, tag, cleanup):
    """Each record row has its own Delete button."""
    cleanup.append(tag)
    add_student(driver, base_url, tag, "FA23-BDS-006", "Networks")
    all_rows = rows(driver)
    buttons = driver.find_elements(By.CSS_SELECTOR, "#records tr.record-row button.del")
    assert len(all_rows) > 0 and len(buttons) == len(all_rows)
    assert all(b.text == "Delete" for b in buttons)


# ---------- 3. Validation and security ----------

def test_13_empty_form_is_not_saved(driver, base_url):
    """Clicking Save with empty boxes does not add a record."""
    open_home(driver, base_url)
    before = record_count(driver)
    driver.find_element(By.ID, "save-btn").click()   # browser blocks this (required fields)
    open_home(driver, base_url)
    assert record_count(driver) == before


def test_14_spaces_only_rejected_by_server(driver, base_url):
    """Even if browser checks are removed, the server refuses blank (spaces only) values."""
    open_home(driver, base_url)
    before = record_count(driver)
    for field in ("name", "roll_no", "course"):
        el = driver.find_element(By.ID, field)
        driver.execute_script("arguments[0].removeAttribute('required')", el)
        el.send_keys("   ")
    click_and_wait_reload(driver, driver.find_element(By.ID, "save-btn"))
    open_home(driver, base_url)
    assert record_count(driver) == before


def test_15_html_is_escaped(driver, base_url, tag, cleanup):
    """HTML typed into a field is shown as plain text, not run as code (no XSS)."""
    name = tag + "<b>bold</b>"
    cleanup.append(tag)
    add_student(driver, base_url, name, "FA23-BDS-007", "Security")
    row = find_row(driver, tag)
    assert row is not None
    assert "<b>bold</b>" in row.text
    assert len(row.find_elements(By.TAG_NAME, "b")) == 0


# ---------- 4. Delete ----------

def test_16_delete_removes_record(driver, base_url, tag):
    """Delete button removes the record from the table and from the database."""
    add_student(driver, base_url, tag, "FA23-BDS-008", "Temp")
    before = record_count(driver)
    click_and_wait_reload(driver, find_row(driver, tag).find_element(By.CSS_SELECTOR, "button.del"))
    assert find_row(driver, tag) is None
    assert record_count(driver) == before - 1


# ---------- 5. Health endpoint and general checks ----------

def test_17_health_endpoint_reports_db_connected(driver, base_url):
    """/health returns JSON saying the app and database are OK."""
    driver.get(base_url + "/health")
    data = json.loads(driver.find_element(By.TAG_NAME, "body").text)
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_18_health_count_matches_page(driver, base_url):
    """Record count from /health is the same as the count shown on the page."""
    open_home(driver, base_url)
    shown = record_count(driver)
    driver.get(base_url + "/health")
    data = json.loads(driver.find_element(By.TAG_NAME, "body").text)
    assert data["records"] == shown


def test_19_unknown_page_gives_404(driver, base_url):
    """A page that does not exist shows 'Not Found'."""
    driver.get(base_url + "/this-page-does-not-exist")
    assert "Not Found" in driver.page_source


def test_20_page_loads_fast(driver, base_url):
    """Home page loads in under 3 seconds."""
    start = time.time()
    open_home(driver, base_url)
    driver.find_element(By.ID, "add-form")
    assert time.time() - start < 3
