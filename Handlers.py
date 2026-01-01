from Requirements import *
from Config import *
from Database import *
from UI import *
from Runtime import *
from Security_Filters import *
from Matching_Logic import *
from Rate_Limiter import *
from Bot_Setup import *

# ---------------------- Handlers ----------------------
@dp.message(Command("start"))
async def cmd_start(message: Message):
    uid = message.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        if await is_banned(db, uid):
            await message.answer("🚫 دسترسی شما مسدود شده است.")
            return
        await touch_user(db, uid)
        await db.commit()

    # چک ادمین
    if uid in ADMIN_IDS:
        await message.answer(
            f"👋 سلام ادمین {message.from_user.first_name}!\n"
            "می‌تونی از دکمه‌های زیر استفاده کنی:",
            reply_markup=admin_keyboard()
        )
        return

    # Human check برای کاربران معمولی
    human_pass[uid] = time.time() + HUMAN_CHECK_TIMEOUT
    await message.answer(
        "سلام! 👋\nبرای شروع، روی دکمه زیر بزن تا مطمئن شیم ربات نیستی.",
        reply_markup=human_check_keyboard(),
    )


@dp.callback_query(F.data == "human_ok")
async def cb_human_ok(cb: CallbackQuery):
    uid = cb.from_user.id
    until = human_pass.get(uid)
    if until and time.time() <= until:
        human_pass.pop(uid, None)
        await cb.answer("تأیید شد")
        await cb.message.edit_text(
            "✅ تایید شد. دکمه Start رو بزن تا به یک ناشناس وصل بشی.",
        )
        await bot.send_message(
            uid,
            "💬 آماده‌ای!",
            reply_markup=main_keyboard(),
        )
    else:
        await cb.answer("منقضی شد. /start رو دوباره بزن.", show_alert=True)


# ---------------------- Start/Next/Stop ----------------------
@dp.message(F.text.in_({"Start"}))
async def on_start_button(message: Message):
    uid = message.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
        if await is_banned(db, uid):
            await message.answer("🚫 دسترسی شما مسدود شده است.")
            return
        await touch_user(db, uid)
        await db.commit()

    # If already in chat, ignore
    if uid in active:
        await message.answer("📱 شما همین‌حالا در حال چت هستید. برای ناشناس جدید، Next رو بزن.")
        return

    pair = await try_match(uid, bot)
    if pair is None:
        await message.answer("⏳ در صف انتظار هستی. به زودی وصل می‌شی...")


@dp.message(F.text == "Next")
async def on_next(message: Message):
    uid = message.from_user.id
    async with aiosqlite.connect(DB_PATH) as db:
      if await is_banned(db, uid):
          await message.answer("🚫 دسترسی شما مسدود شده است.")
          return
      await touch_user(db, uid)
      await db.commit()

    if uid in active:
        await disconnect(uid, bot, reason="Next زده شد.")
    # Immediately try to rematch
    pair = await try_match(uid, bot)
    if pair is None:
        await message.answer("⏳ در صف انتظار برای ناشناس بعدی...")


@dp.message(F.text == "Stop")
async def on_stop(message: Message):
    uid = message.from_user.id
    # Remove from waiting queue if present
    if uid in waiting_queue:
        waiting_queue[:] = [u for u in waiting_queue if u != uid]
        await message.answer("✅ از صف خارج شدی.")
        return
    if uid in active:
        await disconnect(uid, bot, reason="Stop زده شد.")
    else:
        await message.answer("🔔 الان توی چتی نیستی.")


class NotAdminFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        return message.from_user.id not in ADMIN_IDS

# Text messages relay
@dp.message(F.text, NotAdminFilter())
async def relay_text(message: Message):

    if message.text.startswith("/"):
        return  # If the message was a command, it will be ignored

    uid = message.from_user.id
    txt = message.text or ""

    # Update last_active
    async with aiosqlite.connect(DB_PATH) as db:
        if await is_banned(db, uid):
            await message.answer("🚫 دسترسی شما مسدود شده است.")
            return
        await touch_user(db, uid)
        await db.commit()

    if uid not in active:
        return  # ignore stray text when not in chat

    # Rate limit
    if not allowed_to_send(uid):
        await message.answer("⏱️ خیلی سریع پیام میدی! چند ثانیه صبر کن.")
        return

    # Security filters
    reason = violates_filters(txt)
    if reason:
        await message.answer(reason)
        return

    # Relay to partner
    partner = active[uid].partner_id
    session_id = active[uid].session_id
    try:
        sent = await bot.send_message(partner, txt)
        async with aiosqlite.connect(DB_PATH) as db:
            await store_relay(db, session_id, partner, sent.message_id)
            await db.commit()
    except Exception as e:
        logger.warning("relay failed: %s", e)


# Reject all other content types
@dp.message(~F.text)
async def reject_non_text(message: Message):
    await message.answer("❌ فقط پیام متنی مجاز است (حداکثر ۲۵۰ کاراکتر). سایر محتواها مسدود است.")


