from Requirements import *
from Config import *
from Database import *

# ---------------------- UI ----------------------

def main_keyboard() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.add(KeyboardButton(text="Start"))
    kb.add(KeyboardButton(text="Next"))
    kb.add(KeyboardButton(text="Stop"))
    kb.adjust(3)
    return kb.as_markup(resize_keyboard=True, input_field_placeholder="Start | Next | Stop")

def admin_keyboard() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.add(KeyboardButton(text="📢 Broadcast"))
    kb.add(KeyboardButton(text="🚫 Ban User"))
    kb.add(KeyboardButton(text="✅ Unban User"))
    kb.add(KeyboardButton(text="ℹ️ User Info"))
    kb.add(KeyboardButton(text="📊 Stats All"))
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True, input_field_placeholder="انتخاب دستور ادمین")

def human_check_keyboard() -> InlineKeyboardMarkup:
    # Simple anti-bot: click within timeout
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔍 I’m human", callback_data="human_ok")]])

