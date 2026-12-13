# Пам'ятка: публікація демо-дашборду на GitHub Pages

Ця інструкція допоможе опублікувати анонімізовану демо-версію дашборду (`samples/dashboard.html`) на вашому акаунті GitHub за допомогою вже налаштованого workflow `.github/workflows/deploy-pages.yml`.

> **Безпека:** папка `out/` (реальні результати перевірок) і `local-evidence/` виключені через `.gitignore`. Не видаляйте їх із `.gitignore`, якщо репозиторій публічний.

---

## 1. Перевірте ім'я та email у Git

Відкрийте термінал у папці проєкту та перевірте налаштування:

```bash
git config user.name
git config user.email
```

Якщо обидва або одне з полів порожнє, задайте їх (підставте свої дані):

```bash
git config --global user.name "Ваше Ім'я"
git config --global user.email "your-email@example.com"
```

---

## 2. Ініціалізуйте Git і зробіть перший коміт

```bash
git init -b main
git add .
git status
```

Переконайтеся у виводі `git status`, що серед файлів **немає** `out/` або `local-evidence/`. Далі зробіть перший коміт:

```bash
git commit -m "Initial commit with GDPR TOM checks and GitHub Pages workflow"
```

---

## 3. Запуште проєкт на GitHub

Оберіть **один** зі способів нижче.

### Варіант А — через GitHub CLI (`gh`)

Якщо ви ще не увійшли в `gh`, виконайте `gh auth login`, а потім:

```bash
gh repo create tom-checks --public --source=. --remote=origin --push
```

### Варіант Б — вручну через сайт GitHub

1. Створіть новий **публічний** репозиторій на GitHub (наприклад, `tom-checks`) **без** додавання README чи `.gitignore`.
2. Підключіть його та відправте код:

```bash
git remote add origin https://github.com/<ваш-логін>/tom-checks.git
git push -u origin main
```

---

## 4. Увімкніть GitHub Pages

1. Відкрийте ваш репозиторій на GitHub.
2. Перейдіть у **Settings → Pages**.
3. У розділі **Build and deployment → Source** виберіть **GitHub Actions**.
4. Перейдіть на вкладку **Actions** і дочекайтеся завершення workflow **Deploy Sample Dashboard to GitHub Pages**.

Після завершення сайт відкриється за адресою:

```text
https://<ваш-логін>.github.io/tom-checks/
```

*(Якщо обрали іншу назву репозиторію, підставте її замість `tom-checks`.)*

---

## 5. Як оновлювати демо-дашборд надалі

Після змін у контролях або коді оновіть файли в `samples/` і запуште зміни:

```bash
python3 run.py --sample
git add .
git commit -m "Update sample dashboard"
git push
```

GitHub Actions автоматично перевикладе оновлену сторінку.
