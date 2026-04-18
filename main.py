import asyncio
import logging
import re
import os

from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery,
    ReplyKeyboardRemove
)
from aiogram.filters import CommandStart, Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

# ====== CONFIG ======
load_dotenv()

TOKEN = os.getenv("TOKEN")

ADMIN_ID = os.getenv("ADMIN_ID")

if ADMIN_ID is None:
    raise ValueError("ADMIN_ID .env ichida topilmadi!")

ADMIN_ID = int(ADMIN_ID)

# ====== LOGGING ======
logging.basicConfig(level=logging.INFO)

# ====== BOT ======
bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# ====== STATE ======
class Register(StatesGroup):
    name = State()
    phone = State()
    location = State()


# ====== START ======
@dp.message(CommandStart())
async def start(message: Message):
    inline_btn = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Ro'yxatdan o'tish", callback_data="register")]
        ]
    )

    await message.answer("Assalomu alaykum!", reply_markup=inline_btn)


# ====== CANCEL ======
@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Bekor qilindi", reply_markup=ReplyKeyboardRemove())


# ====== INLINE ======
@dp.callback_query(F.data == "register")
async def register_start(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Ismingizni kiriting (faqat harflar):")
    await state.set_state(Register.name)
    await callback.answer()


# ====== NAME ======
@dp.message(Register.name)
async def get_name(message: Message, state: FSMContext):
    name = message.text.strip()

    if not re.fullmatch(r"[A-Za-zʻʼ‘’]{2,50}", name):
        await message.answer("❌ Ism noto‘g‘ri! Faqat harflar (kamida 2 ta)")
        return

    await state.update_data(name=name)

    phone_btn = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📞 Raqamni yuborish", request_contact=True)]
        ],
        resize_keyboard=True
    )

    await message.answer(
        "Telefon raqamingizni yuboring yoki yozing:\nMasalan: +998901234567",
        reply_markup=phone_btn
    )

    await state.set_state(Register.phone)


# ====== PHONE ======
@dp.message(Register.phone)
async def get_phone(message: Message, state: FSMContext):
    phone = None

    if message.contact:
        phone = message.contact.phone_number

    elif message.text:
        text = message.text.strip().replace(" ", "")

        if re.fullmatch(r"\+?\d{9,15}", text):
            if not text.startswith("+"):
                text = "+" + text
            phone = text
        else:
            await message.answer("❌ Raqam noto‘g‘ri!\nMasalan: +998901234567")
            return

    else:
        await message.answer("❌ Raqam yuboring!")
        return

    await state.update_data(phone=phone)

    location_btn = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Joylashuvni yuborish", request_location=True)]
        ],
        resize_keyboard=True
    )

    await message.answer(
        "Joylashuvingizni yuboring:",
        reply_markup=location_btn
    )

    await state.set_state(Register.location)


# ====== LOCATION ======
@dp.message(Register.location)
async def get_location(message: Message, state: FSMContext):
    if not message.location:
        await message.answer("❌ Tugma orqali yuboring!")
        return

    data = await state.get_data()

    name = data.get("name")
    phone = data.get("phone")
    lat = message.location.latitude
    lon = message.location.longitude

    text = (
        f"📥 Yangi foydalanuvchi:\n\n"
        f"👤 Ism: {name}\n"
        f"📞 Telefon: {phone}"
    )

    try:
        await bot.send_message(ADMIN_ID, text)
        await bot.send_location(ADMIN_ID, latitude=lat, longitude=lon)
    except Exception as e:
        logging.error(f"Admin ga yuborishda xatolik: {e}")

    await message.answer(
        "✅ Ro'yxatdan o'tdingiz!",
        reply_markup=ReplyKeyboardRemove()
    )

    await state.clear()


# ====== ERROR HANDLER ======
@dp.errors()
async def global_error_handler(event, exception):
    logging.error(f"Xatolik: {exception}")
    return True


# ====== RUN ======
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())