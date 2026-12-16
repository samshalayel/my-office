# Repo Map: GMAIL
> هيكل المشروع المتفق عليه. أي ملف خارج هذا الهيكل يحتاج موافقة الإنسان.

## الشجرة
```
GMAIL/
├── config/
│   ├── config.yaml              # إعدادات (مسارات، حدود) — مصدر حقيقة HR-4/HR-6/K-3/K-8/SC-5
│   ├── credentials.json         # OAuth client_id/secret — gitignored، ⏸ موافقة صاحب الحساب
│   └── important-senders.txt    # قائمة مرسلين — المستخدم يحرره (HITL-2، TB-3، K-11)
├── scripts/
│   ├── preflight.py             # فحوص مسبقة (EV-1، RISK-3، SC-1)
│   ├── run_daily.sh             # غلاف cron (K-4، EV-1)
│   └── uninstall.sh             # إزالة (RB-1، K-3/12)
├── src/
│   └── gmail_digest/
│       ├── __init__.py
│       ├── __main__.py          # نقطة دخول CLI — يستدعي orchestrator.main() (EV-1، T10)
│       ├── config.py            # يحمل config.yaml، يوفر paths/limits (T3، HR-4/6، K-3/8)
│       ├── models.py            # Pydantic models: RunState, RawMessage, ClassifiedMessage, MessageSummary, ErrorInfo (C-1..C-9، T9)
│       ├── preflight.py         # يفحص Python، Ollama، model، credentials، dirs (T6، EV-1، RISK-3)
│       ├── time.py              # get_today_window() -> (start_iso, end_iso) لآخر 24س (T12، BR-1، EV-1)
│       ├── orchestrator.py      # main(run_id, started_at) -> RunState — تسلسل ثابت، فشل سريع (T8، T11، HR-5، DEC-2/5، C-1)
│       ├── fetcher.py           # GmailFetcher: authenticate(), fetch_messages() -> List[RawMessage] (T14، AGT-2، TL-1، C-2، TB-1)
│       ├── classifier.py        # classify_messages(raw, senders) -> List[ClassifiedMessage] (T20، AGT-3، BR-1/2/3، C-4)
│       ├── summarizer.py        # Summarizer.summarize() -> List[MessageSummary] (T25، AGT-4، TL-3، MIT-1/2/3/4، HR-3/4/6، C-5/8)
│       ├── writer.py            # write_digest(summaries, run_id) -> output_path (T31، AGT-5، TL-4، DEC-3، C-6/7/9)
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── tl1_gmail.py         # gmail_api_call() — retry، timeout، HR-1/2 (T15، TL-1، C-2)
│       │   ├── tl2_senders.py       # read_sender_list() -> List[str] (T21، TL-2، TB-3، K-11، C-3)
│       │   ├── tl3_ollama.py        # call_ollama(prompt) -> str — POST localhost:11434 (T28، TL-3، MIT-4، TB-2، C-5)
│       │   └── tl4_file.py          # write_file(path, content) -> {written, bytes, path} (T32، TL-4، HR-1/6، C-6/9، K-3/8/12)
│       └── web/
│           ├── __init__.py
│           ├── app.py               # FastAPI: /auth/gmail/start، /auth/gmail/callback، /digest/run، /digest/latest، /digest/status/{run_id}، /health (Web UI، HITL-1/3)
│           ├── templates/
│           │   ├── base.html            # Layout RTL أساسي
│           │   ├── oauth_callback.html  # صفحة بعد موافقة Google
│           │   └── digest.html          # عرض markdown الملخص
│           └── static/
│               └── style.css        # CSS بسيط RTL عربي
├── tests/
│   ├── test_unit_fetcher.py       # Mock Gmail API، تحقّق تحويل، أخطاء توكن (T19، EV-1، TB-1)
│   ├── test_unit_classifier.py    # قواعد BR-1/2/3، حدود، *@domain، لا ملف (T24، BR-1/2/3)
│   ├── test_unit_summarizer.py    # برومبت ثابت، قطع 2000، mock Ollama، كشف أسرار (T30، RT-1/3/4/5 seeds)
│   ├── test_unit_writer.py        # Markdown قالب، أحجام، مسارات آمنة (T34، EV-6، SC-5)
│   ├── test_integration.py        # E2E: بيانات اصطناعية، run_id ثابت، Ollama محاكى -> markdown (T37، EV-1..6، SC-1..5)
│   └── test_redteam_rt.py         # RT-1..6 بذور: حقن، وكالة، أسرار، استهلاك، تسريب برومبت، سلسلة توريد (T38، TH-1..5/7)
├── .github/workflows/
│   └── ci.yml                     # ruff، mypy، pytest (unit+integration)، pip-audit، matrix 3.10/3.11/3.12 (T39، TH-7/RT-6، SC-1)
├── pyproject.toml                 # deps مثبتة، [project.scripts] gmail-digest، [tool.pytest]، [tool.ruff]، [tool.mypy] (T2، T35، T41، DEC-6)
├── pytest.ini                     # تكوين pytest إضافي إن لزم (T35)
├── README.md                      # متطلبات، تشغيل يومي، صيانة مرسلين، استكشاف أخطاء (T7، HITL-3، K-4)
└── docs/
    ├── deploy.md                  # systemd timer / cron entry (T42، K-4، EV-1)
    └── runbook.md                 # أول تشغيل (HITL-1)، صيانة مرسلين (HITL-2)، قراءة (HITL-3)، سجلات، أخطاء، إزالة (T43، RB-1)
```

