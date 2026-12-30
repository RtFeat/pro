# 🚀 Загрузка VPN скрипта в GitHub

## Ваш репозиторий:
```
https://github.com/kudryshova5371vip-dotcom/hzhzhz.git
```

---

## 📋 Команды для загрузки (выполняйте по порядку)

### Вариант 1: Если папка еще НЕ git репозиторий

Откройте PowerShell в папке `C:\Users\marke\OneDrive\Рабочий стол` и выполните:

```bash
# 1. Инициализация git репозитория
git init

# 2. Добавление всех файлов
git add auto_vpn.py
git add requirements.txt
git add .github_workflows_run-vpn.yml

# 3. Создание папки .github/workflows/ и перемещение файла
mkdir -p .github/workflows
mv .github_workflows_run-vpn.yml .github/workflows/run-vpn.yml

# 4. Коммит
git commit -m "Add VPN automation script with GitHub Actions"

# 5. Переименование ветки в main
git branch -M main

# 6. Подключение удаленного репозитория
git remote add origin https://github.com/kudryshova5371vip-dotcom/hzhzhz.git

# 7. Пуш в GitHub
git push -u origin main
```

---

### Вариант 2: Если уже есть git репозиторий

```bash
# 1. Создание папки для workflow
mkdir -p .github/workflows
mv .github_workflows_run-vpn.yml .github/workflows/run-vpn.yml

# 2. Добавление файлов
git add .
git commit -m "Add VPN automation with GitHub Actions"

# 3. Подключение репозитория (если еще не подключен)
git remote add origin https://github.com/kudryshova5371vip-dotcom/hzhzhz.git

# 4. Переименование ветки в main (если нужно)
git branch -M main

# 5. Пуш
git push -u origin main
```

---

## 🔐 Если потребуется авторизация:

При выполнении `git push` GitHub может попросить авторизацию:

### Способ 1: GitHub CLI (рекомендуется)
```bash
# Установите GitHub CLI
winget install --id GitHub.cli

# Авторизуйтесь
gh auth login
```

### Способ 2: Personal Access Token
1. Откройте: https://github.com/settings/tokens
2. **Generate new token (classic)**
3. Выберите права: `repo`
4. Скопируйте токен
5. При запросе пароля вставьте токен (не пароль!)

---

## ✅ После загрузки:

1. Откройте: https://github.com/kudryshova5371vip-dotcom/hzhzhz
2. Перейдите в **Settings** → **Actions** → **General**
3. Включите: ✅ **"Read and write permissions"**
4. Сохраните
5. Перейдите во вкладку **Actions**
6. Теперь можно запускать workflow с iPhone! 📱

---

## 📁 Структура файлов в репозитории должна быть:

```
hzhzhz/
├── .github/
│   └── workflows/
│       └── run-vpn.yml
├── auto_vpn.py
├── requirements.txt
└── README.md
```

---

## 🐛 Если ошибка "remote origin already exists":

```bash
# Удалите существующий origin
git remote remove origin

# Добавьте заново
git remote add origin https://github.com/kudryshova5371vip-dotcom/hzhzhz.git

# Пуш
git push -u origin main
```

---

## 🎯 Быстрая команда (все в одной строке):

```bash
git init && mkdir -p .github/workflows && mv .github_workflows_run-vpn.yml .github/workflows/run-vpn.yml && git add . && git commit -m "Add VPN automation" && git branch -M main && git remote add origin https://github.com/kudryshova5371vip-dotcom/hzhzhz.git && git push -u origin main
```

---

Готово! После выполнения команд проверьте репозиторий на GitHub! 🚀
