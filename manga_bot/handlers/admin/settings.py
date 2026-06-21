"""
settings.py — Bot sozlamalari (admin)
Kengaytirilgan: umumiy, premium, kanal, bildirishnoma, referal, sharh,
qidiruv, statistika, xavfsizlik, til, 18+, texnik ishlar
"""

import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from database import SettingsDB, AdminDB
from keyboards.main_kb import get_cancel_keyboard, get_admin_main_keyboard
from config import config

logger = logging.getLogger(__name__)
router = Router(name="admin_settings")


@router.callback_query(F.data == "admin:settings")
async def settings_menu(callback: CallbackQuery, t, lang: str, is_admin: bool):
    if not is_admin:
        await callback.answer(t.ERROR_PERMISSION_DENIED, show_alert=True)
        return

    from keyboards.inline_kb import InlineKeyboardBuilder, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=t.BTN_SETTINGS_GENERAL, callback_data="settings:general"))
    builder.row(
        InlineKeyboardButton(text=t.BTN_SETTINGS_PREMIUM, callback_data="settings:premium"),
        InlineKeyboardButton(text=t.BTN_SETTINGS_CHANNELS, callback_data="settings:channels"),
    )
    builder.row(
        InlineKeyboardButton(text=t.BTN_SETTINGS_NOTIF, callback_data="settings:notif"),
        InlineKeyboardButton(text=t.BTN_SETTINGS_REFERRAL, callback_data="settings:referral"),
    )
    builder.row(
        InlineKeyboardButton(text=t.BTN_SETTINGS_COMMENTS, callback_data="settings:comments"),
        InlineKeyboardButton(text=t.BTN_SETTINGS_SEARCH, callback_data="settings:search"),
    )
    builder.row(
        InlineKeyboardButton(text=t.BTN_SETTINGS_SECURITY, callback_data="settings:security"),
        InlineKeyboardButton(text=t.BTN_SETTINGS_18PLUS, callback_data="settings:18plus"),
    )
    builder.row(InlineKeyboardButton(text=t.BTN_SETTINGS_MAINTENANCE, callback_data="settings:maintenance"))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="admin:panel"))

    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(t.BOT_SETTINGS_MENU, reply_markup=builder.as_markup())
    await callback.answer()


# ==============================
# KANAL SOZLAMALARI (eng ko'p ishlatiladigan)
# ==============================

@router.callback_query(F.data.in_(["settings:channels", "admin:channels"]))
async def channels_settings(callback: CallbackQuery, t, lang: str):
    current = await SettingsDB.get("required_channels", "")
    post_channel = await SettingsDB.get("post_channel_id", "")
    channels_list = current if current else ("Hech qaysi" if lang == "uz" else "Нет")
    post_channel_text = post_channel if post_channel else ("Sozlanmagan" if lang == "uz" else "Не настроен")

    text = (
        f"📢 <b>Kanal sozlamalari</b>\n\n"
        f"📌 Post chiqariladigan kanal:\n<code>{post_channel_text}</code>\n\n"
        f"🔒 Majburiy obuna kanallari:\n<code>{channels_list}</code>\n\n"
        f"Format: @kanal1,@kanal2,@kanal3"
    )

    from keyboards.inline_kb import InlineKeyboardBuilder, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(
        text="📌 Post kanalini o'zgartirish" if lang == "uz" else "📌 Изменить канал постов",
        callback_data="settings:post_channel:edit"
    ))
    builder.row(InlineKeyboardButton(
        text="✏️ Obuna kanallarini o'zgartirish" if lang == "uz" else "✏️ Изменить каналы подписки",
        callback_data="settings:channels:edit"
    ))
    builder.row(InlineKeyboardButton(
        text="🗑 Tozalash" if lang == "uz" else "🗑 Очистить",
        callback_data="settings:channels:clear"
    ))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="admin:settings"))

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "settings:post_channel:edit")
async def post_channel_edit_start(callback: CallbackQuery, state: FSMContext, lang: str):
    await state.set_state("settings:waiting_post_channel")
    try:
        await callback.message.delete()
    except Exception:
        pass
    text = (
        "📌 Post chiqariladigan kanal ID sini yozing:\n\n"
        "Masalan: <code>-1001234567890</code>\n\n"
        "Kanal ID ni bilish uchun kanaldan xabarni @userinfobot ga forward qiling."
        if lang == "uz" else
        "📌 Введите ID канала для постов:\n\n"
        "Например: <code>-1001234567890</code>\n\n"
        "Чтобы узнать ID, перешлите сообщение из канала боту @userinfobot."
    )
    await callback.message.answer(text, reply_markup=get_cancel_keyboard(), parse_mode="HTML")
    await callback.answer()


