# Agent Contract: GMAIL
> المرجع الملزم الوحيد للحالة والأدوات والرسائل. أي تعارض — هذا الملف يفوز.

## الحالة (State)
نوع واحد يمر بين العقد (في الذاكرة أثناء التشغيل):

```typescript
interface RunState {
  // هوية التشغيل
  run_id: string;              // YYYYMMDD_HHMMSS — يكتبه AGT-1، يقرأه الكل
  started_at: string;          // ISO datetime — يكتبه AGT-1

  // بيانات الخطوات
  raw_messages: RawMessage[];                    // يكتبه AGT-2، يقرأه AGT-3 — مصدر TB-1
  classified_messages: ClassifiedMessage[];      // يكتبه AGT-3، يقرأه AGT-4 — يمر TB-2
  summaries: MessageSummary[];                   // يكتبه AGT-4، يقرأه AGT-5
  output_path: string;                           // يكتبه AGT-5

  // أخطاء
  errors: ErrorInfo[];          // يضيفه أي AGT، يقرأه AGT-1 للقرار (فشل سريع)
}

interface RawMessage {
  message_id: string;
  thread_id: string;
  subject: string;
  from_email: string;
  from_name: string;
  date_iso: string;            // ISO 8601
  body_text: string;           // نص عادي (مفضل)
  body_html?: string;          // HTML إن وجد
  snippet: string;             // معاينة Gmail
}

interface ClassifiedMessage {
  message_id: string;
  subject: string;
  from_email: string;
  from_name: string;
  date_iso: string;
  body_text: string;           // يمر لـ Ollama — TB-2
  importance: 'high' | 'medium' | 'low';
  matched_rule: 'explicit_sender' | 'keyword' | 'default';
  topic_hint: string;          // "فواتير" | "اجتماعات" | "متابعة" | "أخرى"
}

interface MessageSummary {
  message_id: string;
  subject: string;
  from_email: string;
  from_name: string;
  date_iso: string;
  summary_ar: string;          // عربي ≤ 3 أسطر
  importance: 'high' | 'medium' | 'low';
  topic_hint: string;
}

interface ErrorInfo {
  step: 'AGT-1' | 'AGT-2' | 'AGT-3' | 'AGT-4' | 'AGT-5' | 'TL-1' | 'TL-2' | 'TL-3' | 'TL-4';
  error_type: string;
  message: string;
  timestamp: string;
  recoverable: boolean;        // false = فشل سريع (HR-5)
}
```

**من يكتب/يقرأ كل حقل:**
| الحقل | يكتبه | يقرأه |
|---|---|---|
| run_id, started_at | AGT-1 | AGT-2,3,4,5 (للسياق/التدوين) |
| raw_messages | AGT-2 (via TL-1) | AGT-3 |
| classified_messages | AGT-3 | AGT-4 |
| summaries | AGT-4 (via TL-3) | AGT-5 |
| output_path | AGT-5 (via TL-4) | — |
| errors | أي AGT/TL | AGT-1 (لقرار التوقف) |

---

## عقود الأدوات (Tools)

### C-1: TL-1 Gmail API Client
- **المدخل (schema):**
  ```json
  {
    "refresh_token": "string",
    "max_results": "integer (default: 50)",
    "query": "string (default: 'newer_than:1d')"
  }
  ```
  قيود: `max_results` 1-100، `query` صيغة Gmail search syntax.
- **المخرج:**
  ```json
  {
    "messages": "RawMessage[]",
    "next_page_token": "string|null"
  }
  ```
  حالات الفشل: `AUTH_EXPIRED` (يحاول تجديد تلقائي)، `QUOTA_EXCEEDED`، `NETWORK_ERROR`، `INVALID_QUERY`.
- **الصلاحية:** قراءة فقط — `gmail.readonly` scope — على رسائل آخر 24 ساعة — المستخدم الحالي فقط.
- **الأثر الجانبي:** استدعاء شبكة HTTPS لـ `gmail.googleapis.com` — لا رجعة (قراءة فقط) — لا تحتاج HITL (إلا أول مرة HITL-1).
- **حدود:** مهلة 30 ثانية، quota يومي Gmail API (كافٍ)، حجم استجابة < 10MB.
- **الحماية المرتبطة:** HR-1 (صفر شبكة غير Gmail)، HR-2 (scope readonly)، TB-1 (محتوى غير موثوق).

