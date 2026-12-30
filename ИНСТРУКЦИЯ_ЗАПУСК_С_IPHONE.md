# 📱 Как запустить VPN скрипт с iPhone через GitHub Actions

## 📋 Что вам понадобится:
1. ✅ GitHub аккаунт (бесплатный)
2. ✅ iPhone с Safari или GitHub Mobile
3. ✅ 10 минут на настройку (один раз)

---

## 🚀 БЫСТРАЯ НАСТРОЙКА (3 шага)

### Шаг 1: Создайте репозиторий на GitHub

1. Откройте https://github.com/new
2. Repository name: `vpn-automation`
3. ⚠️ **ВАЖНО**: выберите **Private** (приватный репозиторий)!
4. Не добавляйте README - нажмите **Create repository**

---

### Шаг 2: Загрузите файлы

Через веб-интерфейс GitHub загрузите эти файлы:

#### 2.1 Создайте файл `auto_vpn.py`
- Нажмите **Add file** → **Create new file**
- Имя файла: `auto_vpn.py`
- Скопируйте содержимое из `C:\Users\marke\OneDrive\Рабочий стол\auto_vpn.py`
- Нажмите **Commit changes**

#### 2.2 Создайте файл `requirements.txt`
- Нажмите **Add file** → **Create new file**
- Имя файла: `requirements.txt`
- Содержимое:
```
requests==2.31.0
playwright==1.40.0
pyperclip==1.8.2
```
- Нажмите **Commit changes**

#### 2.3 Создайте workflow файл
- Нажмите **Add file** → **Create new file**
- **ВАЖНО!** Имя файла: `.github/workflows/run-vpn.yml` (полный путь с папками)
- Содержимое скопируйте из `C:\Users\marke\OneDrive\Рабочий стол\.github_workflows_run-vpn.yml`
- Нажмите **Commit changes**

---

### Шаг 3: Включите Actions

1. В репозитории перейдите: **Settings** → **Actions** → **General**
2. Пролистайте вниз до **"Workflow permissions"**
3. Выберите: ✅ **"Read and write permissions"**
4. Нажмите **Save**

---

## 🎉 ГОТОВО! Теперь можно запускать

### Способ 1: Через Safari (проще всего)

1. Откройте Safari на iPhone
2. Перейдите: `https://github.com/ВАШ_USERNAME/vpn-automation/actions`
3. Нажмите на workflow **"Run VPN Automation"**
4. Нажмите зеленую кнопку **"Run workflow"**
5. Выберите ветку **"main"**
6. Нажмите зеленую кнопку **"Run workflow"**
7. ⏳ Подождите 2-3 минуты
8. Обновите страницу (потяните вниз)
9. Откройте завершенный запуск (зеленая галочка ✅)
10. Нажмите на **"run-vpn"**
11. Раскройте шаг **"Run automation script"**
12. 📋 **Найдите и скопируйте ссылку**: `✅ Ссылка получена: https://...`

### Способ 2: Через GitHub Mobile App (еще удобнее)

1. Установите **GitHub** из App Store
2. Авторизуйтесь
3. Откройте репозиторий `vpn-automation`
4. Перейдите в **Actions**
5. Нажмите **"Run workflow"**
6. Дождитесь завершения
7. Откройте лог и скопируйте ссылку

### Способ 3: iOS Shortcut (одним тапом!)

#### 3.1 Получите GitHub Token:
1. На компьютере: https://github.com/settings/tokens
2. **Generate new token (classic)**
3. Note: `iOS VPN Automation`
4. Expiration: `90 days`
5. Выберите права: ✅ `repo` и ✅ `workflow`
6. **Generate token**
7. 📋 Скопируйте токен и сохраните в Notes на iPhone

#### 3.2 Создайте Shortcut:
1. Откройте приложение **Shortcuts** на iPhone
2. Нажмите **"+"**
3. Добавьте действие: **"Get Contents of URL"**
   - URL: `https://api.github.com/repos/ВАШ_USERNAME/vpn-automation/actions/workflows/run-vpn.yml/dispatches`
   - Method: **POST**
   - Headers → Add new field:
     - Key: `Authorization` → Value: `Bearer ВАШ_GITHUB_TOKEN`
     - Key: `Accept` → Value: `application/vnd.github+json`
     - Key: `X-GitHub-Api-Version` → Value: `2022-11-28`
   - Request Body: **JSON**
   - JSON содержимое:
```json
{
  "ref": "main"
}
```

4. Добавьте действие: **"Show Notification"**
   - Title: `VPN запущен`
   - Body: `Проверьте GitHub Actions через 2 минуты`

5. Добавьте действие: **"Open URL"**
   - URL: `https://github.com/ВАШ_USERNAME/vpn-automation/actions`

6. Сохраните Shortcut с именем **"🚀 VPN"**

7. Добавьте на главный экран:
   - Откройте Shortcut → нажмите **⋯** → **Add to Home Screen**

#### Теперь запуск одним тапом! 🎯

---

## 📊 Лимиты GitHub Actions (бесплатно):

- ✅ 2000 минут в месяц
- ✅ Один запуск занимает ~2-3 минуты
- ✅ Значит можно запускать ~600 раз в месяц

---

## 🔒 Безопасность:

- ✅ Репозиторий приватный - никто не видит код
- ✅ Не храните токены в коде
- ✅ GitHub Token можно в любой момент отозвать
- ✅ Все логи хранятся у вас в Actions

---

## 🐛 Если что-то не работает:

1. Проверьте, что репозиторий **Private** (приватный)
2. Проверьте, что Actions включены в Settings
3. Проверьте путь к workflow файлу: `.github/workflows/run-vpn.yml`
4. Посмотрите логи ошибок во вкладке Actions

---

## 🎁 Бонус: Запуск через Siri

После создания Shortcut можно запускать голосом:

> "Hey Siri, run VPN"

И скрипт запустится автоматически! 🗣️

---

Всё готово! Теперь можно создавать VPN аккаунты прямо с iPhone одним тапом! 🚀📱
