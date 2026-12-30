# 🚀 Запуск VPN скрипта через GitHub Actions с iPhone

## Шаг 1: Подготовка репозитория на GitHub

1. Зайдите на https://github.com и создайте **новый приватный репозиторий**
   - Название: `vpn-automation` (или любое другое)
   - ✅ Сделайте репозиторий **Private** (приватным)!

2. Не добавляйте README/LICENSE - создайте пустой репозиторий

## Шаг 2: Загрузка файлов

Загрузите через веб-интерфейс GitHub (или через git) следующие файлы:

### Файл 1: `auto_vpn.py` (ваш скрипт)
Скопируйте содержимое из `C:\Users\marke\OneDrive\Рабочий стол\auto_vpn.py`

### Файл 2: `requirements.txt`
```
requests
playwright
pyautogui
pyperclip
```

### Файл 3: `.github/workflows/run-vpn.yml` (создайте эту структуру папок!)
Содержимое ниже ⬇️

## Шаг 3: Включение GitHub Actions

1. Перейдите в Settings → Actions → General
2. В разделе "Workflow permissions" выберите:
   - ✅ Read and write permissions
3. Сохраните

## Шаг 4: Запуск с iPhone

### Через браузер Safari:
1. Откройте репозиторий на GitHub
2. Перейдите во вкладку **Actions**
3. Выберите **"Run VPN Automation"**
4. Нажмите **"Run workflow"** → выберите ветку `main` → **"Run workflow"**
5. Дождитесь завершения (зеленая галочка)
6. Откройте job → раскройте шаг "Run automation script"
7. **Скопируйте ссылку подписки** из лога

### Через iOS Shortcut (еще удобнее):
1. Установите приложение **Shortcuts**
2. Создайте новый Shortcut:
   - **Get Contents of URL**
     - URL: `https://api.github.com/repos/ВАШЕ_ИМЯ/vpn-automation/actions/workflows/run-vpn.yml/dispatches`
     - Method: `POST`
     - Headers:
       - `Authorization`: `Bearer ВАШ_GITHUB_TOKEN`
       - `Accept`: `application/vnd.github+json`
     - Body: `{"ref":"main"}`
3. Добавьте на домашний экран

### Как получить GitHub Token:
1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token (classic)
3. Выберите scope: `repo` и `workflow`
4. Скопируйте токен

## Шаг 5: Получение результата

После запуска:
1. Откройте Actions → последний запуск
2. Кликните на job "run-vpn"
3. Раскройте шаг "Run automation script"
4. **Найдите строку**: `✅ Ссылка получена: https://...`
5. Скопируйте ссылку

---

## ⚠️ ВАЖНО:

- Репозиторий должен быть **Private** (приватным)!
- Не коммитьте токены/пароли в код
- Лимит GitHub Actions: 2000 минут/месяц (бесплатно)
- Каждый запуск занимает ~2-3 минуты

## 🎯 Плюсы этого подхода:

- ✅ Работает с любого устройства (iPhone, Android, iPad)
- ✅ Не нужен ваш компьютер
- ✅ Полностью автоматизировано
- ✅ Бесплатно (в рамках лимита)
- ✅ Безопасно (private repo)