### C-2: TL-2 Sender List Reader
- **المدخل (schema):**
  ```json
  { "file_path": "string (default: ~/gmail-daily-digest/important-senders.txt)" }
  ```
- **المخرج:**
  ```json
  { "senders": "string[]" }  // كل سطر: بريد كامل أو نطاق مثل *@domain.com
  ```
  حالات الفشل: `FILE_NOT_FOUND` (يعيد مصفوفة فارغة — كلمات مفتاحية افتراضية تعمل)، `PERMISSION_DENIED`.
- **الصلاحية:** قراءة فقط — ملف محلي يملكه المستخدم — AGT-3 فقط.
- **الأثر الجانبي:** قراءة ملف محلي — لا رجعة — لا تحتاج HITL (المستخدم يحرره يدوياً HITL-2).
- **حدود:** حجم ملف < 100KB، أسطر < 1000.
- **الحماية المرتبطة:** TB-3 (مستخدم يتحكم، خطر منخفض)، K-11.

### C-3: TL-3 Ollama Client
- **المدخل (schema):**
  ```json
  {
    "model": "string (fixed: llama3.1:8b)",
    "prompt": "string (البرومبت الثابت الكامل، ≤ 4096 توكن)",
    "options": {
      "temperature": 0.1,
      "num_predict": 500,
      "stop": ["


"]
    }
  }
  ```
  قيود: `model` ثابت، `temperature` منخفض للاتساق، `num_predict` يكفي لـ 3 أسطر عربية.
- **المخرج:**
  ```json
  {
    "response": "string",        // الملخص العربي
    "done": true,
    "eval_count": "integer",
    "eval_duration": "integer"
  }
  ```
  حالات الفشل: `OLLAMA_NOT_RUNNING`، `MODEL_NOT_FOUND`، `TIMEOUT` (30ث)، `CONTEXT_OVERFLOW` (لا يحدث مع قطع 2000).
- **الصلاحية:** قراءة/كتابة (يرسل برومبت، يستقبل رد) — عملية محلية `http://localhost:11434` — لا شبكة خارجية — AGT-4 فقط.
- **الأثر الجانبي:** استدعاء عملية Ollama محلية — لا رجعة (استنتاج فقط) — لا تحتاج HITL.
- **حدود:** مهلة 30 ثانية (MIT-4)، سياق دخول ≤ 4096 توكن (برومبت + جسم مقطوع)، مخرج ≤ 500 توكن.
- **الحماية المرتبطة:** MIT-1 (برومبت ثابت)، MIT-2 (قطع 2000)، MIT-3 (تعليمات لا أسرار)، MIT-4 (timeout)، HR-3، HR-4، TB-2.

### C-4: TL-4 File Writer
- **المدخل (schema):**
  ```json
  {
    "output_path": "string",     // ~/gmail-daily-digest/YYYY/YYYY-MM-DD.md
    "content_md": "string"       // Markdown كامل
  }
  ```
  قيود: `output_path` تحت `~/gmail-daily-digest/` فقط (مسار آمن)، `content_md` ≤ 50KB.
- **المخرج:**
  ```json
  { "written": true, "bytes": "integer", "path": "string" }
  ```
  حالات الفشل: `PERMISSION_DENIED`، `DISK_FULL`، `PATH_TRAVERSAL_ATTEMPT` (ممنوع — HR-1).
- **الصلاحية:** كتابة فقط — ملف محلي تحت المجلد المحدد — AGT-5 فقط.
- **الأثر الجانبي:** إنشاء/كتابة ملف .md — لا رجعة (لكن ملف يومي جديد غداً) — لا تحتاج HITL.
- **حدود:** حجم ملف ≤ 15KB (HR-6/SC-5)، مسار آمن (لا `../`).
- **الحماية المرتبطة:** HR-1 (مسار محلي فقط)، K-3/K-8/K-12، NG-3/NG-7.

---

## عقود الرسائل بين الوكلاء

### C-5: AGT-1 → AGT-2 (إشارة بدء)
```json
{ "run_id": "20261212_182442", "started_at": "2026-12-12T18:24:42Z" }
```
- **التحقق:** `run_id` يطابق regex `^\d{8}_\d{6}$`، `started_at` ISO datetime صالح.

