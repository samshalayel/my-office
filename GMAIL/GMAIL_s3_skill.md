# Skill: GMAIL — S3 Slices & Tasks
> أوامر مباشرة للموديل — لا سرد، لا أسئلة. هذا الملف يُقرأ في S4/S5 للبناء والاختبار.

## المبدأ الحاكم
- **بناء לפי الشرائح بالتسلسل** — Slice 1 → 8، كل مهمة [tag-TN] وحدة عمل مستقلة.
- **العقد ملزمة** — api_contract.md (C-1..C-9)، threat_model.md (TH/MIT/RT)، decisions.md (DEC-1..DEC-8) — أي تعارض: هذه المراجع تفوز.
- **لا إطار وكلاء** — كود Python عادي، دالة main() خطية، صفر تبعيات إطار (DEC-6).
- **نموذج واحد محلي** — AGT-4 فقط يستدعي Ollama llama3.1:8b عبر TL-3 (DEC-7).
- **فشل سريع** — أي استثناء غير معالج → يسجل، يتوقف التسلسل، لا ملف ذلك اليوم (HR-5، DEC-5).
- **صفر شبكة غير Gmail** — grep الكود: لا requests/httpx لغير googleapis.com و localhost:11434 (HR-1).

## قائمة المهام التنفيذية (مرجع سريع)
| الشريحة | المهام [tag-TN] | المخرج الرئيسي |
|---|---|---|
| 1 Setup | T1..T7 | هيكل مشروع، pyproject.toml، config.yaml، credentials.json، important-senders.txt، preflight.py، README |
| 2 Orchestrator | T8..T13 | orchestrator.py (main)، نماذج بيانات، __main__.py، state.json، get_today_window، run_daily.sh |
| 3 Gmail Fetcher | T14..T19 | gmail_fetcher.py (GmailFetcher، TL-1)، OAuth flow، تحويل RawMessage، معالجة أخطاء، اختبارات وحدة |
| 4 Classifier | T20..T24 | classifier.py (classify_messages)، TL-2 (read_sender_list)، استخراج موضوع، قطع 20، اختبارات وحدة |
| 5 Summarizer | T25..T30 | summarizer.py (Summarizer)، برومبت ثابت MIT-1، قطع 2000 MIT-2، TL-3 (Ollama Client)، تحقق مخرجات، اختبارات وحدة + RT بذور |
| 6 Writer | T31..T34 | digest_writer.py (write_digest)، TL-4 (File Writer)، مجلدات، اختبارات وحدة |
| 7 Tests/CI | T35..T40 | pytest.ini، unit tests، integration test، redteam tests (RT-1..6)، CI workflow، run_redteam.py |
| 8 Deploy | T41..T45 | pyproject.toml [scripts]، systemd timer/cron، runbook.md، RB-1 uninstall، uninstall.sh |

## قواعد كود صارمة (من HR-N)
- **HR-1**: `assert` في TL-1: `url.startswith("https://gmail.googleapis.com")`
- **HR-2**: OAuth config: `scopes = ["https://www.googleapis.com/auth/gmail.readonly"]` فقط
- **HR-3**: برومبت AGT-4 ثابت — لا f-string يدمج body في التعليمات — فاصل `### EMAIL CONTENT:` فقط
- **HR-4**: `truncate_tokens(body, 2000)` قبل البرومبت — باستخدام tiktoken cl100k_base
- **HR-5**: `main()` في try/except واحد — أي استثناء → `state.errors.append(...)`، `write_state()`، `sys.exit(1)`
- **HR-6**: `assert len(content_md.encode()) <= 15_000` في TL-4 — قطع low importance أولاً

## نقاط انتظار موافقة الإنسان (⏸) — لا توقف العمل، تابع بالأسلم
| البند | ما ينتظر | البديل المؤقت (الأسلم) |
|---|---|---|
| OAuth credentials حقيقية | موافقة صاحب الحساب على وصل Gmail | تطوير بـ mock Gmail API، token.json تجريبي |
| أول تشغيل على بيانات إنتاج | قرار صريح | بيانات اصطناعية في الاختبارات فقط |
| قبول خطر Prompt Injection المتبقي (TH-1) | موافقة صريحة على RISK-1 | حماية MIT-1/2/5/HR-3 مطبقة، تطوير مستمر |
| قبول خطر تسريب سر عبر هلوسة (TH-3) | موافقة صريحة على RISK-2 | MIT-3 + HR-6 مطبقة، مراقبة يدوية HITL-3 |
| قرار Go/No-Go للإنتاج | موافقة الإنسان | يبقى في بيئة تطوير/اختبار |

## أوامر للبنّاء (S4)
1. ابدأ بـ `scripts/preflight.py` — إن فشل: أصلح البيئة قبل أي كود.
2. نفّذ الشرائح 1-6 بالتسلسل — كل شريحة: كود → اختبارات وحدة → تمر → التالية.
3. شريحة 7: اختبارات التكامل + redteam (محاكاة في CI، حقيقي يدوي).
4. شريحة 8: تعبئة، توثيق، systemd — لا كود منطق.
5. **كل مهمة [tag-TN] = commit واحد على الأقل** — رسالة: `feat(T{N}): {وصف مختصر}` — يسهل المراجعة.

## أوامر للمختبر (S5)
- شغّل `pytest -m unit` ثم `pytest -m integration` ثم `pytest -m redteam` (محاكاة).
- شغّل `scripts/run_redteam.py` يدوياً ضد Ollama حقيقي قبل قرار Go/No-Go.
- `pip-audit` في CI — أي HIGH/CRITICAL = فشل البناء (TH-7/RT-6).

## تتبع المعرّفات (لا تغيّر، لا تضيف)
- G/P/K/SC/U من PD/S0 — موروثة كما هي
- DEC-1..8 من S0/S1/S2 — محسومة (بالتفويض)
- AGT-1..5، TL-1..4، HITL-1..3، TB-1..3، C-1..9 — من S1/S2 — ثابتة
- HR-1..6، TH-1..5، MIT-1..5، RT-1..6 — من S2 — ثابتة
- [tag-T1]..[tag-T45] — من هذا الملف — ثابتة
- RB-1، RISK-1..5 — من S2/S3 — للاستخدام في S6
- أي معرّف جديد في S4/S5 يتبع الترقيم التسلسلي (DEV-N، BUG-N، T-HR-N، إلخ)