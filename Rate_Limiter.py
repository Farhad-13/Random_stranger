from Requirements import *
from Config import *
from Database import *
from UI import *
from Runtime import *
from Security_Filters import *
from Matching_Logic import *

# ---------------------- Rate Limiter ----------------------

def allowed_to_send(uid: int) -> bool:
    now = time.time()
    start, cnt = rate_window.get(uid, (now, 0))
    if now - start > RATE_LIMIT_WINDOW:
        rate_window[uid] = (now, 1)
        return True
    else:
        if cnt + 1 > RATE_LIMIT_COUNT:
            return False
        rate_window[uid] = (start, cnt + 1)
        return True

