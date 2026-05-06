import asyncio
import os
from pathlib import Path

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, FSInputFile
from dotenv import load_dotenv


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден. Проверь файл .env")

ADMIN_ID = 7438464912
QUESTIONS_DIR = Path("questions")

router = Router()


class TestState(StatesGroup):
    taking_test = State()


def main_menu_text() -> str:
    return (
        "Assalomu alaykum! 👋\n\n"
        "SELF-STUDY Academy botiga xush kelibsiz! 📚✨\n\n"
        "Quyidagilardan birini tanlang:\n\n"
        "1️⃣ Bepul diagnostik testdan o‘tish\n"
        "2️⃣ Prezident maktabi uchun bepul sinov testidan o‘tish\n"
        "3️⃣ O‘quv markaz haqida savollar / bog‘lanish\n\n"
        "Iltimos, 1, 2 yoki 3 raqamini yuboring 👇"
    )


def contacts_text() -> str:
    return (
        "📞 Biz bilan bog‘lanish:\n\n"
        "📧 Email: selfstudyacademyuz@gmail.com\n"
        "💬 Telegram: @self_study_admin\n"
        "📱 Telefon: +998 88 044 91 66\n\n"
        "Savollaringiz bo‘lsa, bemalol yozing 😊"
    )


async def send_question(message: Message, state: FSMContext):
    data = await state.get_data()

    test_type = data["test_type"]
    current_question = data["current_question"]

    if current_question > 30:
        await finish_test(message, state)
        return

    if test_type == "diagnostic":
        filename = f"q{current_question:02}.png"
    else:
        filename = f"f{current_question:02}.png"

    photo_path = QUESTIONS_DIR / filename

    if not photo_path.exists():
        await message.answer(
            f"❌ Xatolik: {filename} topilmadi.\n"
            f"Admin papkani tekshirishi kerak."
        )
        return

    photo = FSInputFile(photo_path)

    await message.answer_photo(
        photo=photo,
        caption=f"📝 Savol {current_question}/30\n\nJavobingizni yuboring:"
    )


async def finish_test(message: Message, state: FSMContext):
    data = await state.get_data()

    answers = data.get("answers", [])
    test_type = data.get("test_type")

    if test_type == "diagnostic":
        test_name = "Bepul diagnostik test"
    else:
        test_name = "Prezident maktabi uchun bepul sinov testi"

    user = message.from_user

    username = f"@{user.username}" if user.username else "Username yo‘q"
    full_name = user.full_name
    user_id = user.id

    result_text = (
        "📩 Yangi test natijasi!\n\n"
        f"👤 Ism: {full_name}\n"
        f"🔗 Username: {username}\n"
        f"🆔 User ID: {user_id}\n"
        f"📚 Test turi: {test_name}\n\n"
        "📝 Javoblar:\n"
    )

    for item in answers:
        result_text += f"{item['question']}. {item['answer']}\n"

    await message.bot.send_message(
        chat_id=ADMIN_ID,
        text=result_text
    )

    await message.answer(
        "✅ Javoblaringiz qabul qilindi!\n\n"
        "24 soat ichida ustozlarimiz javoblaringizni tekshiradi "
        "va sizga to‘liq tahlil hamda individual o‘quv reja beradi 📚✨"
    )

    await state.clear()


@router.message(CommandStart(), StateFilter(TestState.taking_test))
async def start_during_test(message: Message, state: FSMContext):
    await message.answer(
        "⚠️ Siz hozir testni ishlayapsiz.\n\n"
        "Iltimos, testni oxirigacha yakunlang.\n"
        "Agar testni qaytadan boshlamoqchi bo‘lsangiz, /cancel yuboring."
    )


@router.message(CommandStart(), StateFilter(None))
async def start_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(main_menu_text())


@router.message(F.text == "/cancel", StateFilter(TestState.taking_test))
async def cancel_test(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "❌ Test bekor qilindi.\n\n"
        "Bosh menyuga qaytdingiz."
    )
    await message.answer(main_menu_text())


@router.message(F.text == "1", StateFilter(None))
async def start_diagnostic_test(message: Message, state: FSMContext):
    await state.set_state(TestState.taking_test)
    await state.update_data(
        test_type="diagnostic",
        current_question=1,
        answers=[]
    )

    await message.answer(
        "✅ Bepul diagnostik test boshlandi!\n\n"
        "Test 30 ta savoldan iborat.\n"
        "Har bir savolga javobingizni yozib yuboring.\n"
        "Natija test tugagandan keyin ustozlarimizga yuboriladi 👩‍🏫"
    )

    await send_question(message, state)


@router.message(F.text == "2", StateFilter(None))
async def start_president_test(message: Message, state: FSMContext):
    await state.set_state(TestState.taking_test)
    await state.update_data(
        test_type="president",
        current_question=1,
        answers=[]
    )

    await message.answer(
        "✅ Prezident maktabi uchun bepul sinov testi boshlandi! 🏆\n\n"
        "Test 30 ta savoldan iborat.\n"
        "Har bir savolga javobingizni yozib yuboring.\n"
        "Oxirida javoblaringiz ustozlarimizga yuboriladi."
    )

    await send_question(message, state)


@router.message(F.text == "3", StateFilter(None))
async def contacts_handler(message: Message):
    await message.answer(contacts_text())


@router.message(TestState.taking_test)
async def receive_answer(message: Message, state: FSMContext):
    data = await state.get_data()

    current_question = data["current_question"]
    answers = data.get("answers", [])

    if not message.text:
        await message.answer("Iltimos, javobingizni matn ko‘rinishida yuboring.")
        return

    answers.append({
        "question": current_question,
        "answer": message.text
    })

    await state.update_data(
        answers=answers,
        current_question=current_question + 1
    )

    await send_question(message, state)


@router.message(StateFilter(None))
async def unknown_message(message: Message):
    await message.answer(
        "Iltimos, menyudan birini tanlang:\n\n"
        "1️⃣ Diagnostik test\n"
        "2️⃣ Prezident maktabi sinov testi\n"
        "3️⃣ Bog‘lanish"
    )


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    print("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())