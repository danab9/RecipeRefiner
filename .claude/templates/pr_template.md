Title: [Short summary — 5–8 words]

### Summary

One-paragraph (3–5 sentences) summarizing the change and intent.

### Files changed

- `{{FILE_COUNT}}` files changed (list major files below):
- {{MAJOR_FILES}}

### Commits

```
{{COMMITS}}
```

### Areas touched

- Frontend: ...
- Backend: ...
- DB/migrations: ...
- Tests: ...
- Docs: ...

### Migrations

- {{MIGRATION_FILES_OR_NONE}}

### How to test locally

```bash
# repo root — Docker Compose only, no host venv
git fetch origin
git checkout <branch>
docker compose up -d --force-recreate
docker compose exec -e DATABASE_URL=sqlite:///db.sqlite3 web python manage.py test
# frontend (separate terminal)
cd frontend
npm install
npm run dev
```

### Notes / Risks

- ...

### Checklist

<!-- Drop any line below that doesn't apply to this PR — an unchecked box should mean
     "still needs doing," never "not relevant here." -->
- [ ] Tests added/updated
- [ ] Docs updated
- [ ] Migration applied and rollback considered
- [ ] CI passes
