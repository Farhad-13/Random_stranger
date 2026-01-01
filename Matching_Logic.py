from Requirements import *
from Config import *
from Database import *
from UI import *
from Runtime import *
from Security_Filters import *

# ---------------------- Matching Logic ----------------------
async def try_match(user_id: int, bot: Bot) -> Optional[Pair]:
    # Try to pair with someone not self
    global waiting_queue
    if user_id in waiting_queue:
        waiting_queue = [u for u in waiting_queue if u != user_id]
    partner: Optional[int] = None
    for i, uid in enumerate(waiting_queue):
        if uid != user_id and uid not in active:
            partner = uid
            del waiting_queue[i]
            break
    if partner is None:
        waiting_queue.append(user_id)
        return None


    async with aiosqlite.connect(DB_PATH) as db:
        sid = await create_session(db, user_id, partner)
        await touch_user(db, user_id)
        await touch_user(db, partner)
        await inc_total_chats(db, user_id, partner)
        await db.commit()
    pair1 = Pair(partner_id=partner, session_id=sid)
    pair2 = Pair(partner_id=user_id, session_id=sid)
    active[user_id] = pair1
    active[partner] = pair2

    text = "🔎 متصل شدی! ناشناس جدید پیدا شد.\n✋ برای قطع: دکمه Next یا Stop رو بزن."
    await bot.send_message(user_id, text)
    await bot.send_message(partner, text)
    return pair1


async def disconnect(user_id: int, bot: Bot, reason: str = ""):
    if user_id not in active:
        return
    pair = active.get(user_id)
    partner_id = pair.partner_id
    session_id = pair.session_id

    # End session in DB and delete relayed bot messages
    async with aiosqlite.connect(DB_PATH) as db:
        await end_session(db, session_id)
        relayed = await collect_relay_ids(db, session_id)
        # delete messages the bot sent during this session for both sides
        for receiver_id, mid in relayed:
            try:
                await bot.delete_message(receiver_id, mid)
            except:
                pass
        await clear_relay(db, session_id)
        await db.commit()

    # Notify both users
    msg = "⚠️ اتصال قطع شد." + (f"\n{reason}" if reason else "")
    try:
        await bot.send_message(user_id, msg)
    except:
        pass
    try:
        await bot.send_message(partner_id, msg)
    except:
        pass

    # Remove from active
    active.pop(user_id, None)
    if partner_id in active and active[partner_id].partner_id == user_id:
        active.pop(partner_id, None)