@router.message(StateFilter("settings:waiting_post_channel"), F.text.in_(["❌ Bekor qilish", "❌ Отмена"]))
async def post_channel_edit_cancel(message: Message, t, lang: str, state: FSMContext):
    await state.clear()
    await message.answer(t.MAIN_MENU, reply_markup=get_admin_main_keyboard(lang))


@router.message(StateFilter("settings:waiting_post_channel"))
async def post_channel_edit_save(message: Message, db_user, t, lang: str, state: FSMContext, admin_level: str):
    channel_id = message.text.strip()

    # Tekshirish — raqam yoki @username bo'lishi kerak
    if not (channel_id.startswith("-100") and channel_id[4:].isdigit()) and not channel_id.startswith("@"):
        await message.answer(
            "❌ Noto'g'ri format! Masalan: <code>-1001234567890</code> yoki <code>@kanalUsername</code>" if lang == "uz"
            else "❌ Неверный формат! Например: <code>-1001234567890</code> или <code>@channelUsername</code>",
            parse_mode="HTML"
        )
        return

    await SettingsDB.set("post_channel_id", channel_id, db_user.id)
    await state.clear()

    await AdminDB.log_action(
        admin_id=db_user.id, admin_level=admin_level,
        action="update_post_channel", details=channel_id,
    )

    await message.answer(
        f"✅ Post kanali yangilandi: <code>{channel_id}</code>" if lang == "uz"
        else f"✅ Канал постов обновлён: <code>{channel_id}</code>",
        reply_markup=get_admin_main_keyboard(lang),
        parse_mode="HTML"
    )



    await state.set_state("settings:waiting_channels")
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        "📢 Kanallarni yozing (vergul bilan ajratib):\nMasalan: @kanal1,@kanal2",
        reply_markup=get_cancel_keyboard()
    )
    await callback.answer()


@router.message(StateFilter("settings:waiting_channels"), F.text.in_(["❌ Bekor qilish", "❌ Отмена"]))
async def channels_edit_cancel(message: Message, t, lang: str, state: FSMContext):
    await state.clear()
    await message.answer(t.MAIN_MENU, reply_markup=get_admin_main_keyboard(lang))


@router.message(StateFilter("settings:waiting_channels"))
async def channels_edit_save(message: Message, db_user, t, lang: str, state: FSMContext, admin_level: str):
    channels = message.text.strip()
    await SettingsDB.set("required_channels", channels, db_user.id)
    await state.clear()

    await AdminDB.log_action(
        admin_id=db_user.id, admin_level=admin_level, action="update_channels", details=channels,
    )

    await message.answer("✅ Kanallar yangilandi!", reply_markup=get_admin_main_keyboard(lang))


@router.callback_query(F.data == "settings:channels:clear")
async def channels_clear(callback: CallbackQuery, db_user, t):
    await SettingsDB.set("required_channels", "", db_user.id)
    await callback.answer("✅ Kanallar tozalandi!", show_alert=True)


# ==============================
# REKLAMA MATNI
# ==============================

@router.callback_query(F.data == "settings:general")
async def general_settings(callback: CallbackQuery, t, lang: str):
    from keyboards.inline_kb import InlineKeyboardBuilder, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(
        text="💼 Reklama matnini o'zgartirish" if lang == "uz" else "💼 Изменить рекламный текст",
        callback_data="settings:ad_text:edit"
    ))
    builder.row(InlineKeyboardButton(
        text="👋 Xush kelibsiz matnini o'zgartirish" if lang == "uz" else "👋 Изменить приветствие",
        callback_data="settings:welcome:edit"
    ))
    builder.row(InlineKeyboardButton(text="🔙", callback_data="admin:settings"))

    await callback.message.edit_text("🤖 Umumiy sozlamalar" if lang == "uz" else "🤖 Общие настройки", reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data == "settings:ad_text:edit")
async def ad_text_edit_start(callback: CallbackQuery, t, state: FSMContext):
    await state.set_state("settings:waiting_ad_text")
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer("💼 Yangi reklama matnini yozing:", reply_markup=get_cancel_keyboard())
    await callback.answer()


@router.message(StateFilter("settings:waiting_ad_text"), F.text.in_(["❌ Bekor qilish", "❌ Отмена"]))
async def ad_text_cancel(message: Message, t, lang: str, state: FSMContext):
    await state.clear()
    await message.answer(t.MAIN_MENU, reply_markup=get_admin_main_keyboard(lang))


@router.message(StateFilter("settings:waiting_ad_text"))
async def ad_text_save(message: Message, db_user, t, lang: str, state: FSMContext):
    await SettingsDB.set("ad_text", message.html_text, db_user.id)
    await state.clear()
    await message.answer("✅ Reklama matni yangilandi!", reply_markup=get_admin_main_keyboard(lang))


