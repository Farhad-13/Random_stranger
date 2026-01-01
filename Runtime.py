from Requirements import *
from Config import *
from Database import *
from UI import *

# ---------------------- Runtime ----------------------
@dataclass
class Pair:
    partner_id: int
    session_id: int

# In-memory queue of users waiting to be matched
waiting_queue: List[int] = []
# Active connections: user_id -> Pair
active: Dict[int, Pair] = {}
# Users who passed human check within timeout
human_pass: Dict[int, float] = {}
# Simple rate limiter: user_id -> (window_start_ts, count)
rate_window: Dict[int, Tuple[float, int]] = {}
RATE_LIMIT_COUNT = 8
RATE_LIMIT_WINDOW = 6.0  # seconds
# Admin pending actions
pending_admin_actions: Dict[int, str] = {}  # admin_id -> action_name

