from Requirements import *
from Config import *
from Database import *
from UI import *
from Runtime import *
from Security_Filters import *
from Matching_Logic import *
from Rate_Limiter import *
from Bot_Setup import *
from Handlers import *


# ---------------------- Startup ----------------------
async def on_startup():
    await init_db()
    me = await bot.get_me()
    logger.info("Bot started as @%s", me.username)


async def main():
    await on_startup()
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])

# If run in your own IDE
if __name__ == "__main__":
    if sys.platform.startswith("win"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
# ///

# If run in google_colab or jupyter
# if __name__ == "__main__":
#     if sys.platform.startswith("win"):
#         asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

#     import nest_asyncio
#     nest_asyncio.apply()

#     try:
#         await main()
#     except (KeyboardInterrupt, SystemExit):
#         logger.info("Bot stopped.")
# ///
