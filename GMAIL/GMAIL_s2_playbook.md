# Playbook: GMAIL — S2 Architecture & Threats

## 1. الصورة الكبيرة (60 ثانية)
نظام Python محلي يعمل يومياً عبر cron: يقرأ آخر 24 ساعة من Gmail (OAuth readonly) → يصنّف بأهمية (قائمة مرسلين + كلمات مفتاحية) → يلخّص أعلى 10-20 رسالة بنموذج Ollama llama3.1:8b محلياً (برومبت ثابت، قطع 2000 توكن) → يكتب ملف Markdown واحد في `~/gmail-daily-digest/YYYY/YYYY-MM-DD.md` بأقسام (مهم أولاً → حسب الموضوع).  
**نقاط توقف إنسان:** HITL-1 OAuth consent (أول مرة)، HITL-2 صيانة قائمة المرسلين (يدوي)، HITL-3 مراجعة الملخص (اختياري).  
**حدود الثقة:** TB-1 (استجابة Gmail)، TB-2 (نص الإيميل لـ Ollama)، TB-3 (ملف مرسلين مستخدم).  
**حمايات:** برومبت ثابت (MIT-1)، قطع ثابت (MIT-2)، تعليمات لا أسرار (MIT-3)، timeout (MIT-4)، أدوات مسموحة صراحة (MIT-5/HR-1).

## 2. الجراف المعماري
```mermaid
flowchart TD
  SCHED[("مجدول يومي (cron)")] --> AGT1["Scheduler/Orchestrator (AGT-1)
كود Python main()"]
  AGT1 --> AGT2["OAuth & Gmail Fetcher (AGT-2)
GmailFetcher class"]
  AGT2 -.->|يستدعي| TL1[("Gmail API Client (TL-1)
google-auth + googleapiclient")]
  TB1[>"Gmail API Response (TB-1)
خطر: LLM01 Prompt Injection"] --> AGT2
  AGT2 -->|C-2: List[RawMessage]| AGT3["Classifier (AGT-3)
classify_messages()
قواعد BR-1/BR-2 حتمية"]
  AGT3 -.->|يستدعي| TL2[("Sender List Reader (TL-2)
قراءة ملف محلي")]
  TB3[>"Sender List File (TB-3)"] --> TL2
  AGT3 -->|C-4: List[ClassifiedMessage]
أعلى 10-20 مرتبة| AGT4["Summarizer (AGT-4)
Summarizer class
Ollama llama3.1:8b"]
  AGT4 -.->|يستدعي| TL3[("Ollama Client (TL-3)
HTTP localhost:11434")]
  TB2[>"Email Body (TB-2)
خطر: LLM01 Prompt Injection"] --> AGT4
  AGT4 -->|C-5: List[MessageSummary]| AGT5["Markdown Writer (AGT-5)
write_digest()"]
  AGT5 -.->|يستدعي| TL4[("File Writer (TL-4)
كتابة ملف محلي")]
  AGT5 --> FILE[("YYYY-MM-DD.md
~/gmail-daily-digest/YYYY/")]
  HITL1{{"OAuth Consent (HITL-1)
أول مرة فقط"}} -.->|أول مرة| AGT2
  HITL2{{"Sender List Edit (HITL-2)
عند رغبة المستخدم"}} -.->|يدوي| TB3
  HITL3{{"Digest Review (HITL-3)
اختياري"}} -.->|قراءة| FILE
  
  classDef agent fill:#e3f2fd,stroke:#1976d2,stroke-width:2px;
  classDef tool fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
  classDef hitl fill:#fce4ec,stroke:#c2185b,stroke-width:2px,stroke-dasharray: 5 5;
  classDef tb fill:#ffebee,stroke:#d32f2f,stroke-width:2px;
  classDef file fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
  class AGT1,AGT2,AGT3,AGT4,AGT5 agent;
  class TL1,TL2,TL3,TL4 tool;
  class HITL1,HITL2,HITL3 hitl;
  class TB1,TB2,TB3 tb;
  class FILE file;
```

