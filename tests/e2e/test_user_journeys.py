# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""End-to-end tests: complete user journeys in a real browser (Playwright).

These tests check that the pieces work together from the user's point of
view: pages, forms, CSRF tokens, redirects, sessions, MFA, the CSP and the
responsive layout. Run them alone with:  pytest -m e2e
"""

import re

import pytest

from tests.conftest import PASSWORD, next_code

pytestmark = pytest.mark.e2e


def browser_login(page, base, app, person):
    page.goto(f"{base}/auth/login")
    page.fill("#email", person.email)
    page.fill("#password", PASSWORD)
    page.click("#submit")
    if person.secret:
        page.wait_for_url(re.compile(r".*/auth/mfa$"))
        page.fill("#code", next_code(app, person))
        page.click("#submit")
    page.wait_for_load_state("networkidle")


def browser_logout(page):
    page.click("text=Log out")
    page.wait_for_url(re.compile(r".*/auth/login$"))


def test_student_registers_submits_and_follows_a_request(page, live_url):
    """TC-E-01: register, log in, submit a request, see it, reply."""
    page.goto(f"{live_url}/auth/register")
    page.fill("#full_name", "Neha Kapoor")
    page.fill("#student_number", "2400777")
    page.fill("#course", "MSc Cyber Security")
    page.fill("#email", "neha.kapoor@student.example.ac.uk")
    page.fill("#password", PASSWORD)
    page.fill("#confirm_password", PASSWORD)
    page.check("#privacy_ack")
    page.click("#submit")
    page.wait_for_url(re.compile(r".*/auth/login$"))
    assert page.is_visible("text=Your account has been created")

    page.fill("#email", "neha.kapoor@student.example.ac.uk")
    page.fill("#password", PASSWORD)
    page.click("#submit")
    page.wait_for_url(re.compile(r".*/student/$"))
    page.click("text=New support request")
    page.select_option("#category", "Academic")
    page.fill("#title", "Help planning my dissertation")
    page.fill("#description", "I would like advice on planning my dissertation timeline around a part-time job.")
    assert page.is_visible("text=of 4000 characters")  # the small script loaded under the CSP
    page.check("#privacy_ack")
    page.click("#submit")
    page.wait_for_url(re.compile(r".*/student/cases/\d+$"))
    assert page.is_visible("text=has been sent to the Student Support Service")
    reference = page.inner_text(".eyebrow")
    assert re.fullmatch(r"SR-\d{4}-\d{5}", reference)

    page.fill("#body", "I can attend meetings on Wednesday afternoons.")
    page.click("#submit")
    assert page.is_visible("text=I can attend meetings on Wednesday afternoons.")
    page.click("text=My requests")
    assert page.is_visible(f"text={reference}") and page.is_visible("text=Not yet assigned")


def test_case_moves_through_every_role(page, browser, live_url, app, world):
    """TC-E-02: admin assigns, staff asks for information, student replies,
    staff closes and the admin archives the case."""
    browser_login(page, live_url, app, world.admin)
    page.goto(f"{live_url}/admin/cases/{world.case_b}")
    page.select_option("#staff_id", str(world.staff_2.id))
    page.click("text=Assign case")
    assert page.is_visible("text=Case assigned")
    browser_logout(page)

    browser_login(page, live_url, app, world.staff_2)
    page.click("text=Rent help")
    page.wait_for_url(re.compile(rf".*/staff/cases/{world.case_b}$"))
    page.select_option("#status", "In Progress")
    page.click("text=Update status")
    page.select_option("#status", "Awaiting Student")
    page.click("text=Update status")
    page.fill("form[action$='/message'] textarea", "Please upload your latest payslip.")
    page.click("text=Send message")
    page.fill("form[action$='/note'] textarea", "Likely eligible for the hardship fund.")
    page.click("text=Save internal note")
    browser_logout(page)

    student = browser.new_context().new_page()
    browser_login(student, live_url, app, world.student_b)
    assert student.is_visible("text=Waiting for your reply")
    student.goto(f"{live_url}/student/cases/{world.case_b}")
    assert student.is_visible("text=Please upload your latest payslip.")
    assert not student.is_visible("text=Likely eligible for the hardship fund.")
    student.fill("#body", "I have emailed my payslip to the finance office.")
    student.click("#submit")
    assert student.is_visible("text=Your adviser has been told that you replied")
    student.context.close()

    browser_login(page, live_url, app, world.staff_2)
    page.goto(f"{live_url}/staff/cases/{world.case_b}")
    assert page.inner_text(".badge.badge-in-progress") == "In Progress"
    page.select_option("#status", "Closed")
    page.click("text=Update status")
    browser_logout(page)

    browser_login(page, live_url, app, world.admin)
    page.goto(f"{live_url}/admin/cases/{world.case_b}")
    page.check("#confirm")
    page.click("text=Archive case")
    assert page.is_visible("text=Case archived")
    for action in ("CASE_ARCHIVED", "CASE_NOTE_ADDED", "CASE_ASSIGNED", "CASE_UPDATE_ADDED"):
        page.goto(f"{live_url}/admin/audit?action={action}")
        assert page.locator(f"td:text-is('{action}')").count() >= 1


def test_security_behaviour_in_the_browser(page, live_url, app, world):
    """TC-E-03: another student's case is refused; after logout the back
    button does not show private data; there are no CSP violations."""
    violations = []
    page.on("console", lambda msg: violations.append(msg.text) if "Content Security Policy" in msg.text else None)
    browser_login(page, live_url, app, world.student_b)
    response = page.goto(f"{live_url}/student/cases/{world.case_a}")
    assert response.status == 403 and page.is_visible("text=Access denied")
    page.goto(f"{live_url}/student/cases/{world.case_b}")
    assert page.is_visible("text=Rent help")
    browser_logout(page)
    page.go_back()
    page.wait_for_load_state("networkidle")
    assert "My rent" not in page.content() and "hours were cut" not in page.content()
    assert "/auth/login" in page.url
    assert violations == []


def test_mobile_layout_and_accessibility_basics(browser, live_url, app, world):
    """TC-E-04: phone-sized screen, working menu button, labelled inputs, skip link."""
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    browser_login(page, live_url, app, world.student_a)
    toggle = page.locator(".nav-toggle")
    assert toggle.is_visible() and not page.is_visible("#primary-nav")
    toggle.click()
    assert page.is_visible("#primary-nav") and toggle.get_attribute("aria-expanded") == "true"
    page.goto(f"{live_url}/student/cases/new")
    unlabelled = page.evaluate("""() => Array.from(document.querySelectorAll('input:not([type=hidden]):not([type=submit]), select, textarea'))
        .filter(el => !document.querySelector(`label[for="${el.id}"]`)).map(el => el.name)""")
    assert unlabelled == []
    assert page.locator("a.skip-link").get_attribute("href") == "#main-content"
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= 390  # no sideways scrolling on a phone
    context.close()
