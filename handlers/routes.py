from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    ReplyKeyboardMarkup, 
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from Forms.user import Form
from aiogram.fsm.context import FSMContext
from aiogram import Bot
from aiogram.types import FSInputFile
import aiohttp
import aiosqlite
import asyncio

router = Router()

# ---- API

async def get_product(product_id):
    url = f"https://fakestoreapi.com/products/{product_id}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 404:
                return None

            data  = await resp.json()
            return data
# ---- API

# ---- SQL

DB_NAME = "arder.sql"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                         id INTEGER PRIMARY KEY,
                         full_name TEXT,
                         age INTEGER
                         )
                         """)
        await db.commit()

async def add_user(full_name, age):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO users (full_name, age) VALUES(?, ?)", (full_name, age))
        await db.commit()        

async def get_user():
    async with aiosqlite.connect(DB_NAME) as db:
       cursor = await db.execute("SELECT full_name, age FROM users")
       result = await cursor.fetchall()
       return result    

# ---- SQL

@router.message(Command("start"))
async def start(message: Message):
    await init_db()

    await message.answer(
        "Привет!\n Чтобы пользоваться ботом нужно сначала подписаться, напиши команду /subscribe\n Если нужна помощь напиши команду /help ")

@router.message(Command("help"))
async def help(message: Message):
    await message.answer(
        "1) /product ID\n2) /reg AGE\n3) /users\n4) /file\n5) /subscribe\n6) /unsubscribe\n7) /subscribers\n8) /help "
    )

@router.message(Command("product"))
async def get_product_cmd(message: Message):
    parts = message.text.strip().split()

    if len(parts) != 2:
        await message.answer("Ошибка! пример как нужно ввести: /product 1")
        return
    
    product_id = parts[1]

    if not product_id.isdigit():
        await message.answer("Ошибка! ID товара должно быть числом. Пример как нужно ввести: /product 1")
        return

    await message.answer(f'Ищу товар с id: {product_id}')

    try:
        product = await get_product(int(product_id))
    except Exception:
        await message.answer('Не удалось обратиться к серверу')
        return
    
    if product is None:
        await message.answer('Ошибка 404, попробуйте ещё раз')
        return
    
    title = product.get("title", "Название не указано")
    price = product.get("price", "Цены не указана")
    description = product.get("description", "description не указан")
    category = product.get("category", "category не указан")
    image = product.get("image")

    text = (
        f"<b>{title}</b>\n\n"
        f"Категория: <i>{category}</i>\n" 
        f"Цена: <b>{price}$</b>\n"
        f"{description}"
    )
    
    photo = FSInputFile("Изображения нет.jpg")
    await message.answer_photo(photo=photo, caption=text, parse_mode="HTML")

@router.message(Command("reg"))
async def reg(message: Message):
    res = message.from_user.id in subscribers

    if res == True:
        parts = message.text.strip().split()

        if len(parts) != 2 or not parts[1].isdigit():
            await message.answer("Ошибка! пример как нужно ввести: /reg 17")
            return
    
        await add_user(message.from_user.full_name, int(parts[1]))

        await message.answer("Поздравляю, вы зарегистрированы!")
    else:
        await message.answer("Чтобы зарегистрировать пользователя нужно сначала подписаться на бота")
        return

@router.message(Command("users"))
async def users(message: Message):
    users = await get_user()

    if not users:
        await message.answer("В базе нет пользователей")
        return
    
    text = "Пользователи в базе:\n\n"
    for full_name, age in users:
        text += f"- {full_name} - {age}\n"

    await message.answer(text)

subscribers = set()

async def notifier(bot: Bot):
    while True:
        if subscribers:
            for user_id in list(subscribers):
                try:
                    await bot.send_message(user_id, "Ваше стандартное сообщение")
                except Exception:
                    pass

        await asyncio.sleep(10)

@router.message(Command("subscribe"))
async def subscribe(message: Message):
    user_id = message.from_user.id

    subscribers.add(user_id)

    await message.answer("Вы подписались!")

@router.message(Command("unsubscribe"))
async def unsubscribe(message: Message):
    user_id = message.from_user.id

    subscribers.discard(user_id)

    await message.answer("Вы отписались!")

@router.message(Command("subscribers"))
async def subscribers_cmd(message: Message):
    if not subscribers:
        await message.answer("Подписчиков нет")
        return
    
    text = "Подписчики:\n"

    for uid in subscribers:
        text += f"{uid}\n"

    await message.answer(text)

@router.message(F.photo)
async def proccess_photo(message: Message):
    photo = message.photo[-1]
    file_id = photo.file_id

    await message.answer(
        f"Вы отправили фото!\nID photo: <code>{file_id}</code>",
        parse_mode="HTML"
    )

    await message.answer_photo(file_id, caption="Вот ваше фото")

@router.message(F.video)
async def proccess_video(message: Message):
    video = message.video
    file_id = video.file_id
    duration = video.duration

    await message.answer(
        f"Вы отправили видео!\nID video: <code>{file_id}</code>\nДлительность: <code>{duration}</code>",
        parse_mode="HTML"
    )

    await message.answer_video(file_id, caption="Вот ваше видео")

@router.message(F.animation)
async def proccess_animation(message: Message):
    animation = message.animation
    
    await message.answer(
        f"Вы отправили анимацию!\nID animation: <code>{animation.file_id}</code>",
        parse_mode="HTML"
    )

    await message.answer_animation(animation.file_id, caption="Вот ваша анимация")

@router.message(F.document)
async def proccess_document(message: Message, bot: Bot):
    document = message.document
    file_id = document.file_id

    file = await bot.get_file(file_id)
    file_path = file.file_path

    local_path = f'downloads/{document.file_name}'

    await bot.download_file(file_path=file_path, destination=local_path)

    await message.answer('Файл сохранён!')

@router.message(Command("file"))
async def send_file(message: Message):
    file = FSInputFile('files/example.txt')

    await message.answer_document(file)

@router.message(F.text)
async def text(message: Message):
    await message.answer('Услышал родной)')