@router.callback_query(F.data == "settings:welcome:edit")
async def welcome_text_edit_start(callback: CallbackQuery, t, state: FSMContext):
    await state.set_state("settings:waiting_welcome_text")
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer("👋 Yangi xush kelibsiz matnini yozing:", reply_markup=get_cancel_keyboard())
    await callback.answer()


@router.message(StateFilter("settings:waiting_welcome_text"), F.text.in_(["❌ Bekor qilish", "❌ Отмена"]))
async def welcome_text_cancel(message: Message, t, lang: str, state: FSMContext):
    await state.clear()
    await message.answer(t.MAIN_MENU, reply_markup=get_admin_main_keyboard(lang))


@router.message(StateFilter("settings:waiting_welcome_text"))
async def welcome_text_save(message: Message, db_user, t, lang: str, state: FSMContext):
    await SettingsDB.set("welcome_text", message.html_text, db_user.id)
    await state.clear()
    await message.answer("✅ Xush kelibsiz matni yangilandi!", reply_markup=get_admin_main_keyboard(lang))


# ==============================
# PREMIUM SOZLAMALARI
# ==============================

@router.callback_query(F.data == "settings:premium")
async def premium_settings(callback: CallbackQuery, t, lang: str):
    text = (
        f"💎 <b>Premium sozlamalari</b>\n\n"
        f"💰 1 oy: {config.premium.price_1_month} so'm\n"
        f"💰 3 oy: {config.premium.price_3_month} so'm\n"
        f"💰 1 yil: {config.premium.price_1_year} so'm\n\n"
        f"⏰ Erta kirish: {config.premium.early_access_hours} soat\n"
        f"🎁 Trial muddat: {config.premium.trial_days} kun\n\n"
        f"<i>Narxlarni o'zgartirish uchun Render Environment Variables dan foydalaning</i>"
    )

    from keyboards.inline_kb import InlineKeyboardBuilder, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙", callback_data="admin:settings"))

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()


# ==============================
# TEXNIK ISHLAR REJIMI
# ==============================

@router.callback_query(F.data == "settings:maintenance")
async def maintenance_toggle(callback: CallbackQuery, db_user, t, lang: str, admin_level: str):
    if admin_level != "president":
        await callback.answer("⛔ Faqat President Admin sozlay oladi!", show_alert=True)
        return

    current = await SettingsDB.get("maintenance_mode", "false")
    new_status = "false" if current == "true" else "true"

    await SettingsDB.set("maintenance_mode", new_status, db_user.id)

    await AdminDB.log_action(
        admin_id=db_user.id, admin_level="president", action="toggle_maintenance", details=new_status,
    )

    status_text = ("🔧 Yoqildi" if new_status == "true" else "✅ O'chirildi") if lang == "uz" else ("🔧 Включено" if new_status == "true" else "✅ Выключено")
    await callback.answer(f"Texnik ishlar rejimi: {status_text}", show_alert=True)


# ==============================
# SODDALASHTIRILGAN QOLGAN SOZLAMALAR
# (har biri o'z menyusiga ega, lekin asosiy strukturasi bir xil)
# ==============================

@router.callback_query(F.data.in_([
    "settings:notif", "settings:referral", "settings:comments",
    "settings:search", "settings:security", "settings:18plus"
]))
async def generic_settings_view(callback: CallbackQuery, t, lang: str):
    section = callback.data.split(":")[1]

    info_map = {
        "notif": (
            f"🔔 <b>Bildirishnoma sozlamalari</b>\n\nPremium eslatma kunlari: {config.premium.reminder_days}"
        ),
        "referral": (
            f"🎁 <b>Referal sozlamalari</b>\n\n"
            f"Bonus: {config.referral.bonus_days} kun\n"
            f"Maksimal referal: {config.referral.max_referrals}"
        ),
        "comments": (
            f"💬 <b>Sharh sozlamalari</b>\n\n"
            f"Min uzunlik: {config.min_comment_length}\n"
            f"Max uzunlik: {config.max_comment_length}"
        ),
        "search": (
            f"🔍 <b>Qidiruv sozlamalari</b>\n\nMin belgi soni: {config.min_search_length}"
        ),
        "security": (
            f"🛡 <b>Xavfsizlik sozlamalari</b>\n\n"
            f"Rate limit: {config.antiflood.rate_limit}/daqiqa\n"
            f"Ban vaqti: {config.antiflood.ban_time} soniya\n"
            f"Max warn: {config.max_warns}"
        ),
        "18plus": (
            "🔞 <b>18+ sozlamalari</b>\n\nYosh chegarasi kontentni belgilash admin panel orqali amalga oshiriladi."
        ),
    }

    text = info_map.get(section, "—")

    from keyboards.inline_kb import InlineKeyboardBuilder, InlineKeyboardButton
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙", callback_data="admin:settings"))

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()
