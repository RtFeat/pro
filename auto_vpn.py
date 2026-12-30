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
LOGIN_URL = f"{BASE_SITE_URL}/webui/login?referral_to_user_id=382059897664"
MAX_EMAIL_ATTEMPTS = 15
HEADLESS = os.getenv("HEADLESS", os.getenv("CI", "false")).lower() == "true"

_tempmail_io_domains_cache: list[str] | None = None


class EmailRejectedError(RuntimeError):
    pass


@dataclass
class TempMailbox:
    provider: str
    address: str
    fetch_messages: Callable[[requests.Session], list[tuple[str, str, str]]]

    @property
    def domain(self) -> str:
        return self.address.split("@", 1)[1].lower()


def _create_mail_tm(session: requests.Session, excluded_domains: set[str]) -> TempMailbox:
    domains_res = session.get(f"{BASE_MAIL_URL}/domains", timeout=10)
    domains_res.raise_for_status()
    members = domains_res.json().get("hydra:member") or []
    active_domains = [
        item["domain"]
        for item in members
        if item.get("isActive", True)
        and item.get("domain")
        and item["domain"].lower() not in excluded_domains
    ]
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


def _get_tempmail_io_domains(session: requests.Session) -> list[str]:
    global _tempmail_io_domains_cache
    if _tempmail_io_domains_cache is not None:
        return _tempmail_io_domains_cache

    res = session.get(f"{TEMPMAIL_IO_URL}/domains", timeout=10)
    res.raise_for_status()
    data = res.json()
    raw_domains = data.get("domains") if isinstance(data, dict) else data
    domains: list[str] = []
    for item in raw_domains or []:
        if isinstance(item, dict):
            name = item.get("name")
            if name and item.get("type", "public") == "public":
                domains.append(name)
        elif isinstance(item, str) and item:
            domains.append(item)

    _tempmail_io_domains_cache = domains
    return domains


def _create_tempmail_io(session: requests.Session, excluded_domains: set[str]) -> TempMailbox:
    domains = _get_tempmail_io_domains(session)
    available_domains = [d for d in domains if d.lower() not in excluded_domains]

    if domains and not available_domains:
        raise RuntimeError("у temp-mail.io не осталось непроверенных доменов")

    if available_domains:
        domain = random.choice(available_domains)
        username = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
        payload = {"name": username, "domain": domain}
    else:
        payload = {"min_name_length": 10, "max_name_length": 10}

    res = session.post(f"{TEMPMAIL_IO_URL}/email/new", json=payload, timeout=10)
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


def _create_maildrop(session: requests.Session, excluded_domains: set[str]) -> TempMailbox:
    if "maildrop.cc" in excluded_domains:
        raise RuntimeError("домен maildrop.cc уже отклонён")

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


def create_temp_email(
    session: requests.Session,
    excluded_domains: set[str] | None = None,
    unavailable_providers: set[str] | None = None,
) -> TempMailbox:
    excluded = excluded_domains or set()
    skipped = unavailable_providers if unavailable_providers is not None else set()
    providers = [
        ("mail.tm", _create_mail_tm),
        ("temp-mail.io", _create_tempmail_io),
        ("maildrop.cc", _create_maildrop),
    ]
    errors: list[str] = []
    for name, creator in providers:
        if name in skipped:
            continue
        try:
            return creator(session, excluded)
        except Exception as exc:
            print(f"⚠️ Провайдер {name} недоступен ({exc}), пробую следующий...")
            skipped.add(name)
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


def _wait_until_visible_or_error(
    page,
    targets: dict[str, object],
    auth_errors: list[tuple[int, str]],
    timeout_s: float,
) -> str:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        for name, locator in targets.items():
            if locator.is_visible():
                return name
        if auth_errors:
            # Даём интерфейсу короткую паузу на случай, если 4xx просто открывает следующий шаг
            page.wait_for_timeout(500)
            for name, locator in targets.items():
                if locator.is_visible():
                    return name
            status, detail = auth_errors[-1]
            raise EmailRejectedError(f"HTTP {status}: {detail}")
        page.wait_for_timeout(200)

    raise EmailRejectedError("превышено время ожидания следующего шага")


def _request_otp_with_retries(page, mail_session: requests.Session) -> tuple[TempMailbox, object]:
    auth_errors: list[tuple[int, str]] = []

    def on_response(response) -> None:
        if BASE_SITE_URL in response.url and "/auth/" in response.url and response.status >= 400:
            if "/auth/refresh" in response.url:
                return
            try:
                body = response.json()
                detail = body.get("detail") or str(body)
            except Exception:
                detail = f"HTTP {response.status}"
            auth_errors.append((response.status, str(detail)))

    page.on("response", on_response)

    rejected_domains: set[str] = set()
    unavailable_providers: set[str] = set()
    email_input = page.locator('input[name="identifier"]')
    get_code_btn = page.get_by_role("button", name="Get code")
    create_account_btn = page.get_by_role("button", name="Create account")
    otp_input = page.locator('input[data-input-otp="true"]')

    try:
        for attempt in range(1, MAX_EMAIL_ATTEMPTS + 1):
            print(f"🔄 Генерация временной почты (попытка {attempt}/{MAX_EMAIL_ATTEMPTS})...")
            mailbox = create_temp_email(
                mail_session,
                excluded_domains=rejected_domains,
                unavailable_providers=unavailable_providers,
            )
            email = mailbox.address
            print(f"✅ Почта создана ({mailbox.provider}): {email}")

            if not email_input.is_visible():
                page.goto(LOGIN_URL, wait_until="domcontentloaded")
                email_input.wait_for(state="visible", timeout=15000)

            print("⌨️ Ввод почты и запрос кода...")
            auth_errors.clear()
            email_input.fill(email)
            get_code_btn.click()

            try:
                step = _wait_until_visible_or_error(
                    page,
                    {"create": create_account_btn, "otp": otp_input},
                    auth_errors,
                    timeout_s=10.0,
                )
                if step == "create":
                    auth_errors.clear()
                    create_account_btn.click()
                    _wait_until_visible_or_error(
                        page,
                        {"otp": otp_input},
                        auth_errors,
                        timeout_s=20.0,
                    )
                return mailbox, otp_input
            except EmailRejectedError as exc:
                print(f"⚠️ Почта {email} не подошла ({exc}). Пробую другой домен...")
                rejected_domains.add(mailbox.domain)

        raise RuntimeError(
            f"Не удалось подобрать подходящую почту за {MAX_EMAIL_ATTEMPTS} попыток "
            f"(отклонённые домены: {', '.join(sorted(rejected_domains))})"
        )
    finally:
        page.remove_listener("response", on_response)


def main() -> None:
    with requests.Session() as mail_session:
        mail_session.headers.update({"User-Agent": "Mozilla/5.0"})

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
                page.goto(LOGIN_URL, wait_until="domcontentloaded")

                mailbox, otp_input = _request_otp_with_retries(page, mail_session)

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