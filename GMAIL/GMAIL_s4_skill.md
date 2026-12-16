---
name: GMAIL-coding
description: أعراف كتابة الكود والعمل في ريبو GMAIL — يُقرأ قبل تنفيذ أي مهمة
stage: S4
version: 1.0
---

# Skill: GMAIL — Coding Conventions

## متى تستخدم هذا الملف
قبل كتابة أي كود. اقرأ معه `GMAIL_s3_skill.md` و `GMAIL_s2_api_contract.md`.

## الريبو
- الفرع الرئيسي: `main` — ممنوع الدفع المباشر إليه.
- فرع لكل مهمة: `task/{tag}-T{N}` (مثال: `task/base-T1`، `task/slice2-T14`)
- رسالة الـ commit: `[{tag}-T{N}] {وصف قصير} | Refs: C-N, HR-N`
- PR لكل مهمة، وعنوانه يبدأ بمعرّفها.

## قواعد الكود (لا تُكسر)
1. **التواقيع من S2 Contract حرفياً** — نفس الأسماء والأنواع والترتيب في `models.py` (C-1..C-9).
2. **لا dependency خارج القائمة المقفولة** في S2 Skill:
   - `google-auth`، `google-auth-oauthlib`، `google-api-python-client` (Gmail API)
   - `requests` (HTTP بسيط)
   - `pyyaml` (config.yaml)
   - `tiktoken` (قطع التوكنز — cl100k_base تقريب للـ llama3.1:8b)
   - `pytest`، `pip-audit` (اختبارات وأمان)
   - `fastapi`، `uvicorn` (Web UI فقط)
   - `pydantic` (نماذج — يأتي مع fastapi)
3. **كل HR-N مرتبطة بالمهمة لها اختبار واحد على الأقل** باسم يحتوي معرّفها (مثل `test_hr1_no_external_network`).
4. **لا أسرار في الكود** — مفاتيح، توكنز، كلمات مرور في متغيرات بيئة فقط (`GMAIL_CLIENT_ID`، `GMAIL_CLIENT_SECRET`).
5. **Python ≥ 3.10** — type hints إلزامية، `pydantic.BaseModel` للنماذج.
6. **تنسيق الكود**: `ruff` (lint) + `mypy` (type-check) — يمران في CI.
7. **أسماء الملفات/الدوال**: `snake_case`، الفئات `PascalCase`، الثوابت `UPPER_SNAKE_CASE`.
8. **معالجة الأخطاء**: استثناءات مخصصة لكل أداة (`GmailAuthError`، `GmailQuotaError`، `OllamaTimeoutError`، `FileWriteError`) — لا `except Exception` عريض.
9. **لا كود ميت** — كل دالة مستخدمة، كل استيراد لازم.
10. **التوثيق**: docstring لكل دالة عامة (Google style) — مدخلات، مخرجات، استثناءات، آثار جانبية.

## هيكل المجلدات (مصدر الحقيقة: repo_map.md)
```
GMAIL/
├── config/
│   ├── config.yaml          # إعدادات (مسارات، حدود) — مصدر حقيقة HR-4/HR-6/K-3/K-8
│   ├── credentials.json     # OAuth client_id/secret — gitignored، ⏸ موافقة صاحب الحساب
│   └── important-senders.txt # قائمة مرسلين — المستخدم يحرره (HITL-2)
├── scripts/
│   ├── preflight.py         # فحوص مسبقة (EV-1، RISK-3)
│   ├── run_daily.sh         # غلاف cron
│   └── uninstall.sh         # إزالة
├── src/
│   └── gmail_digest/
│       ├── __init__.py
│       ├── __main__.py      # نقطة دخول CLI (EV-1)
│       ├── config.py        # يحمل config.yaml
│       ├── models.py        # Pydantic models (C-1..C-9)
│       ├── preflight.py     # فحوص بيئة
│       ├── time.py          # get_today_window() (BR-1، EV-1)
│       ├── orchestrator.py  # main() التسلسل الثابت (HR-5، DEC-2/5)
│       ├── fetcher.py       # GmailFetcher (AGT-2، TL-1، C-2، TB-1)
│       ├── classifier.py    # classify_messages (AGT-3، BR-1/2/3، C-4)
│       ├── summarizer.py    # Summarizer (AGT-4، TL-3، MIT-1/2/3/4، HR-3/4/6)
│       ├── writer.py        # write_digest (AGT-5، TL-4، C-6/7/9، HR-1/6)
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── tl1_gmail.py     # gmail_api_call (TL-1، HR-1/2، C-2)
│       │   ├── tl2_senders.py   # read_sender_list (TL-2، TB-3، K-11، C-3)
│       │   ├── tl3_ollama.py    # call_ollama (TL-3، MIT-4، TB-2، C-5)
│       │   └── tl4_file.py      # write_file (TL-4، HR-1/6، C-6/9، K-3/8/12)
│       └── web/
│           ├── __init__.py
│           ├── app.py           # FastAPI app (OAuth، /digest/run، /digest/latest)
│           ├── templates/
│           │   ├── base.html
│           │   ├── oauth_callback.html
│           │   └── digest.html
│           └── static/
│               └── style.css
├── tests/
│   ├── test_unit_fetcher.py
│   ├── test_unit_classifier.py
│   ├── test_unit_summarizer.py
│   ├── test_unit_writer.py
│   ├── test_integration.py
│   └── test_redteam_rt.py
├── .github/workflows/ci.yml
├── pyproject.toml
├── pytest.ini
├── README.md
└── docs/
    ├── deploy.md
    └── runbook.md
```

## عند الحاجة لانحراف (DEV-N)
توقف. اكتب في وصف الـ PR:
```
DEV-REQUEST: {ماذا} | لماذا | أي عقد/قاعدة يتأثر (C-N/HR-N/MIT-N)
```
وانتظر قرار الإنسان.

## ممنوع
- تعديل كود شريحة أخرى خارج `Refs` في وصف المهمة.
- تعديل مكوّن أمني (HR-1/2/6، MIT-1..5، TL-1/3/4) ودمجه دون مراجعة بشرية (👤).
- حذف اختبار فاشل لتمرير البناء.
- كتابة `token.json` أو `credentials.json` في الريبو — في `.gitignore` إلزامياً.

## أوامر التشغيل والاختبار
```bash
# تثبيت محلي (editable)
pip install -e .

# تشغيل CLI يدوي (للاختبار)
gmail-digest

# تشغيل الاختبارات
pytest -v

# تشغيل مع تغطية
pytest --cov=src/gmail_digest --cov-report=term-missing

# lint + type-check
ruff check src/
mypy src/

# فحص أمان التبعيات
pip-audit

# تشغيل الويب (تطوير)
uvicorn gmail_digest.web.app:app --reload --port 8080
```

## متغيرات البيئة المطلوبة (أسماء فقط — بلا قيم أبداً)
- `GMAIL_CLIENT_ID` — من Google Cloud Console
- `GMAIL_CLIENT_SECRET` — من Google Cloud Console
- `GMAIL_REDIRECT_URI` — افتراضي `http://localhost:8080/auth/gmail/callback`
- `GMAIL_DIGEST_ROOT` — جذر بيانات (افتراضي `~/gmail-daily-digest`)
- `OLLAMA_HOST` — افتراضي `http://localhost:11434`
- `OLLAMA_MODEL` — افتراضي `llama3.1:8b`