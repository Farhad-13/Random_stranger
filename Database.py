from Requirements import *
from Config import *

# ---------------------- DB ----------------------
DB_PATH = "anonchat.db"

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS users (
    user_id      INTEGER PRIMARY KEY,
    is_banned    INTEGER DEFAULT 0,
    total_chats  INTEGER DEFAULT 0,
    last_active  INTEGER,
    created_at   INTEGER
);

CREATE TABLE IF NOT EXISTS sessions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_a       INTEGER NOT NULL,
    user_b       INTEGER NOT NULL,
    active       INTEGER DEFAULT 1,
    started_at   INTEGER,
    ended_at     INTEGER
);

-- bot-sent relay messages for later deletion
CREATE TABLE IF NOT EXISTS relayed_messages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id   INTEGER,
    receiver_id  INTEGER,
    message_id   INTEGER,
    created_at   INTEGER,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);

CREATE INDEX IF NOT EXISTS idx_sessions_active ON sessions(active);
CREATE INDEX IF NOT EXISTS idx_relay_receiver ON relayed_messages(receiver_id);
"""

# ---------------------- DB Helpers ----------------------
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA_SQL)
        await db.commit()


async def touch_user(db: aiosqlite.Connection, user_id: int):
    now = int(time.time())
    await db.execute(
        "INSERT INTO users(user_id, last_active, created_at) VALUES (?, ?, ?)\n"
        "ON CONFLICT(user_id) DO UPDATE SET last_active=excluded.last_active",
        (user_id, now, now),
    )


async def is_banned(db: aiosqlite.Connection, user_id: int) -> bool:
    async with db.execute("SELECT is_banned FROM users WHERE user_id=?", (user_id,)) as cur:
        row = await cur.fetchone()
        return bool(row and row[0])


async def inc_total_chats(db: aiosqlite.Connection, uid_a: int, uid_b: int):
    await db.executemany(
        "UPDATE users SET total_chats=COALESCE(total_chats,0)+1 WHERE user_id=?",
        [(uid_a,), (uid_b,)],
    )


async def create_session(db: aiosqlite.Connection, a: int, b: int) -> int:
    now = int(time.time())
    cur = await db.execute(
        "INSERT INTO sessions(user_a, user_b, active, started_at) VALUES (?, ?, 1, ?)",
        (a, b, now),
    )
    await db.commit()
    return cur.lastrowid


async def end_session(db: aiosqlite.Connection, session_id: int):
    now = int(time.time())
    await db.execute("UPDATE sessions SET active=0, ended_at=? WHERE id=?", (now, session_id))


async def store_relay(db: aiosqlite.Connection, session_id: int, receiver_id: int, message_id: int):
    await db.execute(
        "INSERT INTO relayed_messages(session_id, receiver_id, message_id, created_at) VALUES (?, ?, ?, ?)",
        (session_id, receiver_id, message_id, int(time.time())),
    )


async def collect_relay_ids(db: aiosqlite.Connection, session_id: int) -> List[Tuple[int, int]]:
    # returns list of (receiver_id, message_id)
    async with db.execute(
        "SELECT receiver_id, message_id FROM relayed_messages WHERE session_id=?",
        (session_id,),
    ) as cur:
        return await cur.fetchall()


async def clear_relay(db: aiosqlite.Connection, session_id: int):
    await db.execute("DELETE FROM relayed_messages WHERE session_id=?", (session_id,))


async def global_stats(db: aiosqlite.Connection) -> Dict[str, int]:
    now = int(time.time())
    window = now - USER_INACTIVE_WINDOW
    data: Dict[str, int] = {"total_users": 0, "active_sessions": 0, "recent_online": 0}
    async with db.execute("SELECT COUNT(*) FROM users") as cur:
        data["total_users"] = (await cur.fetchone())[0]
    async with db.execute("SELECT COUNT(*) FROM sessions WHERE active=1") as cur:
        data["active_sessions"] = (await cur.fetchone())[0]
    async with db.execute("SELECT COUNT(*) FROM users WHERE last_active>?", (window,)) as cur:
        data["recent_online"] = (await cur.fetchone())[0]
    return data



    