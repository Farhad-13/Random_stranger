from Requirements import *

# ---------------------- Config ----------------------
load_dotenv()
TOKEN = os.getenv("TOKEN", "")
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
HUMAN_CHECK_TIMEOUT = 60  # seconds
USER_INACTIVE_WINDOW = 300  # 5 minutes for "online" heuristic
MESSAGE_MAX_LEN = 250

if not TOKEN:
    raise SystemExit("Please set TOKEN in .env")

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s: %(message)s")
logger = logging.getLogger("anon-bot")

