Anonymous Random Chat Telegram Bot (Basic Version)
--------------------------------------------------
Features implemented per spec:
1) User commands: /start, Next, Stop  (plus /stats for the user stats button/command)
2) Random matching system
3) Message management:
   - Text-only relay with 250-char limit
   - Rejects photos/voice/video/stickers/files/etc.
   - Logs IDs of bot-sent relay messages and deletes them on disconnect (leaves no bot message traces)
   - Does NOT store chat content (only message IDs for deletion)
4) Security filters: blocks phone numbers, @usernames, links (http/https/t.me), and obvious IDs
5) Anti-bot check: simple "I’m human" inline button (timeout)
6) Stats button/command: online count, active chats, my total chats
7) Admin panel (commands): /broadcast, /ban, /unban, /stats_all, /user <id>
8) Minimal UI: reply keyboard shows only Start | Next | Stop

Stack:
- Python 3.10+
- aiogram 3.x
- aiosqlite for persistence

Run:
  pip install aiogram==3.* aiosqlite python-dotenv
  Create .env with TOKEN=... and optional ADMIN_IDS=12345,67890
  python telegram_anonymous_chat_bot.py

Notes:
- Telegram limitation: a bot cannot delete *user-sent* messages in private chats, only its own. We relay partner messages through the bot, so these can be deleted on disconnect.
- Statistics like "online" are based on active sessions + waiting queue + users active in last 5 minutes.
- This is a single-file basic implementation. For production, consider splitting modules and adding observability.
