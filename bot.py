from dotenv import load_dotenv
import json
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.filters import Command
from aiogram import F
import asyncio

load_dotenv()
TOKEN = os.getenv("API_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

DATA_FILE = "tasks.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=4, ensure_ascii=False)


tasks = load_data()

waiting_for_task = {}
waiting_for_done = {}

ask_task_text = KeyboardButton(text="Добавить задачу")
show_tasks = KeyboardButton(text="Показать все задачи")
ask_done_task = KeyboardButton(text="Задача выполнена")
button_hide = KeyboardButton(text="Скрыть клавиатуру")

keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [ask_task_text, show_tasks],
        [ask_done_task, button_hide]
    ],
    resize_keyboard=True
)

@dp.message(Command("start"))
async def start_handler(message: Message):
    user_id = message.from_user.id


    tasks.setdefault(user_id, [])
    waiting_for_task[user_id] = False
    waiting_for_done[user_id] = False

    await message.answer(
        "Привет! 🗓 Я твой бот-планировщик.\n\n"
        "Нажми нужную кнопку, чтобы начать.",
        reply_markup=keyboard
    )

@dp.message(F.text == "Добавить задачу")
async def ask_task_text(message: Message):
    user_id = message.from_user.id

    waiting_for_task[user_id] = True
    waiting_for_done[user_id] = False

    await message.answer("Введите задачу, которую хотите добавить:")

@dp.message(F.text == "Показать все задачи")
async def show_tasks(message: Message):
    user_id = message.from_user.id
    user_tasks = tasks.get(user_id, [])

    if not user_tasks:
        await message.answer("У вас пока нет задач.")
        return

    text = "\n".join([f"{i+1}. {task}" for i, task in enumerate(user_tasks)])
    await message.answer(f"Ваши задачи: \n{text}")

@dp.message(F.text == "Задача выполнена")
async def ask_done_task(message: Message):
    user_id = message.from_user.id
    user_tasks = tasks.get(user_id, [])

    if not user_tasks:
        await message.answer("Нет задач для удаления.", reply_markup=keyboard)
        return

    waiting_for_done[user_id] = True
    waiting_for_task[user_id] = False

    await message.answer("Введите номер задачи, которую выполнили (например: 2):")

@dp.message(F.text == "Скрыть клавиатуру")
async def hide_keyboard(message: Message):
    await message.answer(
        "Клавиатура скрыта. Чтобы вернуть — напиши /start.",
        reply_markup=ReplyKeyboardRemove()
    )

@dp.message()
async def handle_message(message: Message):
    user_id = message.from_user.id

    tasks.setdefault(user_id, [])
    waiting_for_task.setdefault(user_id, False)
    waiting_for_done.setdefault(user_id, False)

    if waiting_for_task[user_id]:
        task_text = message.text.strip()

        if not task_text:
            await message.answer("Пустая задача не добавлена.")
            return

        tasks[user_id].append(task_text)
        save_data()  # Сохраняем данные в файл

        waiting_for_task[user_id] = False
        await message.answer(f"Задача добавлена: {task_text}", reply_markup=keyboard)
        return

    if waiting_for_done[user_id]:
        if not message.text.isdigit():
            await message.answer("Введи номер задачи (цифрой).")
            return

        idx = int(message.text) - 1
        user_tasks = tasks[user_id]

        if 0 <= idx < len(user_tasks):
            task = user_tasks.pop(idx)
            save_data()  # Сохраняем данные в файл

            await message.answer(f"Задача «{task}» удалена.", reply_markup=keyboard)
        else:
            await message.answer("Такого номера нет! Попробуй снова.", reply_markup=keyboard)

        waiting_for_done[user_id] = False
        return

    await message.answer("🤔 Не понимаю. Используй кнопки ниже.", reply_markup=keyboard)

async def main():
    print("Бот запущен ✅")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