**على كل وكيل:** النموذج (AGT-4 فقط: Ollama llama3.1:8b محلياً)  
**على كل حد ثقة:** TB-1/TB-2 → MIT-1/MIT-2/HR-3، TB-3 → خطر منخفض محلي  
**على كل حماية:** MIT-1 (برومبت ثابت) في AGT-4/TL-3، MIT-2 (قطع 2000) في AGT-4، MIT-3 (لا أسرار) في برومبت AGT-4، MIT-4 (timeout 30ث) في TL-3، MIT-5 (أدوات صريحة) في كود main

## 3. القرارات (ADR مصغّرة)

### ADR-1: الإطار = كود Python عادي (بلا إطار وكلاء)
- **القرار المقترح:** DEC-6 = أ) كود Python عادي
- **السبب:** DEC-1=Workflow ثابت، DEC-2=خطي بسيط، K-5/K-6 (محلي/صفر تكلفة)، SC-1/SC-3 (بساطة/وقت) — أطر الوكلاء تضيف تعقيد بلا فائدة لمسار ثابت
- **البدائل المرفوضة:** LangGraph (حالة موزعة، checkpoints، interrupts — زائد)، CrewAI (فرق أدوار — زائد)، OpenAI/Claude SDK (مرتبط بمزوّد — NG-7)
- **الأثر:** S3/S4 أبسط (مهام كود مباشر)، تكلفة صفر، تدقيق كامل، لا تبعيات إطار
- **يحتاج قرار بشري؟** لا — محسوم بالتفويض (الآلة تقود)

### ADR-2: نموذج AGT-4 = Ollama llama3.1:8b محلياً
- **القرار المقترح:** DEC-7 = Ollama llama3.1:8b
- **السبب:** K-9 (نموذج محلي افتراضي)، K-5/K-6 (صفر تكلفة اشتراك، خصوصية كاملة)، سياق 8192 توكن يكفي للبرومبت + 2000 توكن جسم + ملخص، يدعم العربية
- **البدائل المرفوضة:** نموذج خارجي (OpenAI/Claude — NG-7، تكلفة، خصوصية)، نموذج أصغر (phi3:mini — جودة عربية أقل)، نموذج أكبر (llama3.1:70b — حديد ثقيل، K-5)
- **الأثر:** TL-3 يستدعي HTTP محلي، برومبت ثابت، قطع 2000 توكن، timeout 30ث
- **يحتاج قرار بشري؟** لا — محسوم بالتفويض (الآلة تقود) — ⏸ قبول خطر Prompt Injection يبقى للإنسان

### ADR-3: حالة وذاكرة = ملفات محلية فقط (لا DB)
- **القرار المقترح:** DEC-8 = ملفات محلية
- **السبب:** K-5 (محلي)، K-6 (صفر تكلفة)، K-8 (مسار ثابت)، K-3 (ملف .md واحد يومياً) — لا حاجة لـ SQLite/Redis/Cloud
- **البدائل المرفوضة:** SQLite (تعقيد، ملف إضافي)، Redis (خادم، تعقيد)، سحابة (NG-3/NG-7)
- **الأثر:** State في الذاكرة أثناء التشغيل، ملفات دائمة: token.json، important-senders.txt، YYYY-MM-DD.md، state.json
- **يحتاج قرار بشري؟** لا — محسوم بالتفويض

### ADR-4: حماية Prompt Injection = برومبت ثابت + قطع + تعليمات
- **القرار المقترح:** MIT-1 + MIT-2 + MIT-3 (مطبقة معاً)
- **السبب:** TB-1/TB-2 يدخلان محتوى غير موثوق للـ LLM — LLM01 حرج — طبقات حماية متعددة (Defense in Depth)
- **البدائل المرفوضة:** حماية واحدة فقط (غير كافية)، فلترة مسبقة بـ LLM (تكلفة، تعقيد، حلقة)، تجاهل الخطر (NG-9, EV-7)
- **الأثر:** برومبت AGT-4 ثابت تماماً، نص الإيميل في قسم بيانات فقط، قطع 2000 توكن، تعليمات "لا تنسخ أسرار"
- **يحتاج قرار بشري؟** ⚠ **نعم** — قبول خطر残留 (Residual Risk) للإنسان عند البوابة (سجل التفويض)

