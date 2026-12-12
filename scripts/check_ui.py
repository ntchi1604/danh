"""Optional browser smoke check. Requires playwright + installed Chromium.
Run against a local instance containing only synthetic/demo customer data.
"""
import json
from pathlib import Path

from dotenv import dotenv_values
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    screenshots = ROOT / "docs" / "screenshots"
    screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width":1440,"height":1000}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("http://127.0.0.1:8000/login")
        page.screenshot(path=str(screenshots / "login-desktop.png"), full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(screenshots / "login-mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":1440,"height":1000})
        page.locator("#api_key").fill(dotenv_values(ROOT / ".env")["APP_API_KEY"])
        page.get_by_role("button", name="Vào workspace").click()
        page.wait_for_url("http://127.0.0.1:8000/")
        page.screenshot(path=str(screenshots / "dashboard-desktop.png"), full_page=True)
        page.get_by_role("button", name="Tạo đơn hàng", exact=False).first.click()
        page.locator("#customer_name").fill("Kiểm thử giao diện")
        page.locator("#product_description").fill("Cần giao gấp laptop trong hôm nay để kịp công việc")
        page.get_by_role("button", name="Xem ưu tiên AI").click()
        page.locator("#prediction").wait_for(state="visible")
        assert "High" in page.locator("#prediction").inner_text()
        page.screenshot(path=str(screenshots / "create-order.png"), full_page=True)
        page.locator('#create-form button[type="submit"]').click()
        page.wait_for_url("**/orders/*")
        order_id = int(page.url.rsplit("/",1)[1])
        page.locator('.email-log[data-state="skipped"]').wait_for()
        page.screenshot(path=str(screenshots / "order-detail.png"), full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(screenshots / "order-detail-mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":1440,"height":1000})
        page.locator("#customer_name").fill("Đã kiểm thử chỉnh sửa")
        page.locator('#edit-form button[type="submit"]').click()
        page.wait_for_load_state("networkidle")
        assert page.locator("#customer_name").input_value() == "Đã kiểm thử chỉnh sửa"
        page.locator("#delete-order").click()
        page.locator("#delete-dialog").wait_for(state="visible")
        page.screenshot(path=str(screenshots / "delete-order.png"), full_page=True)
        page.locator("#cancel-delete").click()
        assert not page.locator("#delete-dialog").is_visible()
        page.locator("#delete-order").click()
        page.locator("#confirm-delete").click()
        page.wait_for_url("http://127.0.0.1:8000/")
        page.locator('input[name="q"]').fill("Thảo Linh")
        page.get_by_role("button", name="Lọc", exact=True).click()
        page.wait_for_load_state("networkidle")
        assert page.locator("tbody tr").count() == 1
        page.goto("http://127.0.0.1:8000/")
        for width in [320, 768, 1024]:
            page.set_viewport_size({"width":width,"height":900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path=str(screenshots / "dashboard-mobile.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#new-order").click()
        assert page.locator("#order-dialog").is_visible()
        page.locator("#close-dialog").click()
        page.locator("#logout").click()
        page.wait_for_url("**/login")
        browser.close()
        assert not errors, errors
        print(json.dumps({"browser":"Chromium", "desktop":"1440x1000", "mobile":"390x844",
                          "checks":["login","SSR dashboard","ML preview","create","detail","update","delete","filter","mobile dialog","logout"],
                          "console_errors":errors, "temporary_order_deleted":order_id}))
