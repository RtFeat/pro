import os
import random
import re
import shutil
import string
import time

import pyperclip
import requests
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

BASE_MAIL_URL = "https://api.mail.tm"
BASE_SITE_URL = "https://libwebui.com"
HEADLESS = os.getenv("HEADLESS", os.getenv("CI", "false")).lower() == "true"


def create_temp_email(session: requests.Session) -> tuple[str, str]:
    domains_res = session.get(f"{BASE_MAIL_URL}/domains", timeout=10)
    domains_res.raise_for_status()
    domain = domains_res.json()["hydra:member"][0]["domain"]

    username = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    address = f"{username}@{domain}"
    password = "AutoPass123!"

    acc_res = session.post(
        f"{BASE_MAIL_URL}/accounts",
        json={"address": address, "password": password},
        timeout=10,
    )
    acc_res.raise_for_status()

    token_res = session.post(
        f"{BASE_MAIL_URL}/token",
        json={"address": address, "password": password},
        timeout=10,
    )
    token_res.raise_for_status()
    return address, token_res.json()["token"]


def wait_for_code(session: requests.Session, token: str, timeout: int = 30) -> str | None:
    deadline = time.monotonic() + timeout
    headers = {"Authorization": f"Bearer {token}"}

    print("Ожидание письма с кодом...")
    while time.monotonic() < deadline:
        res = session.get(f"{BASE_MAIL_URL}/messages", headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()

        if data.get("hydra:totalItems", 0) > 0:
            msg_id = data["hydra:member"][0]["id"]
            msg_res = session.get(f"{BASE_MAIL_URL}/messages/{msg_id}", headers=headers, timeout=10)
            msg_res.raise_for_status()
            msg = msg_res.json()

            text_content = msg.get("text") or ""
            html_content = msg.get("html") or ""
            if isinstance(html_content, list):
                html_content = " ".join(html_content)

            match = re.search(r"\b\d{6}\b", f"{text_content} {html_content}")
            if match:
                return match.group(0)

        time.sleep(1)
    return None


def main() -> None:
    with requests.Session() as mail_session:
        print("🔄 Генерация временной почты...")
        email, token = create_temp_email(mail_session)
        print(f"✅ Почта создана: {email}")

        with sync_playwright() as p:
            launch_kwargs: dict = {"headless": HEADLESS}
            if os.getenv("CI") and (chrome_path := shutil.which("google-chrome")):
                launch_kwargs["executable_path"] = chrome_path
            browser = p.chromium.launch(**launch_kwargs)
            context = browser.new_context()
            page = context.new_page()

            # Опционально: ускоряем загрузку, блокируя тяжёлую статику
            page.route(
                "**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2}",
                lambda route: route.abort(),
            )

            try:
                print("🌐 Переход на страницу входа...")
                page.goto(f"{BASE_SITE_URL}/webui/login?referral_to_user_id=382059897664", wait_until="domcontentloaded")

                print("⌨️ Ввод почты и запрос кода...")
                page.locator('input[name="identifier"]').fill(email)
                page.get_by_role("button", name="Get code").click()
                page.get_by_role("button", name="Create account").click(timeout=10000)

                otp_input = page.locator('input[data-input-otp="true"]')
                otp_input.wait_for(state="visible", timeout=20000)

                code = wait_for_code(mail_session, token, timeout=30)
                if not code:
                    raise TimeoutError("Не удалось получить код подтверждения из письма за 30 секунд")
                print(f"✅ Код получен: {code}")

                print("⌨️ Ввод кода...")
                otp_input.fill(code)

                # Ждём завершения авторизации (ухода со страницы логина), а не фиксированный sleep
                page.wait_for_url(lambda url: "/webui/login?referral_to_user_id=382059897664" not in url, timeout=15000)

                # Если после логина не попали на /webui/home автоматически — переходим явно
                if "/webui/home" not in page.url:
                    page.goto(f"{BASE_SITE_URL}/webui/home", wait_until="domcontentloaded")

                print("🖱️ Активация триала и переход к подключению...")
                page.locator('a[href="/webui/trial?intent=trial&trial_step=activate"]').click()
                page.locator('a[href="/webui/account/connect"]').click()

                print("📋 Извлечение ссылки подписки...")
                sub_input = page.locator('input[aria-label="Subscription link"]')
                sub_input.wait_for(state="visible", timeout=15000)
                sub_link = sub_input.input_value()

                assert sub_link, "Ссылка подписки пустая!"
                print("\n" + "=" * 40)
                print("ССЫЛКА ПОДПИСКИ:")
                print(sub_link)
                print("=" * 40 + "\n")

                if summary_path := os.getenv("GITHUB_STEP_SUMMARY"):
                    with open(summary_path, "a", encoding="utf-8") as f:
                        f.write(f"### ✅ Ссылка подписки\n\n```\n{sub_link}\n```\n")

                try:
                    pyperclip.copy(sub_link)
                    print("💾 Ссылка скопирована в буфер обмена.")
                except pyperclip.PyperclipException as exc:
                    print(f"⚠️ Не удалось скопировать в буфер обмена: {exc}")

            except (PlaywrightTimeoutError, Exception):
                page.screenshot(path="error_screenshot.png", full_page=True)
                print("❌ Ошибка во время теста. Скриншот сохранён в error_screenshot.png")
                raise
            finally:
                context.close()
                browser.close()


if __name__ == "__main__":
    main()