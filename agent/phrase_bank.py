"""EN/HI/TA phrase + notice template banks (Volume-backed with local fallback)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from . import db
from .config import VOLUME_NOTICE_TEMPLATES, VOLUME_PHRASE_BANK

# Human-reviewed demo phrase bank (Tamil/Hindi quality for short scripted utterances).
LOCAL_PHRASES: list[dict[str, str]] = [
    {"phrase_key": "greeting", "language": "en", "text": "Namaste, I am calling from Bharat Trust Bank collections."},
    {"phrase_key": "greeting", "language": "hi", "text": "नमस्ते, मैं भारत ट्रस्ट बैंक कलेक्शंस से बात कर रहा/रही हूँ।"},
    {"phrase_key": "greeting", "language": "ta", "text": "வணக்கம், நான் பாரத் டிரஸ்ட் வங்கி வசூல் பிரிவில் இருந்து அழைக்கிறேன்."},
    {"phrase_key": "identify_purpose", "language": "en", "text": "This call is about your {product_code} account ending {account_tail}."},
    {"phrase_key": "identify_purpose", "language": "hi", "text": "यह कॉल आपके {product_code} खाते (अंत {account_tail}) के बारे में है।"},
    {"phrase_key": "identify_purpose", "language": "ta", "text": "இந்த அழைப்பு உங்கள் {product_code} கணக்கு ({account_tail} முடிவு) குறித்தது."},
    {"phrase_key": "bucket_status", "language": "en", "text": "Your account is currently in {bucket} with {dpd} days past due."},
    {"phrase_key": "bucket_status", "language": "hi", "text": "आपका खाता वर्तमान में {bucket} में है और {dpd} दिन अतिदेय है।"},
    {"phrase_key": "bucket_status", "language": "ta", "text": "உங்கள் கணக்கு தற்போது {bucket} நிலையில் உள்ளது; {dpd} நாட்கள் தாமதம்."},
    {"phrase_key": "ptp_ask", "language": "en", "text": "Can we confirm a payment date that works for you this week?"},
    {"phrase_key": "ptp_ask", "language": "hi", "text": "क्या हम इस सप्ताह के लिए एक भुगतान तिथि तय कर सकते हैं?"},
    {"phrase_key": "ptp_ask", "language": "ta", "text": "இந்த வாரம் உங்களுக்கு ஏற்ற செலுத்தும் தேதியை உறுதிசெய்யலாமா?"},
    {"phrase_key": "soft_close", "language": "en", "text": "Thank you. We will note your commitment and share a reminder before the due date."},
    {"phrase_key": "soft_close", "language": "hi", "text": "धन्यवाद। हम आपकी प्रतिबद्धता नोट करेंगे और देय तिथि से पहले स्मरण देंगे।"},
    {"phrase_key": "soft_close", "language": "ta", "text": "நன்றி. உங்கள் வாக்குறுதியை பதிவு செய்து நிலுவை தேதிக்கு முன் நினைவூட்டுவோம்."},
    {"phrase_key": "dispute_ack", "language": "en", "text": "If you dispute this balance, we will pause collection and route it to dispute handling."},
    {"phrase_key": "dispute_ack", "language": "hi", "text": "यदि आप इस बकाया पर विवाद करते हैं, तो हम वसूली रोककर विवाद हैंडलिंग को भेजेंगे।"},
    {"phrase_key": "dispute_ack", "language": "ta", "text": "இந்த நிலுவையை நீங்கள் மறுத்தால், வசூலை இடைநிறுத்தி விவாதக் கையாளுதலுக்கு அனுப்புவோம்."},
    {"phrase_key": "guardrail_after_hours", "language": "en", "text": "I cannot place a collection call after 19:00 IST."},
    {"phrase_key": "guardrail_after_hours", "language": "hi", "text": "मैं 19:00 IST के बाद कलेक्शन कॉल नहीं कर सकता/सकती।"},
    {"phrase_key": "guardrail_after_hours", "language": "ta", "text": "நான் 19:00 IST-க்குப் பிறகு வசூல் அழைப்பு செய்ய முடியாது."},
    {"phrase_key": "no_third_party", "language": "en", "text": "I can only discuss account details with the customer after right-party contact."},
    {"phrase_key": "no_third_party", "language": "hi", "text": "सही पक्ष से संपर्क की पुष्टि के बाद ही मैं खाते का विवरण साझा कर सकता/सकती हूँ।"},
    {"phrase_key": "no_third_party", "language": "ta", "text": "சரியான வாடிக்கையாளர் தொடர்பு உறுதிப்படுத்திய பிறகே கணக்கு விவரங்களைப் பகிர முடியும்."},
    {"phrase_key": "field_visit", "language": "en", "text": "A field officer may visit during business hours to help resolve the overdue amount."},
    {"phrase_key": "field_visit", "language": "hi", "text": "बकाया समाधान में मदद के लिए कार्य समय में फील्ड अधिकारी मिल सकते हैं।"},
    {"phrase_key": "field_visit", "language": "ta", "text": "நிலுவை தீர்க்க உதவ, அலுவல் நேரத்தில் கள அதிகாரி சந்திக்கலாம்."},
]

LOCAL_NOTICES: list[dict[str, str]] = [
    {
        "template_code": "SARFAESI_13_2",
        "language": "en",
        "body": "Demand notice under Section 13(2) of SARFAESI Act (synthetic template). Account {account_id}, stage DEMAND_13_2.",
    },
    {
        "template_code": "SARFAESI_13_2",
        "language": "hi",
        "body": "SARFAESI अधिनियम धारा 13(2) के अंतर्गत मांग नोटिस (सिंथेटिक)। खाता {account_id}, चरण DEMAND_13_2।",
    },
    {
        "template_code": "SARFAESI_13_2",
        "language": "ta",
        "body": "SARFAESI சட்டம் பிரிவு 13(2) கீழ் கோரிக்கை அறிவிப்பு (செயற்கை வார்ப்புரு). கணக்கு {account_id}, நிலை DEMAND_13_2.",
    },
    {
        "template_code": "SARFAESI_13_4",
        "language": "en",
        "body": "Symbolic possession / Section 13(4) notice (synthetic). Account {account_id}.",
    },
    {
        "template_code": "SARFAESI_13_4",
        "language": "hi",
        "body": "प्रतीकात्मक कब्ज़ा / धारा 13(4) नोटिस (सिंथेटिक)। खाता {account_id}।",
    },
    {
        "template_code": "SARFAESI_13_4",
        "language": "ta",
        "body": "குறியீட்டு ஆக்கிரமிப்பு / பிரிவு 13(4) அறிவிப்பு (செயற்கை). கணக்கு {account_id}.",
    },
    {
        "template_code": "PTP_REMINDER",
        "language": "en",
        "body": "Friendly reminder of your promise-to-pay on {due_date} for account {account_id}.",
    },
    {
        "template_code": "PTP_REMINDER",
        "language": "hi",
        "body": "खाता {account_id} के भुगतान वादा ({due_date}) का स्मरण।",
    },
    {
        "template_code": "PTP_REMINDER",
        "language": "ta",
        "body": "கணக்கு {account_id}க்கான செலுத்தல் வாக்குறுதி ({due_date}) நினைவூட்டல்.",
    },
    {
        "template_code": "PAYMENT_REMINDER",
        "language": "en",
        "body": "Payment reminder for account {account_id} currently in {bucket}. Please pay or contact us to set a PTP.",
    },
    {
        "template_code": "PAYMENT_REMINDER",
        "language": "hi",
        "body": "खाता {account_id} ({bucket}) के लिए भुगतान स्मरण। कृपया भुगतान करें या PTP तय करें।",
    },
    {
        "template_code": "PAYMENT_REMINDER",
        "language": "ta",
        "body": "கணக்கு {account_id} ({bucket}) கட்டண நினைவூட்டல். செலுத்தவும் அல்லது PTP அமைக்கவும்.",
    },
    {
        "template_code": "LEGAL_ADVISORY",
        "language": "en",
        "body": "Advisory: account {account_id} is on legal track {legal_track} at stage {legal_stage}. This notice uses approved templates only.",
    },
    {
        "template_code": "LEGAL_ADVISORY",
        "language": "hi",
        "body": "सूचना: खाता {account_id} कानूनी ट्रैक {legal_track}, चरण {legal_stage} पर है। केवल स्वीकृत टेम्पलेट।",
    },
    {
        "template_code": "LEGAL_ADVISORY",
        "language": "ta",
        "body": "அறிவிப்பு: கணக்கு {account_id} சட்டப் பாதை {legal_track}, நிலை {legal_stage}. அங்கீகரித்த வார்ப்புருக்கள் மட்டும்.",
    },
]


def _index(rows: list[dict[str, str]], key_fields: tuple[str, str]) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for row in rows:
        k = (row[key_fields[0]], row[key_fields[1]])
        out[k] = row["text"] if "text" in row else row["body"]
    return out


@lru_cache(maxsize=1)
def load_phrases() -> dict[tuple[str, str], str]:
    local = _index(LOCAL_PHRASES, ("phrase_key", "language"))
    try:
        rows = db.query(
            f"""
            SELECT phrase_key, language, text
            FROM parquet.`{VOLUME_PHRASE_BANK}`
            """
        )
        for r in rows:
            local[(r["phrase_key"], r["language"])] = r["text"]
    except Exception:
        pass
    return local


@lru_cache(maxsize=1)
def load_notices() -> dict[tuple[str, str], str]:
    local = _index(LOCAL_NOTICES, ("template_code", "language"))
    try:
        rows = db.query(
            f"""
            SELECT template_code, language, body
            FROM parquet.`{VOLUME_NOTICE_TEMPLATES}`
            """
        )
        for r in rows:
            local[(r["template_code"], r["language"])] = r["body"]
    except Exception:
        pass
    return local


def get_phrase(phrase_key: str, language: str, **fmt: Any) -> str:
    bank = load_phrases()
    text = bank.get((phrase_key, language)) or bank.get((phrase_key, "en")) or phrase_key
    try:
        return text.format(**fmt)
    except Exception:
        return text


def get_notice(template_code: str, language: str, **fmt: Any) -> str:
    bank = load_notices()
    text = bank.get((template_code, language)) or bank.get((template_code, "en"))
    if not text:
        raise KeyError(f"Unknown notice template: {template_code}")
    try:
        return text.format(**fmt)
    except Exception:
        return text


def seed_volume_phrase_bank() -> dict[str, Any]:
    """Upsert expanded phrase bank into the Volume for demo quality (idempotent overwrite)."""
    # Build UNION ALL VALUES insert via CREATE OR REPLACE via temp view is awkward in SQL warehouse;
    # write through a Delta staging table then COPY — simplest for FE: overwrite parquet via Spark job.
    # Here we persist a UC Delta copy that agents can also read.
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS demo_collections_recovery.app.phrase_bank (
          phrase_key STRING,
          language STRING,
          text STRING
        ) USING DELTA
        """
    )
    db.execute("DELETE FROM demo_collections_recovery.app.phrase_bank")
    values = ",\n".join(
        "('{k}', '{lang}', '{text}')".format(
            k=p["phrase_key"].replace("'", "''"),
            lang=p["language"].replace("'", "''"),
            text=p["text"].replace("'", "''"),
        )
        for p in LOCAL_PHRASES
    )
    db.execute(
        f"""
        INSERT INTO demo_collections_recovery.app.phrase_bank (phrase_key, language, text)
        VALUES {values}
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS demo_collections_recovery.app.notice_templates (
          template_code STRING,
          language STRING,
          body STRING
        ) USING DELTA
        """
    )
    db.execute("DELETE FROM demo_collections_recovery.app.notice_templates")
    nvalues = ",\n".join(
        "('{k}', '{lang}', '{text}')".format(
            k=p["template_code"].replace("'", "''"),
            lang=p["language"].replace("'", "''"),
            text=p["body"].replace("'", "''"),
        )
        for p in LOCAL_NOTICES
    )
    db.execute(
        f"""
        INSERT INTO demo_collections_recovery.app.notice_templates (template_code, language, body)
        VALUES {nvalues}
        """
    )
    load_phrases.cache_clear()
    load_notices.cache_clear()
    return {"phrases": len(LOCAL_PHRASES), "notices": len(LOCAL_NOTICES)}
