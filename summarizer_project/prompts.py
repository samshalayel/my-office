"""
Fixed prompt templates for email and message summarization.
Task T26: MIT-1 - Fixed Prompt with clear data separator and Arabic instructions.
"""

# Fixed prompt template for email/message summarization
# Contains: Arabic instructions (3 lines), clear separator, and content placeholder
SUMMARIZE_EMAIL_PROMPT = """قم بتلخيص محتوى البريد الإلكتروني بإيجاز.
ركز على المواضيع الرئيسية والقرارات المهمة والإجراءات المطلوبة.
استخرج المواضيع الرئيسية من الملخص.

### EMAIL CONTENT:
{content}

### SUMMARY:"""

# Fixed prompt template for general message summarization
SUMMARIZE_MESSAGE_PROMPT = """قم بتلخيص محادثة الرسائل التالية بإيجاز.
ركز على النقاط الرئيسية والقرارات والعناصر المطلوبة المتابعة.
استخرج المواضيع الرئيسية.

### EMAIL CONTENT:
{content}

### SUMMARY:"""


def get_summary_prompt(content: str, prompt_type: str = "email") -> str:
    """
    Get a fixed summarization prompt with content embedded.

    Args:
        content: The email or message content to summarize
        prompt_type: Type of prompt - "email" or "message" (default: "email")

    Returns:
        Formatted prompt string ready for LLM
    """
    if prompt_type == "message":
        return SUMMARIZE_MESSAGE_PROMPT.format(content=content)
    else:
        return SUMMARIZE_EMAIL_PROMPT.format(content=content)
