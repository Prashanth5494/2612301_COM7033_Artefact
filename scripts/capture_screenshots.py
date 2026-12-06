# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Capture real screenshots of the running application with Playwright.

Used for the Test Report and the README. It drives the app
exactly like a user would (log in, open pages), so the images show the real
interface and real behaviour.

Usage (with the development server running on 127.0.0.1:5057 and demo data loaded):
    python scripts/capture_screenshots.py [output_folder]
"""

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app  # noqa: E402  (needs the project folder on sys.path)
from app.repositories import users_repo  # noqa: E402
from app.security import mfa  # noqa: E402
from app.security.crypto import decrypt_text  # noqa: E402

BASE = "http://127.0.0.1:5057"
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots"


APP = create_app()  # uses the same .env and databases as the running server


def totp(email: str) -> str:
    """Current MFA code for a demo account, read from the local database."""
    with APP.app_context():
        user = users_repo.get_by_email(email)
        return mfa.current_code(decrypt_text(user.mfa_secret_enc))


def wait_for_fresh_totp_window() -> None:
    """A code can be used only once, so start each MFA login early in a new 30 s window."""
    remaining = 30 - (time.time() % 30)
    if remaining < 8:
        time.sleep(remaining + 1)


def login(page, email: str, password: str, mfa: bool = False, mfa_shot: str | None = None) -> None:
    page.goto(f"{BASE}/auth/login")
    page.fill("#email", email)
    page.fill("#password", password)
    if mfa:
        wait_for_fresh_totp_window()
    page.click("#submit")
    if mfa:
        if mfa_shot:
            shot(page, mfa_shot, full_page=False)
        page.fill("#code", totp(email))
        page.click("#submit")
    page.wait_for_load_state("networkidle")


def shot(page, name: str, full_page: bool = True) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full_page)
    print("saved", name)


def logout(page) -> None:
    page.click("text=Log out")
    page.wait_for_load_state("networkidle")


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1366, "height": 860})

        page.goto(f"{BASE}/")
        shot(page, "01_home")
        page.goto(f"{BASE}/auth/register")
        shot(page, "02_register")
        page.goto(f"{BASE}/auth/login")
        shot(page, "03_login", full_page=False)

        # Security evidence: one generic message for a wrong password
        page.fill("#email", "rahul.mehta@student.example.ac.uk")
        page.fill("#password", "Wrong-Password-123")
        page.click("#submit")
        shot(page, "04_login_failed_generic", full_page=False)

        # Security evidence: a form posted without its CSRF token is refused
        page.goto(f"{BASE}/auth/login")
        page.evaluate("document.querySelector('input[name=csrf_token]').remove()")
        page.fill("#email", "asha.verma@student.example.ac.uk")
        page.fill("#password", "StudentDemo#2026")
        page.click("#submit")
        shot(page, "05_csrf_rejected", full_page=False)

        # Student
        login(page, "asha.verma@student.example.ac.uk", "StudentDemo#2026")
        shot(page, "10_student_dashboard")
        page.goto(f"{BASE}/student/cases/1")
        shot(page, "11_student_case")
        page.goto(f"{BASE}/student/cases/new")
        shot(page, "12_student_new_request")
        page.goto(f"{BASE}/student/cases/3")  # Rahul's case: must be refused
        shot(page, "13_student_idor_denied", full_page=False)
        page.goto(f"{BASE}/account/")
        shot(page, "14_account")
        logout(page)

        # Staff
        login(page, "priya.nair@staff.example.ac.uk", "StaffDemo#2026!", mfa=True, mfa_shot="06_mfa_prompt")
        shot(page, "20_staff_caseload")
        page.goto(f"{BASE}/staff/cases/1")
        shot(page, "21_staff_case")
        logout(page)

        # Admin
        login(page, "meera.iyer@staff.example.ac.uk", "AdminDemo#2026!", mfa=True)
        shot(page, "30_admin_overview")
        page.goto(f"{BASE}/admin/cases")
        shot(page, "31_admin_cases")
        page.goto(f"{BASE}/admin/cases/2")
        shot(page, "32_admin_case_assign")
        page.goto(f"{BASE}/admin/users")
        shot(page, "33_admin_users")
        page.goto(f"{BASE}/admin/users/2")
        shot(page, "36_admin_user_detail")
        page.goto(f"{BASE}/admin/audit")
        shot(page, "34_admin_audit")
        page.click("text=Verify integrity")
        page.wait_for_load_state("networkidle")
        shot(page, "35_admin_audit_verified", full_page=False)
        logout(page)

        # Mobile layout
        mobile = browser.new_page(viewport={"width": 390, "height": 844})
        login(mobile, "asha.verma@student.example.ac.uk", "StudentDemo#2026")
        shot(mobile, "40_mobile_student_dashboard")
        browser.close()


if __name__ == "__main__":
    main()
