import os
import random
import re
import shutil
import string
import time
from dataclasses import dataclass
from typing import Callable

import pyperclip
import requests
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

BASE_MAIL_URL = "https://api.mail.tm"
TEMPMAIL_IO_URL = "https://api.internal.temp-mail.io/api/v3"
MAILDROP_URL = "https://api.maildrop.cc/graphql"
BASE_SITE_URL = "https://libwebui.com"
HEADLESS = os.getenv("HEADLESS", os.getenv("CI", "false")).lower() == "true"


@dataclass
class TempMailbox:
    provider: str
    address: str
    fetch_messages: Callable[[requests.Session], list[tuple[str, str, str]]]


def _create_mail_tm(session: requests.Session) -> TempMailbox:
    domains_res = session.get(f"{BASE_MAIL_URL}/domains", timeout=10)
    domains_res.raise_for_status()
    members = domains_res.json().get("hydra:member") or []
    active_domains = [item["domain"] for item in members if item.get("isActive", True) and item.get("domain")]
    if not active_domains:
        raise RuntimeError("mail.tm не вернул доступных доменов")

    domain = random.choice(active_domains)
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
    token = token_res.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    def fetch_messages(sess: requests.Session) -> list[tuple[str, str, str]]:
        res = sess.get(f"{BASE_MAIL_URL}/messages", headers=headers, timeout=10)
        res.raise_for_status()
        data = res.json()
        messages: list[tuple[str, str, str]] = []
        for item in data.get("hydra:member") or []:
            msg_res = sess.get(f"{BASE_MAIL_URL}/messages/{item['id']}", headers=headers, timeout=10)
            msg_res.raise_for_status()
            msg = msg_res.json()
            html_content = msg.get("html") or ""
            if isinstance(html_content, list):
                html_content = " ".join(html_content)
            messages.append((msg.get("subject") or "", msg.get("text") or "", html_content))
        return messages

    return TempMailbox(provider="mail.tm", address=address, fetch_messages=fetch_messages)


def _create_tempmail_io(session: requests.Session) -> TempMailbox:
    res = session.post(
        f"{TEMPMAIL_IO_URL}/email/new",
        json={"min_name_length": 10, "max_name_length": 10},
        timeout=10,
    )
    res.raise_for_status()
    address = res.json().get("email")
    if not address:
        raise RuntimeError("temp-mail.io не вернул email")

    def fetch_messages(sess: requests.Session) -> list[tuple[str, str, str]]:
        msg_res = sess.get(f"{TEMPMAIL_IO_URL}/email/{address}/messages", timeout=10)
        msg_res.raise_for_status()
        data = msg_res.json() or []
        return [
            (msg.get("subject") or "", msg.get("body_text") or "", msg.get("body_html") or "")
            for msg in data
        ]

    return TempMailbox(provider="temp-mail.io", address=address, fetch_messages=fetch_messages)


def _create_maildrop(session: requests.Session) -> TempMailbox:
    mailbox = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
    address = f"{mailbox}@maildrop.cc"

    check_res = session.post(
        MAILDROP_URL,
        json={"query": f'query {{ inbox(mailbox: "{mailbox}") {{ id }} }}'},
        timeout=10,
    )
    check_res.raise_for_status()
    if "errors" in check_res.json():
        raise RuntimeError(f"maildrop.cc вернул ошибку: {check_res.json()['errors']}")

    def fetch_messages(sess: requests.Session) -> list[tuple[str, str, str]]:
        inbox_res = sess.post(
            MAILDROP_URL,
            json={"query": f'query {{ inbox(mailbox: "{mailbox}") {{ id }} }}'},
            timeout=10,
        )
        inbox_res.raise_for_status()
        items = ((inbox_res.json().get("data") or {}).get("inbox")) or []
        messages: list[tuple[str, str, str]] = []
        for item in items:
            msg_id = item["id"]
            msg_res = sess.post(
                MAILDROP_URL,
                json={
                    "query": (
                        f'query {{ message(mailbox: "{mailbox}", id: "{msg_id}") '
                        "{ subject html data } }"
                    )
                },
                timeout=10,
            )
            msg_res.raise_for_status()
            msg = (msg_res.json().get("data") or {}).get("message") or {}
            messages.append((msg.get("subject") or "", "", msg.get("html") or msg.get("data") or ""))
        return messages

    return TempMailbox(provider="maildrop.cc", address=address, fetch_messages=fetch_messages)


def create_temp_email(session: requests.Session) -> TempMailbox:
    providers = [
        ("mail.tm", _create_mail_tm),
        ("temp-mail.io", _create_tempmail_io),
        ("maildrop.cc", _create_maildrop),
    ]
    errors: list[str] = []
    for name, creator in providers:
        try:
            return creator(session)
        except Exception as exc:
            print(f"⚠️ Провайдер {name} недоступен ({exc}), пробую следующий...")
            errors.append(f"{name}: {exc}")

    raise RuntimeError("Не удалось создать временную почту ни через один сервис: " + "; ".join(errors))


def _extract_code(subject: str, text: str, html: str) -> str | None:
    for content in (text, subject, re.sub(r"<[^>]+>", " ", html)):
        if not content:
            continue
        match = re.search(r"\b\d{6}\b", content)
        if match:
            return match.group(0)
    return None


def wait_for_code(session: requests.Session, mailbox: TempMailbox, timeout: int = 30) -> str | None:
    deadline = time.monotonic() + timeout

    print("Ожидание письма с кодом...")
    while time.monotonic() < deadline:
        try:
            messages = mailbox.fetch_messages(session)
        except requests.RequestException as exc:
            print(f"⚠️ Ошибка при проверке почты ({exc}), повторяю...")
            time.sleep(2)
            continue

        for subject, text_content, html_content in messages:
            code = _extract_code(subject, text_content, html_content)
            if code:
                return code

        time.sleep(1)
    return None


def main() -> None:
    with requests.Session() as mail_session:
        mail_session.headers.update({"User-Agent": "Mozilla/5.0"})
        print("🔄 Генерация временной почты...")
        mailbox = create_temp_email(mail_session)
        email = mailbox.address
        print(f"✅ Почта создана ({mailbox.provider}): {email}")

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

                code = wait_for_code(mail_session, mailbox, timeout=30)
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