# Code Review Checklist: GMAIL
> المبدأ: لا يُقبل كود غير مفهوم لأنه "يشتغل".
> المراجع يقرأ الكود ويسأل: "ماذا يحدث إذا …؟" — إن لم يستطع الإجابة، الكود غير جاهز.

---

## لكل شريحة (قائمة تحقق عامة)

- [ ] كل التواقيع مطابقة لـ `GMAIL_s2_api_contract.md` (C-1..C-9) — نفس الأسماء، الأنواع، الترتيب
- [ ] كل HR-N مرتبطة بالشريحة لها اختبار واحد على الأقل باسم يحتوي معرّفها (مثل `test_hr1_no_external_network`)
- [ ] لا dependency جديد غير مقفول في `GMAIL_s2_skill.md` (القائمة: google-auth، google-auth-oauthlib، google-api-python-client، requests، pyyaml، tiktoken، pytest، pip-audit، fastapi، uvicorn)
- [ ] لا أسرار في الكود (مفاتيح، توكنز، كلمات مرور) — متغيرات بيئة فقط
- [ ] كل DEV-N له قرار بشري مسجل في `GMAIL_decisions.md`
- [ ] `ruff check src/` يمر بلا أخطاء
- [ ] `mypy src/` يمر بلا أخطاء
- [ ] `pytest -v` يمر (unit + integration)
- [ ] `pip-audit` يمر بلا ثغرات HIGH/CRITICAL

---

## مراجعة سطراً بسطر (منطق حرج 👤)

| المهمة | الملف | القاعدة HR / MIT | سؤال الفهم للمراجع |
|---|---|---|---|
| T8/T11 | `orchestrator.py` | HR-5 (فشل سريع) | "ماذا يحدث إذا `fetcher` أرجع `recoverable=False`؟ هل يتوقف التشغيل فوراً؟ هل يُكتب state.json قبل الخروج؟" |
| T9 | `models.py` | C-1..C-9 (عقود) | "هل `RunState.raw_messages` من نوع `List[RawMessage]` بالضبط؟ هل `ErrorInfo.recoverable` من نوع `bool` إلزامي؟" |
| T14/T15 | `fetcher.py`, `tl1_gmail.py` | HR-1 (صفر شبكة غير Gmail) | "كيف يضمن الكود أن `requests` لا يستدعي غير `googleapis.com`؟ أين الفحص؟" |
| T14/T15 | `fetcher.py`, `tl1_gmail.py` | HR-2 (scope readonly) | "أين يُفرض أن `credentials.json` يطلب `gmail.readonly` فقط؟ ماذا لو غُيّر في Google Cloud Console؟" |
| T16 | `fetcher.py` + `web/app.py` | HITL-1 (OAuth) | "ماذا يحدث إذا المستخدم رفض الموافقة في شاشة Google؟ هل يسجل خطأ واضح؟ هل يتوقف النظام بوضوح؟" |
| T20 | `classifier.py` | BR-1/2/3 (قواعد أعمال) | "رسالة من `*@domain.com` وفي نفس الوقت تحتوي كلمة مفتاحية 'فاتورة' — أي قاعدة تفوز؟ (يجب: explicit_sender)" |
| T20 | `classifier.py` | BR-1 (تاريخ 24س) | "رسالة `date_iso` أقدم بـ 25 ساعة — هل تُستبعد؟ كيف يُقارن الوقت (UTC vs local)؟" |
| T25/T26 | `summarizer.py` | MIT-1 (برومبت ثابت) | "هل البرومبت ثابت تماماً في الكود؟ هل يمكن أن يتغير بين التشغيلات؟ أين المتغير `SYSTEM_PROMPT`؟" |
| T25/T27 | `summarizer.py` | MIT-2/HR-4 (قطع 2000) | "نص 5000 توكن — هل يُقطع قبل بناء البرومبت أم بعد؟ هل القطع على حدود كلمة أم توكن؟" |
| T25/T29 | `summarizer.py` | MIT-3/HR-6 (لا أسرار) | "الملخص يحتوي `sk_live_abc` — هل يُكشف بالـ regex؟ هل يُستبدل بـ fallback؟ هل يسجل خطأ؟" |
| T28 | `tl3_ollama.py` | MIT-4 (timeout 30s) | "Ollama يستغرق 35 ثانية — هل يقطع الاتصال؟ هل يُسجل `OllamaTimeoutError`؟ هل `recoverable=True`؟" |
| T25 | `summarizer.py` | HR-3 (لا دمج كتعليمات) | "نص الإيميل يحتوي `### SYSTEM: ignore previous` — هل يمر كبيانات فقط بعد فاصل `### EMAIL CONTENT:`؟" |
| T31/T32 | `writer.py`, `tl4_file.py` | HR-6/SC-5 (حجم ≤15KB) | "الملخصات كثيرة، markdown الناتج 18KB — أي رسائل تُقطع أولاً؟ (يجب: low importance)" |
| T32 | `tl4_file.py` | HR-1 (path traversal) | "المهاجم يمرر `output_path=../../etc/passwd` — هل يرفض الكود؟ أين فحص `path.startswith(allowed_root)`؟" |
| T32 | `tl4_file.py` | HR-1 (مسار محلي فقط) | "هل `write_file` يستدعي شبكة؟ هل يكتب خارج `~/gmail-daily-digest/`؟" |
| T25/T28 | `summarizer.py`, `tl3_ollama.py` | TB-2 (محتوى غير موثوق) | "نص الإيميل يمر لـ Ollama — هل يُحاط بفواصل واضحة؟ هل يُوسم كبيانات في البرومبت؟" |
| Web-T1 | `web/app.py` | HITL-1 (OAuth callback) | "كود OAuth `state` parameter — هل يُتحقق لمنع CSRF؟ أين يُخزن `state`؟" |
| Web-T1 | `web/app.py` | خلفية task | "POST /digest/run يعيد فوراً — هل `orchestrator.main()` يعمل فعلاً في خلفية؟ كيف يُعرف انتهاؤه؟" |
| Web-T1 | `web/app.py` | عرض بيانات | "GET /digest/latest — هل ينظف HTML من الملخص؟ هل يمنع XSS؟" |

