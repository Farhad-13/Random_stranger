from Requirements import *
from Config import *
from Database import *
from UI import *

# ---------------------- Security Filters ----------------------
LINK_RE = re.compile(r"(https?://\S+|t\.me/\S+)", re.IGNORECASE)
AT_ID_RE = re.compile(r"(?<!\w)@[A-Za-z0-9_]{5,}(?!\w)")
PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d\s\-]{7,}\d)(?!\d)")
OBVIOUS_ID_RE = re.compile(r"(?<!\w)(ID|User|Username|شماره|آیدی)\s*[:=]?\s*[A-Za-z0-9_\-]{4,}")


def violates_filters(text: str) -> Optional[str]:
    if len(text) > MESSAGE_MAX_LEN:
        return f"❌ پیام خیلی طولانیه. حداکثر {MESSAGE_MAX_LEN} کاراکتر."
    if LINK_RE.search(text):
        return "❌ ارسال لینک مجاز نیست."
    if AT_ID_RE.search(text):
        return "❌ ارسال آیدی @ مجاز نیست."
    if PHONE_RE.search(text):
        return "❌ ارسال شماره تماس مجاز نیست."
    if OBVIOUS_ID_RE.search(text):
        return "❌ ارسال شناسه/آیدی مجاز نیست."
    return None

    