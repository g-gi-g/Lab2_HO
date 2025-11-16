import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup,
    InlineKeyboardButton, InlineQuery, InlineQueryResultArticle,
    InputTextMessageContent
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

import requests

BOT_TOKEN = "XXXXXXXXXXX"
GOOGLE_API_KEY = "YOUR_API_KEY"

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

class TranslatorStates(StatesGroup):
    waiting_for_text = State()


HELLO_MSG = (
    "Цей бот створив студент групи МІ-41 Єленін Єгор\n"
    "Лабораторна робота 2\n"
    "Хмарні обчислення"
)

LANGUAGES = [
    ("en", "🇬🇧", "English", "Англійська"),
    ("es", "🇪🇸", "Spanish", "Іспанська"),
    ("fr", "🇫🇷", "French", "Французька"),
    ("de", "🇩🇪", "German", "Німецька"),
    ("it", "🇮🇹", "Italian", "Італійська"),
    ("pt", "🇵🇹", "Portuguese", "Португальська"),
    ("ru", "🇷🇺", "Russian", "Російська"),
    ("zh", "🇨🇳", "Chinese", "Китайська"),
    ("ja", "🇯🇵", "Japanese", "Японська"),
    ("ko", "🇰🇷", "Korean", "Корейська"),
    ("ar", "🇸🇦", "Arabic", "Арабська"),
    ("hi", "🇮🇳", "Hindi", "Гінді"),
    ("tr", "🇹🇷", "Turkish", "Турецька"),
    ("pl", "🇵🇱", "Polish", "Польська"),
    ("nl", "🇳🇱", "Dutch", "Нідерландська"),
    ("sv", "🇸🇪", "Swedish", "Шведська"),
    ("no", "🇳🇴", "Norwegian", "Норвезька"),
    ("da", "🇩🇰", "Danish", "Датська"),
    ("fi", "🇫🇮", "Finnish", "Фінська"),
    ("cs", "🇨🇿", "Czech", "Чеська"),
    ("el", "🇬🇷", "Greek", "Грецька"),
    ("he", "🇮🇱", "Hebrew", "Іврит"),
    ("th", "🇹🇭", "Thai", "Тайська"),
    ("vi", "🇻🇳", "Vietnamese", "В’єтнамська"),
    ("id", "🇮🇩", "Indonesian", "Індонезійська"),
    ("uk", "🇺🇦", "Ukrainian", "Українська"),
    ("ro", "🇷🇴", "Romanian", "Румунська"),
    ("hu", "🇭🇺", "Hungarian", "Угорська"),
    ("bg", "🇧🇬", "Bulgarian", "Болгарська"),
    ("sk", "🇸🇰", "Slovak", "Словацька"),
]


def get_start_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌐 Перекладач", callback_data="translator")]
    ])
    return keyboard


def get_back_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_start")]
    ])
    return keyboard


# Обробник команди /start
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        HELLO_MSG,
        reply_markup=get_start_keyboard()
    )


# Обробник кнопки "Перекладач"
@dp.callback_query(F.data == "translator")
async def show_translator(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🌐 Оберіть мову для перекладу:\n\n"
        f"Натисніть кнопку нижче та введіть назву мови для пошуку:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="🔍 Обрати мову",
                switch_inline_query_current_chat=""
            )],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_start")]
        ])
    )
    await callback.answer()


# Обробник кнопки "Назад" до головного меню
@dp.callback_query(F.data == "back_to_start")
async def back_to_start(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        HELLO_MSG,
        reply_markup=get_start_keyboard()
    )
    await callback.answer()


# Обробник інлайн-запитів для вибору мови
@dp.inline_query()
async def inline_language_search(inline_query: InlineQuery):
    query = inline_query.query.lower()

    results = []
    for lang_code, flag, eng_name, ukr_name in LANGUAGES:
        if query in eng_name.lower() or query in ukr_name.lower() or query in lang_code:
            results.append(
                InlineQueryResultArticle(
                    id=f"lang_{lang_code}",
                    title=f"{flag} {eng_name}",
                    description=ukr_name,
                    input_message_content=InputTextMessageContent(
                        message_text=f"/select_lang_{lang_code}"
                    ),
                    thumb_url=None
                )
            )

    if not query:
        results = results[:50]

    await inline_query.answer(results, cache_time=1)


# Обробник вибору мови через інлайн
@dp.message(F.text.startswith("/select_lang_"))
async def language_selected(message: Message, state: FSMContext):
    lang_code = message.text.split("_")[-1]

    lang_info = next((l for l in LANGUAGES if l[0] == lang_code), None)

    if lang_info:
        flag, eng_name, ukr_name = lang_info[1], lang_info[2], lang_info[3]

        await state.update_data(selected_language=lang_code, lang_name=f"{flag} {eng_name} ({ukr_name})")
        await state.set_state(TranslatorStates.waiting_for_text)

        await message.answer(
            f"Ви обрали: {flag} {eng_name} ({ukr_name})\n\n"
            f"📝 Надішліть повідомлення, яке потрібно перекласти:",
            reply_markup=get_back_keyboard()
        )


# Функція перекладу
async def translate_text(text: str, target_lang: str):
    url = "https://translation.googleapis.com/language/translate/v2"

    payload = {
        "q": text,
        "target": target_lang,
        "format": "text",
        "key": GOOGLE_API_KEY
    }

    response = requests.post(url, data=payload).json()

    return response["data"]["translations"][0]["translatedText"]


# Обробник тексту для перекладу
@dp.message(TranslatorStates.waiting_for_text)
async def handle_translation_text(message: Message, state: FSMContext):
    user_data = await state.get_data()
    selected_language = user_data.get("selected_language")
    lang_name = user_data.get("lang_name")

    translated = await translate_text(message.text, selected_language)

    await message.answer(
        f"🔄 Переклад на {lang_name}:\n\n"
        f"{translated}\n\n"
        f"Ваше повідомлення: {message.text}",
        reply_markup=get_back_keyboard()
    )


async def main():
    print("Бот запущено!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())