import os
import logging
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# НАСТРОЙКИ
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

logging.basicConfig(level=logging.INFO)

# ТОВАРЫ. Позже заменим на твою одежду.
PRODUCTS = {
    "1": {
        "name": "Худи Basic",
        "price": 2500,
        "sizes": ["S", "M", "L", "XL"],
        "description": "Базовое худи на каждый день."
    },
    "2": {
        "name": "Футболка Oversize",
        "price": 1200,
        "sizes": ["S", "M", "L", "XL"],
        "description": "Свободная футболка."
    },
    "3": {
        "name": "Спортивные штаны",
        "price": 1900,
        "sizes": ["S", "M", "L", "XL"],
        "description": "Удобные повседневные штаны."
    }
}

# ХРАНЕНИЕ КОРЗИНЫ И ЗАКАЗОВ В ПАМЯТИ
carts = {}
checkout_data = {}


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Каталог одежды", callback_data="catalog")],
        [InlineKeyboardButton("Моя корзина", callback_data="cart")],
        [InlineKeyboardButton("О магазине", callback_data="about")]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Добро пожаловать в наш магазин одежды!\n\n"
        "Здесь ты можешь выбрать одежду, размер "
        "и оформить заказ.",
        reply_markup=main_menu()
    )


async def catalog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = []
    for product_id, product in PRODUCTS.items():
        keyboard.append([
            InlineKeyboardButton(
                f"{product['name']} — {product['price']} ₽",
                callback_data=f"product_{product_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton("Назад", callback_data="home")
    ])

    await query.edit_message_text(
        "КАТАЛОГ ОДЕЖДЫ\n\nВыбери товар:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_product(update, product_id):
    query = update.callback_query
    product = PRODUCTS[product_id]

    keyboard = [
        [InlineKeyboardButton(
            f"Размер {size}",
            callback_data=f"add_{product_id}_{size}"
        )]
        for size in product["sizes"]
    ]

    keyboard.append([
        InlineKeyboardButton("Назад в каталог", callback_data="catalog")
    ])

    await query.edit_message_text(
        f"{product['name']}\n\n"
        f"{product['description']}\n\n"
        f"Цена: {product['price']} ₽\n\n"
        "Выбери размер:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_cart(update, context):
    query = update.callback_query
    user_id = query.from_user.id
    cart = carts.get(user_id, [])

    if not cart:
        await query.edit_message_text(
            "Твоя корзина пока пуста.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("В каталог", callback_data="catalog")],
                [InlineKeyboardButton("Главное меню", callback_data="home")]
            ])
        )
        return

    total = sum(item["price"] for item in cart)

    text = "ТВОЯ КОРЗИНА\n\n"
    for item in cart:
        text += (
            f"{item['name']} | Размер {item['size']} "
            f"| {item['price']} ₽\n"
        )

    text += f"\nИтого: {total} ₽"

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Оформить заказ", callback_data="checkout")],
            [InlineKeyboardButton("Очистить корзину", callback_data="clear")],
            [InlineKeyboardButton("Продолжить покупки", callback_data="catalog")],
            [InlineKeyboardButton("Главное меню", callback_data="home")]
        ])
    )


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    user_id = query.from_user.id

    if data == "home":
        await query.answer()
        await query.edit_message_text(
            "Главное меню магазина:",
            reply_markup=main_menu()
        )

    elif data == "catalog":
        await catalog(update, context)

    elif data.startswith("product_"):
        await query.answer()
        product_id = data.split("_")[1]
        await show_product(update, product_id)

    elif data.startswith("add_"):
        await query.answer("Товар добавлен в корзину!")
        _, product_id, size = data.split("_")
        product = PRODUCTS[product_id]

        carts.setdefault(user_id, []).append({
            "name": product["name"],
            "price": product["price"],
            "size": size
        })

        await query.edit_message_text(
            f"Добавлено в корзину!\n\n"
            f"{product['name']}\n"
            f"Размер: {size}\n"
            f"Цена: {product['price']} ₽",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("В корзину", callback_data="cart")],
                [InlineKeyboardButton("Продолжить покупки", callback_data="catalog")]
            ])
        )

    elif data == "cart":
        await query.answer()
        await show_cart(update, context)

    elif data == "clear":
        carts[user_id] = []
        await query.answer("Корзина очищена")
        await show_cart(update, context)

    elif data == "about":
        await query.answer()
        await query.edit_message_text(
            "Наш магазин одежды.\n\n"
            "Здесь можно выбрать товары и оформить заказ.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("В главное меню", callback_data="home")]
            ])
        )

    elif data == "checkout":
        if not carts.get(user_id):
            await query.answer("Корзина пуста", show_alert=True)
            return

        checkout_data[user_id] = {"step": "name"}
        await query.answer()
        await query.edit_message_text(
            "ОФОРМЛЕНИЕ ЗАКАЗА\n\n"
            "Напиши своё имя:"
        )


