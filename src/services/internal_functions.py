import asyncio
import logging
from aiogram.types import (
    Message,
    MediaGroup,
    ReplyKeyboardMarkup,
    InlineKeyboardMarkup,
    LabeledPrice,
)

from aiogram.dispatcher import FSMContext
from aiogram.utils.exceptions import MessageToDeleteNotFound, WrongFileIdentifier, ChatNotFound
from src.keyboards import user_authorized_kb, admin_kb
from src.states import user_authorized_fsm
from src.database import postgres_dbms
from src.services import localization as loc   # ← ВАЖНО: services, не localizations
from bot_init import bot, ADMIN_ID            # ← без YOOMONEY_TOKEN



async def sub_renewal(message, state: FSMContext, months_number: int, discount: float):
    """
    Создать платёж Stars на продление подписки и отправить invoice пользователю.

    :param months_number: сколько месяцев продлеваем
    :param discount: скидка 0..1 (например 0.1 = 10%)
    """
    # клиент
    client_id = await postgres_dbms.get_clientID_by_telegramID(message.from_user.id)

    # инфо о подписке: sub_id, title, desc, price
    sub_id, sub_title, _, sub_price = await postgres_dbms.get_subscription_info_by_clientID(client_id)

    # считаем цену в Stars: берём price как "Stars за месяц"
    base_price = sub_price * months_number
    final_price = int(max(base_price * (1 - discount), 1))

    # создаём запись о платеже в БД
    payment_id = await postgres_dbms.insert_payment(client_id, sub_id, final_price, months_number)

    # payload будет использоваться в SUCCESSFUL_PAYMENT
    payload = f"sub_renewal:{payment_id}"

    prices = [
        LabeledPrice(
            label=loc.internal.msgs["invoice_label"].format(sub_title, months_number),
            amount=final_price,  # количество Stars
        )
    ]

    # переводим FSM в состояние ожидания оплаты (как у тебя сейчас логика "проверить оплату")
    await user_authorized_fsm.PaymentMenu.verification.set()
    await message.answer(
        loc.internal.msgs["invoice_created"],
        parse_mode="HTML",
        reply_markup=user_authorized_kb.payment_menu,
    )

    # отправляем invoice Stars
    await bot.send_invoice(
        chat_id=message.chat.id,
        title=loc.internal.msgs["invoice_title"].format(sub_title),
        description=loc.internal.msgs["invoice_description"].format(months_number),
        payload=payload,
        provider_token="",      # ПУСТАЯ строка для Stars
        currency="XTR",         # Telegram Stars
        prices=prices,
    )