## الربط: المسار ↔ المكوّن (S2) ↔ العقود C-N ↔ المهام ↔ الطبقة
| المسار | المكوّن (S2) | العقود C-N | المهام | الطبقة |
|---|---|---|---|---|
| `config/config.yaml` | — | — | T3 | Config |
| `config/credentials.json` | HITL-1, K-1 | — | T4 (blocked) | Config |
| `config/important-senders.txt` | TL-2, TB-3, K-11 | C-3 | T5, T21 | Config |
| `scripts/preflight.py` | — | — | T6 | Scripts |
| `scripts/run_daily.sh` | — | — | T13 | Scripts |
| `scripts/uninstall.sh` | RB-1 | — | T45 | Scripts |
| `src/gmail_digest/__main__.py` | AGT-1 entry | C-1 | T10 | CLI |
| `src/gmail_digest/config.py` | — | — | T3 | Config Loader |
| `src/gmail_digest/models.py` | State, all messages | C-1..C-9 | T9 | Models |
| `src/gmail_digest/preflight.py` | — | — | T6 | Validation |
| `src/gmail_digest/time.py` | BR-1 helper | — | T12 | Utils |
| `src/gmail_digest/orchestrator.py` | AGT-1 | C-1, HR-5 | T8, T11 | Orchestrator |
| `src/gmail_digest/fetcher.py` | AGT-2, TL-1 | C-2, TB-1 | T14, T17, T18 | Fetcher |
| `src/gmail_digest/tools/tl1_gmail.py` | TL-1 | C-2, HR-1, HR-2 | T15 | Tool |
| `src/gmail_digest/classifier.py` | AGT-3 | C-4, BR-1/2/3 | T20, T23 | Classifier |
| `src/gmail_digest/tools/tl2_senders.py` | TL-2 | C-3, TB-3, K-11 | T21 | Tool |
| `src/gmail_digest/summarizer.py` | AGT-4, TL-3 | C-5, C-8, TB-2 | T25, T26, T27, T29 | Summarizer |
| `src/gmail_digest/tools/tl3_ollama.py` | TL-3 | C-5, MIT-4, TB-2 | T28 | Tool |
| `src/gmail_digest/writer.py` | AGT-5, TL-4 | C-6, C-7, C-9 | T31, T33 | Writer |
| `src/gmail_digest/tools/tl4_file.py` | TL-4 | C-6, C-9, HR-1, HR-6 | T32 | Tool |
| `src/gmail_digest/web/app.py` | Web UI (HITL-1/3) | — | Web-new | Web |
| `src/gmail_digest/web/templates/*.html` | Web UI | — | Web-new | Web |
| `src/gmail_digest/web/static/style.css` | Web UI | — | Web-new | Web |
| `tests/test_unit_*.py` | Unit tests | EV-1..6 | T19, T24, T30, T34 | Tests |
| `tests/test_integration.py` | Integration | EV-1..6, SC-1..5 | T37 | Tests |
| `tests/test_redteam_rt.py` | Redteam seeds | RT-1..6, TH-1..5/7 | T38 | Tests |
| `.github/workflows/ci.yml` | CI | TH-7, RT-6, SC-1 | T39 | CI |
| `pyproject.toml` | Packaging, deps | DEC-6, TH-7 | T2, T35, T41 | Packaging |
| `README.md` | Docs | HITL-3, K-4 | T7 | Docs |
| `docs/deploy.md` | Deploy | K-4, EV-1 | T42 | Docs |
| `docs/runbook.md` | Runbook | HITL-1/2/3, RB-1 | T43, T44 | Docs |

## الإعداد
- **متغيرات البيئة المطلوبة** (أسماء فقط — بلا قيم أبداً):
  - `GMAIL_CLIENT_ID`
  - `GMAIL_CLIENT_SECRET`
  - `GMAIL_REDIRECT_URI` (افتراضي `http://localhost:8080/auth/gmail/callback`)
  - `GMAIL_DIGEST_ROOT` (افتراضي `~/gmail-daily-digest`)
  - `OLLAMA_HOST` (افتراضي `http://localhost:11434`)
  - `OLLAMA_MODEL` (افتراضي `llama3.1:8b`)

- **أوامر التشغيل والاختبار**:
  ```bash
  # تثبيت محلي
  pip install -e .

  # CLI يدوي
  gmail-digest

  # اختبارات
  pytest -v
  pytest --cov=src/gmail_digest --cov-report=term-missing

  # جودة
  ruff check src/
  mypy src/
  pip-audit

  # ويب تطوير
  uvicorn gmail_digest.web.app:app --reload --port 8080
  ```

- **نشر يومي** (اختر واحداً):
  - systemd: `gmail-digest.service` (Type=oneshot) + `gmail-digest.timer` (OnCalendar=daily، Persistent=true)
  - cron: `@daily /path/to/scripts/run_daily.sh` (يرى `docs/deploy.md`)