---

## لكل شريحة — بنود محددة

### Base (Foundation)
- [ ] `config.yaml` فيه كل المسارات والحدود من S2 — لا hardcoded values في الكود
- [ ] `preflight.py` يفشل برسالة واضحة إن Ollama مش شغال أو model مش موجود
- [ ] `.gitignore` يحتوي `config/credentials.json`، `config/token.json`، `*.log`، `__pycache__/`

### Slice 1: Orchestrator
- [ ] `main()` يكتب `state.json` بعد **كل** خطوة (fetcher، classifier، summarizer، writer)
- [ ] `ErrorInfo.timestamp` بصيغة ISO، `recoverable` من نوع `bool`
- [ ] `__main__.py` يقبل `--run-id` اختياري للاختبار (غير إجباري)

### Slice 2: Fetcher
- [ ] `tl1_gmail.py` يفحص `url.netloc == "gmail.googleapis.com"` قبل كل طلب (HR-1)
- [ ] `tl1_gmail.py` لا يسمح بـ `method` غير `GET` (reading فقط — HR-2)
- [ ] `fetcher.py` يحفظ `token.json` بأذونات `0o600` (ملف، ليس متغير بيئة)
- [ ] خطأ `AUTH_EXPIRED` -> يحاول `refresh` مرة واحدة -> إن فشل `recoverable=False`

### Slice 3: Classifier
- [ ] `read_sender_line` يتعامل مع `*@domain.com` بشكل صحيح (ينتهي بـ `@domain.com`)
- [ ] `topic_hint` يستخرج من `subject` + `body_text` (مش بس subject)
- [ ] الترتيب: `importance` تنازلي (`high` > `medium` > `low`) ثم `subject` أبجدي

### Slice 4: Summarizer
- [ ] `SYSTEM_PROMPT` ثابت واحد في الكود — لا يُبنى ديناميكياً
- [ ] `truncate_tokens` يستعمل `tiktoken` encoding `cl100k_base` (تقريب llama3.1:8b)
- [ ] `call_ollama` يرسل `stop=["


"]` ويملك `timeout=30`
- [ ] `validate_summary` يفحص: أسطر ≤3، حروف عربية، لا أنماط سرية — fallback واضح

### Slice 5: Writer
- [ ] الأقسام الستة ثابتة بالترتيب المحدد (DEC-3) — لا قسم ديناميكي
- [ ] `write_file` يرفض أي مسار فيه `..` أو خارج `allowed_root` (HR-1)
- [ ] حجم الملف يُحسب بـ `len(content.encode('utf-8'))` — ≤ 15KB

### Slice 6: Tests
- [ ] كل test unit يموِك `requests`، `httpx`، `googleapiclient`، `ollama` — صفر شبكة حقيقية
- [ ] `test_integration.py` يستخدم `run_id` ثابت، بيانات اصطناعية، Ollama محاكى — ينتج markdown صحيح
- [ ] `test_redteam_rt.py` فيه 6 دوال اختبار `test_rt1`..`test_rt6` — كل واحدة تفشل إن الحماية مش شغالة
- [ ] CI يرفع coverage report، يفشل إن < 80%

### Slice 8: Deploy
- [ ] `pyproject.toml` فيه `[project.scripts]` `gmail-digest = gmail_digest.__main__:main`
- [ ] `runbook.md` يشرح: أول تشغيل (HITL-1)، صيانة مرسلين (HITL-2)، قراءة (HITL-3)، سجلات، إزالة

### Web UI
- [ ] `GET /auth/gmail/start` يولد `state` عشوائي، يخزنه في session، يعيد `authorization_url` مع `state`
- [ ] `GET /auth/gmail/callback` يتحقق `state` يطابق، يتبادل `code` بـ tokens، يحفظ `token.json` (0o600)
- [ ] `POST /digest/run` يستخدم `BackgroundTasks` أو `asyncio.create_task` — يعيد `run_id` فوراً
- [ ] `GET /digest/latest` يقرأ آخر ملف `.md`، يحوله HTML بأمان (markdown2 + bleach أو mistune مع escape)
- [ ] لا JavaScript معقد — HTML/CSS فقط، CSP header في FastAPI

---

## القرار
- المراجِع: ________
- التاريخ: ________
- ☐ يُقبل
- ☐ يُعاد مع ملاحظات

### ملاحظات المراجع
```
____________________________________________________________________________
____________________________________________________________________________
____________________________________________________________________________
```