async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    message = update.message.text
    data = checkout_data.get(user_id)

    if not data:
        return

    if data["step"] == "name":
        data["name"] = message
        data["step"] = "phone"

        keyboard = ReplyKeyboardMarkup(
            [[KeyboardButton("Отправить номер телефона", request_contact=True)]],
            resize_keyboard=True,
            one_time_keyboard=True
        )

        await update.message.reply_text(
            "Теперь отправь свой номер телефона:",
            reply_markup=keyboard
        )

    elif data["step"] == "phone":
        data["phone"] = message
        data["step"] = "city"

        await update.message.reply_text(
            "В каком городе ты находишься?",
            reply_markup=ReplyKeyboardMarkup(
                [["Отмена"]],
                resize_keyboard=True,
                one_time_keyboard=True
            )
        )

    elif data["step"] == "city":
        if message.lower() == "отмена":
            checkout_data.pop(user_id, None)
            await update.message.reply_text(
                "Заказ отменён.",
                reply_markup=main_menu()
            )
            return

        data["city"] = message

        cart = carts.get(user_id, [])
        total = sum(item["price"] for item in cart)

        order = (
            "НОВЫЙ ЗАКАЗ!\n\n"
            f"Имя: {data['name']}\n"
            f"Телефон: {data['phone']}\n"
            f"Город: {data['city']}\n\n"
            "ТОВАРЫ:\n"
        )

        for item in cart:
            order += (
                f"{item['name']} | Размер {item['size']} "
                f"| {item['price']} ₽\n"
            )

        order += f"\nИТОГО: {total} ₽"

        if ADMIN_ID:
            await context.bot.send_message(
                chat_id=int(ADMIN_ID),
                text=order
            )

        carts[user_id] = []
        checkout_data.pop(user_id, None)

        await update.message.reply_text(
            "Спасибо! Твой заказ оформлен.\n"
            "Мы свяжемся с тобой для подтверждения.",
            reply_markup=main_menu()
        )


async def receive_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    data = checkout_data.get(user_id)

    if not data or data.get("step") != "phone":
        return

    contact = update.message.contact

    if contact.user_id != user_id:
        await update.message.reply_text(
            "Отправь, пожалуйста, свой собственный номер."
        )
        return

    data["phone"] = contact.phone_number
    data["step"] = "city"

    await update.message.reply_text(
        "В каком городе ты находишься?",
        reply_markup=ReplyKeyboardMarkup(
            [["Отмена"]],
            resize_keyboard=True,
            one_time_keyboard=True
        )
    )


async def get_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Твой Telegram ID: {update.effective_user.id}"
    )


def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", get_id))
    app.add_handler(CallbackQueryHandler(callbacks))
    app.add_handler(MessageHandler(filters.CONTACT, receive_contact))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))

    print("Магазин запущен!")
    app.run_webhook(
    listen="0.0.0.0",
    port=int(os.environ.get("PORT", "10000")),
    url_path="telegram",
    webhook_url=f"{os.environ['WEBHOOK_URL'].rstrip('/')}/telegram"
    )


if __name__ == "__main__":
    main()
