"""Exercise real HTML forms and the live FastAPI/PostgreSQL server."""
import os
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect, sync_playwright

pytestmark = pytest.mark.e2e
PASSWORD = "OrbitSample8!"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        instance = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        yield instance
        instance.close()


@pytest.fixture
def page(browser, fastapi_server):
    context = browser.new_context(base_url=fastapi_server, viewport={"width": 1280, "height": 900})
    yield context.new_page()
    context.close()


@pytest.fixture
def account():
    name = "demo" + uuid4().hex[:10]
    return dict(first_name="Sam", last_name="Rivera", username=name,
                email=name + "@example.com", password=PASSWORD, confirm_password=PASSWORD)


def fill(page, fields):
    for name, value in fields.items():
        page.locator(f'[name="{name}"]').fill(value)


def capture(page, name):
    folder = Path("test-results")
    folder.mkdir(exist_ok=True)
    page.screenshot(path=folder / (name + ".png"), full_page=True)


def test_registration_success(page, account):
    page.goto("/register")
    fill(page, account)
    with page.expect_response("**/register") as response:
        page.get_by_role("button", name="Create account").click()
    assert response.value.status == 201
    expect(page.get_by_role("status")).to_contain_text("Registration successful")
    capture(page, "registration-success")
    page.get_by_role("link", name="Sign in").click()
    expect(page.get_by_role("heading")).to_have_text("Welcome back")


def test_login_and_authenticated_request(page, account):
    assert page.request.post("/register", data=account).status == 201
    page.goto("/login")
    fill(page, dict(email=account["email"], password=PASSWORD))
    capture(page, "login-form")
    with page.expect_response("**/login") as login, page.expect_response("**/calculations") as protected:
        page.get_by_role("button", name="Sign in").click()
    assert login.value.status == protected.value.status == 200
    expect(page.get_by_role("status")).to_contain_text("Login successful")
    assert page.evaluate("sessionStorage.getItem('orbit.access') !== null")
    capture(page, "login-success")
    page.reload()
    expect(page.get_by_role("status")).to_contain_text("Saved calculations: 0")
    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_role("heading")).to_have_text("Welcome back")
    assert page.evaluate("sessionStorage.getItem('orbit.access') === null")


@pytest.mark.parametrize("change,message", [
    (dict(password="Aa1!", confirm_password="Aa1!"), "at least 8"),
    (dict(email="bad-email"), "valid email"),
    (dict(confirm_password="Mismatch1!"), "do not match"),
    (dict(password="onlylowercase"), "uppercase"),
], ids=["short-password", "invalid-email", "confirmation", "weak-password"])
def test_registration_client_validation(page, account, change, message):
    page.goto("/register")
    submissions = []
    page.on("request", lambda req: submissions.append(req.url) if req.method == "POST" else None)
    fill(page, {**account, **change})
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_role("alert")).to_contain_text(message)
    assert not submissions
    if "at least" in message:
        capture(page, "registration-short-password")


def test_wrong_password(page, account):
    assert page.request.post("/register", data=account).status == 201
    page.goto("/login")
    fill(page, dict(email=account["email"], password="WrongPass1!"))
    with page.expect_response("**/login") as response:
        page.get_by_role("button", name="Sign in").click()
    assert response.value.status == 401
    expect(page.get_by_role("alert")).to_have_text("Invalid email or password.")
    assert page.evaluate("sessionStorage.getItem('orbit.access') === null")
    capture(page, "login-invalid")


def test_mobile_invalid_email(page):
    page.set_viewport_size({"width": 360, "height": 740})
    page.goto("/login")
    fill(page, {"email": "invalid", "password": PASSWORD})
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("alert")).to_contain_text("valid email")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_duplicate_account(page, account):
    assert page.request.post("/register", data=account).status == 201
    page.goto("/register")
    fill(page, account)
    page.get_by_role("button", name="Create account").click()
    expect(page.get_by_role("alert")).to_contain_text("already exists")


def test_dashboard_history_and_signout(page, account):
    page.goto("/dashboard")
    expect(page.get_by_role("heading", name="Welcome back")).to_be_visible()
    assert page.request.post("/register", data=account).status == 201
    fill(page, dict(email=account["email"], password=PASSWORD))
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/dashboard")
    page.get_by_label("Operation").select_option("division")
    page.locator('[name="inputs"]').fill("20, 4")
    page.get_by_role("button", name="Calculate").click()
    expect(page.get_by_role("listitem")).to_contain_text("20 ÷ 4 = 5")
    page.reload()
    expect(page.get_by_role("listitem")).to_contain_text("20 ÷ 4 = 5")
    capture(page, "dashboard-history")
    page.get_by_role("button", name="Delete").click()
    expect(page.get_by_role("status")).to_contain_text("Saved calculations: 0")
    expect(page.get_by_role("listitem")).to_have_count(0)
    page.get_by_role("button", name="Sign out").click()
    page.wait_for_url("**/login")