# ---------------------- Admin Handler ----------------------
@dp.message()
async def admin_handler(message: Message):
    uid = message.from_user.id
    if uid not in ADMIN_IDS:
        # Relay normal user messages
        await relay_user_message(message)
        return

    text = message.text.strip()
    # اگر دستور قبلی هنوز در انتظار بود
    if uid in pending_admin_actions:
        action = pending_admin_actions.pop(uid)
        if action == "broadcast":
            await do_broadcast(text)
        elif action == "ban":
            await do_ban_user(int(text), message)
        elif action == "unban":
            await do_unban_user(int(text), message)
        elif action == "userinfo":
            await do_user_info(int(text), message)
        elif text == "📊 Stats All":
            await do_stats_all(message)
        return

    # شناسایی دستور ادمین
    if text == "📢 Broadcast":
        pending_admin_actions[uid] = "broadcast"
        await message.answer("لطفاً متن Broadcast را وارد کنید:")
    elif text == "🚫 Ban User":
        pending_admin_actions[uid] = "ban"
        await message.answer("لطفاً آیدی کاربر را وارد کنید:")
    elif text == "✅ Unban User":
        pending_admin_actions[uid] = "unban"
        await message.answer("لطفاً آیدی کاربر را وارد کنید:")
    elif text == "ℹ️ User Info":
        pending_admin_actions[uid] = "userinfo"
        await message.answer("لطفاً آیدی کاربر را وارد کنید:")
    elif text == "📊 Stats All":
        await do_stats_all(message)


# ---------------------- Admin Action Functions ----------------------
async def do_broadcast(text: str):
    if not text:
         await text.answer("❌ متن نمی‌تواند خالی باشد. دوباره تلاش کنید.")
         return
    cutoff = int(time.time()) - 30*24*3600
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT user_id FROM users WHERE last_active> ?", (cutoff,)) as cur:
            rows = await cur.fetchall()
    sent = 0
    for (uid,) in rows:
        try:
            await bot.send_message(uid, text)
            sent += 1
        except:
            pass

    logger.info(f"Broadcast sent to {sent} users")

async def do_ban_user(uid: int, message: Message):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
           "INSERT INTO users(user_id, is_banned, created_at, last_active) VALUES(?,1,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET is_banned=1",
            (uid, int(time.time()), int(time.time()))
        )
        await db.commit()

    if uid in active:
        await disconnect(uid, bot, reason="⚠️ اتصال چت به دلیل بن شدن یکی از کاربران قطع شد.")

    await message.answer(f"✅ کاربر {uid} Ban شد.")

async def do_unban_user(uid: int, message: Message):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (uid,))
        await db.commit()

    try:
        await bot.send_message(uid, "✅ دسترسی شما مجدداً فعال شد.")
    except Exception as e:
        logger.warning(f"ارسال پیام به کاربر {uid} ناموفق بود: {e}")

    await message.answer(f"✅ کاربر {uid} Unban شد.")

async def do_user_info(uid: int, message: Message):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id,is_banned,total_chats,last_active,created_at FROM users WHERE user_id=?",
            (uid,)
        ) as cur:
            row = await cur.fetchone()

    if not row:
        await message.answer("❌ کاربر یافت نشد.")
        return

    user_id, banned, total, last_active, created_at = row
    la = datetime.fromtimestamp(last_active).isoformat() if last_active else "-"
    cr = datetime.fromtimestamp(created_at).isoformat() if created_at else "-"

    await message.answer(
        f"User {user_id}\n"
        f"Banned: {bool(banned)}\n"
        f"Total chats: {total}\n"
        f"Last active: {la}\n"
        f"Created: {cr}"
    )

async def do_stats_all(message: Message):
    now = int(time.time())
    today_start = int(datetime.combine(datetime.now(), datetime.min.time()).timestamp())
    month_start = int(datetime.combine(datetime.now().replace(day=1), datetime.min.time()).timestamp())

    async with aiosqlite.connect(DB_PATH) as db:
        # تعداد کل کاربران
        async with db.execute("SELECT COUNT(*) FROM users") as cur:
            total_users = (await cur.fetchone())[0]

        # تعداد چت ها امروز
        async with db.execute("SELECT COUNT(*) FROM sessions WHERE started_at >= ?", (today_start,)) as cur:
            chats_today = (await cur.fetchone())[0]

        # تعداد چت ها این ماه
        async with db.execute("SELECT COUNT(*) FROM sessions WHERE started_at >= ?", (month_start,)) as cur:
            chats_month = (await cur.fetchone())[0]

        # بیشترین کاربر فعال (بر اساس تعداد چت)
        async with db.execute("SELECT user_id, total_chats FROM users ORDER BY total_chats DESC LIMIT 1") as cur:
            top_user_row = await cur.fetchone()
            if top_user_row:
                top_user = f"{top_user_row[0]} ({top_user_row[1]} چت)"
            else:
                top_user = "-"

    text = (
        f"📊 آمار کلی ربات:\n\n"
        f"👥 تعداد کل کاربران: {total_users}\n"
        f"💬 تعداد چت‌ها امروز: {chats_today}\n"
        f"📆 تعداد چت‌ها این ماه: {chats_month}\n"
        f"⭐ بیشترین کاربر فعال: {top_user}"
    )

    await message.answer(text)


# ---------------------- Relay Text Handler ----------------------
async def relay_user_message(message: Message):
    if message.text.startswith("/"):
        return
    uid = message.from_user.id
    txt = message.text or ""
    async with aiosqlite.connect(DB_PATH) as db:
        if await is_banned(db, uid):
            await message.answer("🚫 دسترسی شما مسدود شده است.")
            return
        await touch_user(db, uid)
        await db.commit()
    if uid not in active:
        return
    if not allowed_to_send(uid):
        await message.answer("⏱️ خیلی سریع پیام میدی! چند ثانیه صبر کن.")
        return
    reason = violates_filters(txt)
    if reason:
        await message.answer(reason)
        return
    partner = active[uid].partner_id
    session_id = active[uid].session_id
    try:
        sent = await bot.send_message(partner, txt)
        async with aiosqlite.connect(DB_PATH) as db:
            await store_relay(db, session_id, partner, sent.message_id)
            await db.commit()
    except Exception as e:
        await message.answer("❌ ارسال پیام موفق نبود. ناشناس وصل است یا خیر؟")