### C-6: AGT-2 → AGT-3 (رسائل خام)
`RawMessage[]` كما في State — **مصدر TB-1**.
- **التحقق:** كل رسالة لها `message_id` و `body_text`، `date_iso` في آخر 24 ساعة (BR-1).

### C-7: AGT-3 → AGT-4 (رسائل مصنفة مختارة)
`ClassifiedMessage[]` — أعلى 10-20 رسالة مرتبة تنازلياً بأهمية — **يمر محتوى TB-2**.
- **التحقق:** طول المصفوفة 0-20، مرتبة `high` → `medium` → `low`، كل عنصر له `body_text` غير فارغ.

### C-8: AGT-4 → AGT-5 (ملخصات)
`MessageSummary[]` — لكل رسالة ملخص عربي ≤ 3 أسطر.
- **التحقق:** كل `summary_ar` يحتوي ≤ 3 أسطر (`
` count ≤ 2)، عربي (كشف حروف عربية)، لا تعليمات مشبوهة.

### C-9: AGT-5 → TL-4 (ملف نهائي)
```json
{
  "output_path": "/home/user/gmail-daily-digest/2026/2026-12-12.md",
  "content_md": "# Daily Digest 2026-12-12

## 🔴 مهم من مرسلين صريحين
- ...

## 📧 موضوع: فواتير
- ..."
}
```
- **التحقق:** `output_path` تحت المجلد الجذر، `content_md` يبدأ بـ `# Daily Digest`، حجم ≤ 15KB.

---

## نقاط الإنسان

### HITL-1: OAuth Consent
- **ما يُعرض:** شاشة موافقة Google على نطاق `https://www.googleapis.com/auth/gmail.readonly`
- **الخيارات:** موافقة / رفض
- **المهلة وما بعدها:** لا مهلة (ينتظر المستخدم) — لو رفض: يسجل خطأ، النظام لا يعمل، يتوقف — لا إعادة محاولة (يتطلب تدخل يدوي لإصلاح).

### HITL-2: Sender List Edit
- **ما يُعرض:** ملف `~/gmail-daily-digest/important-senders.txt` (نص بسيط، سطر = بريد أو نطاق)
- **الخيارات:** المستخدم يحرره بأي محرر نصي متى شاء
- **المهلة وما بعدها:** لا مهلة — لو أهمل: النظام يعمل بالقائمة الحالية + كلمات مفتاحية افتراضية (BR-2) — لا خطأ.

### HITL-3: Digest Review
- **ما يُعرض:** ملف `YYYY-MM-DD.md` المنتج
- **الخيارات:** يقرأ / يتجاهل
- **المهلة وما بعدها:** لا مهلة، لا أثر على التشغيل التالي — اختياري بالكامل.

---

## جدول التتبع

| C-N | العقدة في S2 JSON | AGT/TL/HITL في S1 | UF/EV | HR/MIT |
|---|---|---|---|---|
| C-1 | s2-interactions-4 (AGT-1→AGT-2) | AGT-1, AGT-2 | UF-1, EV-1 | — |
| C-2 | s2-interactions-4 (TL-1→AGT-2→AGT-3) | TL-1, AGT-2, AGT-3 | UF-1, EV-1, TB-1 | HR-1, HR-2, TB-1 |
| C-3 | s2-interactions-4 (TL-2→AGT-3) | TL-2, AGT-3 | UF-1, EV-2, TB-3 | TB-3, K-11 |
| C-4 | s2-interactions-4 (AGT-3→AGT-4) | AGT-3, AGT-4 | UF-1, EV-2, EV-3, TB-2 | TB-2, BR-1, BR-2, BR-3 |
| C-5 | s2-interactions-4 (TL-3→AGT-4→AGT-5) | TL-3, AGT-4, AGT-5 | UF-1, EV-3, EV-5, EV-7 | MIT-1, MIT-2, MIT-3, MIT-4, HR-3, HR-4 |
| C-6 | s2-interactions-4 (AGT-5→TL-4) | AGT-5, TL-4 | UF-1, EV-6, SC-5 | HR-1, HR-6 |
| C-7 | s2-interactions-4 (AGT-5→ملف) | AGT-5, HITL-3 | UF-1, EV-6, SC-5 | HITL-3 |
| C-8 | s2-components-3 (AGT-4 model) | AGT-4 | EV-3, EV-7 | DEC-7, MIT-1..4 |
| C-9 | s2-domains-2 (State) | All AGTs | All EV | HR-5 (errors) |