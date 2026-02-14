# Push Guide (GitHub)

Короткая инструкция для этого репозитория: `https://github.com/Victorn64/ai-screen-translator.git`

## 1. Разовый настрой

```bash
git remote -v
git branch --show-current
```

Ожидаемо:
- `origin` -> `https://github.com/Victorn64/ai-screen-translator.git`
- текущая ветка -> `main`

## 2. Обычный push в `main`

```bash
git status
git add main.py engine.py start_translator.bat
git commit -m "Describe your changes"
git push origin main
```

Если уже настроен tracking, можно просто:

```bash
git push
```

## 3. Работа через отдельную ветку (рекомендуется)

```bash
git checkout -b feature/my-change
git add .
git commit -m "My change"
git push -u origin feature/my-change
```

После этого создайте Pull Request на GitHub.

## 4. Если push не проходит (auth)

1. На GitHub создайте Personal Access Token (PAT) с правом `repo`.
2. При `git push`:
- login: ваш GitHub username
- password: вставьте PAT (не обычный пароль)

Проверка доступа:

```bash
git ls-remote origin
```

## 5. Полезные команды

```bash
git log --oneline -n 10
git diff
git status --short
```

