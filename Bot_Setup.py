from Requirements import *
from Config import *
from Database import *
from UI import *
from Runtime import *
from Security_Filters import *
from Matching_Logic import *
from Rate_Limiter import *

# ---------------------- Bot Setup ----------------------
bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
dp = Dispatcher(storage=MemoryStorage())