## 4. التكلفة والأداء
| البند | التقدير [تقدير] | طريقة الحساب |
|---|---|---|
| استدعاء Ollama لكل رسالة | ~50-200ms [تقدير] | llama3.1:8b على CPU عادي (Apple M / Ryzen 7)، سياق ~2500 توكن (برومبت + 2000 جسم) |
| 15 رسالة × استدعاء | ~0.75-3 ثوانٍ [تقدير] | متسلسل (لا توازي — بساطة، DEC-5) |
| Gmail API (جلب 50 رسالة) | ~1-3 ثوانٍ [تقدير] | طلب واحد list + batch get، quota يومي 1B+ كافٍ |
| إجمالي وقت التشغيل | **متوسط 10-30 ثانية** [تقدير] | بعيد عن SC-3 (<300 ث) و EV-5 (<300 ث، متوسط 120 ث) |
| تكلفة مالية | **صفر** [تقدير] | لا اشتراكات، حديد محلي فقط (K-5/K-6) — RAM ~4.7GB للنموذج |
| حجم ملف ملخص | 3-8 KB [تقدير] | 15 رسالة × ~200 حرف = 3KB، حد 15KB (HR-6/SC-5) |

## 5. خريطة التدفق
| UF-1: Daily Scheduled Run | الخطوة | العقدة | العقد (C-N) | الحالة (اقرأ/اكتب) | HITL/TB |
|---|---|---|---|---|---|
| 1 | بدء مجدول | SCHED → AGT-1 | C-1: {run_id, started_at} | يكتب: run_id, started_at | — |
| 2 | جلب Gmail | AGT-2 → TL-1 | C-2: List[RawMessage] | يكتب: raw_messages | TB-1 (استجابة Gmail) |
| 3 | قراءة مرسلين | AGT-3 → TL-2 | C-3: List[str] | يقرأ: important-senders.txt | TB-3 (ملف مستخدم) |
| 4 | تصنيف | AGT-3 | C-4: List[ClassifiedMessage] | يقرأ: raw_messages، يكتب: classified_messages | TB-2 (يمر الجسم) |
| 5 | تلخيص | AGT-4 → TL-3 | C-5: List[MessageSummary] | يقرأ: classified_messages، يكتب: summaries | TB-2 (جسم لـ Ollama) — MIT-1/2/3/4 |
| 6 | كتابة ملف | AGT-5 → TL-4 | C-6: {output_path, content_md} | يقرأ: summaries، يكتب: output_path | — |
| 7 | ملف نهائي | AGT-5 | C-7: YYYY-MM-DD.md | — | HITL-3 (اختياري) |

## 6. كيف تتحقق أن S3/S4 التزما بهذه المعمارية
1. **لا إطار وكلاء في الكود** — لا `langgraph`، `crewai`، `openai-agents`، `anthropic` imports في الكود الرئيسي
2. **دالة main() واحدة** تستدعى من cron — التسلسل الخطي AGT-1→2→3→4→5 ظاهر في الكود
3. **AGT-4 فقط يستدعي Ollama** — لا استدعاء LLM في AGT-1/2/3/5، ولا أداة غير TL-3 في AGT-4
4. **برومبت AGT-4 ثابت تماماً** — لا دمج نص إيميل كتعليمات، فاصل `### EMAIL CONTENT:` واضح، قطع 2000 توكن قبل الإرسال
5. **صفر مكالمات شبكة غير Gmail** — grep الكود: لا `requests`/`httpx`/`aiohttp` لغير `googleapis.com` و `localhost:11434`
6. **OAuth scope = gmail.readonly فقط** — في إعدادات TL-1، لا scope كتابة
7. **ملفات فقط: token.json, important-senders.txt, YYYY-MM-DD.md, state.json** — لا SQLite، لا Redis، لا سحابة
8. **فشل سريع** — أي استثناء غير معالج في main() → يسجل في state.json/errors، يتوقف، لا ملف ذلك اليوم
9. **HR-1 إلى HR-6 مطبقة كنقاط تحقق في الكود** (assertions أو اختبارات وحدة)
10. **EV-1 إلى EV-9 مغطاة بخطط اختبار في S5** — كل معيار قبول له اختبار آلي/يدوي