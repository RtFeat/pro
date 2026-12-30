# 📱 iOS Shortcut для запуска VPN автоматизации

## Способ 1: Запуск через Shortcuts (рекомендуется)

### Создание Shortcut:

1. Откройте приложение **Shortcuts** на iPhone
2. Нажмите **"+"** → **"Add Action"**
3. Найдите и добавьте действия в таком порядке:

---

### Действие 1: Get Contents of URL
```
URL: https://api.github.com/repos/ВАШ_USERNAME/vpn-automation/actions/workflows/run-vpn.yml/dispatches

Method: POST

Headers:
  - Authorization: Bearer ВАШ_GITHUB_TOKEN
  - Accept: application/vnd.github+json
  - X-GitHub-Api-Version: 2022-11-28

Request Body: JSON
{
  "ref": "main"
}
```

### Действие 2: Show Notification
```
Title: VPN Automation
Body: Скрипт запущен! Проверьте GitHub Actions через 2-3 минуты
```

### Действие 3: Open URL
```
URL: https://github.com/ВАШ_USERNAME/vpn-automation/actions
```

---

## Способ 2: Через Safari (еще проще)

Создайте **закладку** в Safari с этим адресом:
```
https://github.com/ВАШ_USERNAME/vpn-automation/actions/workflows/run-vpn.yml
```

Когда нужно запустить:
1. Откройте закладку
2. Нажмите зеленую кнопку **"Run workflow"**
3. Выберите ветку `main`
4. Нажмите **"Run workflow"**
5. Обновите страницу через 2-3 минуты
6. Откройте последний запуск → посмотрите логи

---

## Получение GitHub Token:

1. На компьютере откройте: https://github.com/settings/tokens
2. **Generate new token** → **Tokens (classic)**
3. Note: `iOS VPN Automation`
4. Expiration: `90 days` (или больше)
5. Выберите права:
   - ✅ `repo` (Full control of private repositories)
   - ✅ `workflow` (Update GitHub Action workflows)
6. **Generate token**
7. **Скопируйте токен** (показывается только 1 раз!)
8. Сохраните в Notes на iPhone

---

## Добавление Shortcut на главный экран:

1. Откройте созданный Shortcut
2. Нажмите **⋯** (три точки)
3. **Add to Home Screen**
4. Назовите: "🚀 VPN"
5. Теперь можно запускать одним тапом!

---

## ⚡ Быстрый запуск через Siri:

При создании Shortcut дайте ему имя **"Run VPN"**.

Теперь можно сказать Siri:
> "Run VPN"

И скрипт запустится автоматически!

---

## Альтернатива: GitHub Mobile App

1. Установите **GitHub Mobile** из App Store
2. Откройте ваш репозиторий
3. Перейдите в **Actions**
4. Нажмите **"Run workflow"**

Плюс: не нужен токен, все через авторизацию в приложении.
