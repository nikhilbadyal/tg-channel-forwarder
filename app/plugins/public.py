import re
from .utils import STS
from app.database import db
from app.config import temp
from app.translation import Translation
from pyrogram import Client, filters, enums
from pyrogram.errors.exceptions.not_acceptable_406 import ChannelPrivate as PrivateChat
from pyrogram.errors.exceptions.bad_request_400 import ChannelInvalid, UsernameInvalid, UsernameNotModified, ChannelPrivate
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove


def _parse_skip_value(text: str):
    """Parse the starting message offset from either the quick-tap label or a plain integer."""
    cleaned = text.strip()
    if cleaned.lower().startswith("0"):
        return 0
    if cleaned.isdigit():
        return int(cleaned)
    return None


#===================Run Function===================#

@Client.on_message(filters.private & filters.command(["fwd", "forward"]))
async def run(bot, message):
    await start_forward_flow(bot, message.from_user.id, message.chat.id, message.reply_text)


@Client.on_callback_query(filters.regex(r'^start_forward$'))
async def start_forward_cb(bot, query):
    # Answer callback immediately to clear Telegram's loading spinner before prompting
    await query.answer()
    await start_forward_flow(bot, query.from_user.id, query.message.chat.id, query.message.reply_text)


async def start_forward_flow(bot, user_id, chat_id_ctx, reply_fn):
    buttons = []
    btn_data = {}
    _bot = await db.get_bot(user_id)
    if not _bot:
        # Offer a direct Settings shortcut instead of making the user type /settings manually
        return await reply_fn(
            "<b>No bot or userbot is configured yet.</b>\n\nTap below to add one first:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🤖 Add Bot / Userbot", callback_data="settings#bots")]])
        )

    channels = await db.get_user_channels(user_id)
    if not channels:
        # Let first-time users jump straight into adding their destination channel
        return await reply_fn(
            "<b>No target channel is set yet.</b>\n\nAdd the destination channel where forwarded messages should go:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➕ Add Target Channel", callback_data="settings#addchannel")]])
        )

    if len(channels) > 1:
        for channel in channels:
            buttons.append([KeyboardButton(f"{channel['title']}")])
            btn_data[channel['title']] = channel['chat_id']
        buttons.append([KeyboardButton("Cancel")])
        _toid = await bot.ask(
            chat_id_ctx,
            Translation.TO_MSG,
            reply_markup=ReplyKeyboardMarkup(buttons, one_time_keyboard=True, resize_keyboard=True)
        )
        if not _toid.text or _toid.text.lower().startswith(('/', 'cancel')):
            return await reply_fn(Translation.CANCEL, reply_markup=ReplyKeyboardRemove())
        to_title = _toid.text
        toid = btn_data.get(to_title)
        if not toid:
            return await reply_fn("<b>Invalid channel chosen.</b> Send /forward to try again.", reply_markup=ReplyKeyboardRemove())
    else:
        toid = channels[0]['chat_id']
        to_title = channels[0]['title']

    fromid = await bot.ask(chat_id_ctx, Translation.FROM_MSG, reply_markup=ReplyKeyboardRemove(), disable_web_page_preview=True)
    if fromid.text and fromid.text.lower().startswith(('/cancel', '/')) or (fromid.text and fromid.text.lower() == 'cancel'):
        await reply_fn(Translation.CANCEL)
        return

    continuous = False

    # Handle "Saved Messages" input
    if fromid.text and fromid.text.lower() in ["me", "saved"]:
        if _bot.get('is_bot'):
            return await reply_fn(
                "<b>Saved Messages requires a Userbot.</b>\n\nAdd a Userbot session in Settings, then run /forward again.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🤖 Open Bot Settings", callback_data="settings#bots")]])
            )

        chat_id = "me"
        title = "Saved Messages"

        mode_msg = await bot.ask(chat_id_ctx, Translation.SAVED_MSG_MODE)
        if not mode_msg.text or mode_msg.text.lower().startswith(('/cancel', '/')) or mode_msg.text.lower() == 'cancel':
            await reply_fn(Translation.CANCEL)
            return

        if "live" in mode_msg.text.lower() or "2" in mode_msg.text:
            continuous = True
            last_msg_id = 1000000
        else:
            limit_msg = await bot.ask(chat_id_ctx, Translation.SAVED_MSG_LIMIT)
            if not limit_msg.text or limit_msg.text.lower().startswith(('/cancel', '/')) or limit_msg.text.lower() == 'cancel':
                await reply_fn(Translation.CANCEL)
                return

            if limit_msg.text.lower() == "all":
                # iter_messages stops at limit, so "all" uses a high ceiling rather than 0
                last_msg_id = 10000000
            elif not limit_msg.text.isdigit():
                await reply_fn("<b>Invalid number.</b> Send /forward to try again.")
                return
            else:
                last_msg_id = int(limit_msg.text)

    elif fromid.text and not fromid.forward_date:
        regex = re.compile(r"(https://)?(t\.me/|telegram\.me/|telegram\.dog/)(c/)?(\d+|[a-zA-Z_0-9]+)/(\d+)$")
        match = regex.match(fromid.text.strip().replace("?single", ""))
        if not match:
            return await reply_fn(
                "<b>Invalid link.</b>\n\nSend a post link like <code>https://t.me/channel/100</code> or <code>https://t.me/c/123456/100</code>, or forward the last post."
            )
        chat_id = match.group(4)
        last_msg_id = int(match.group(5))
        if chat_id.isnumeric():
            chat_id = int("-100" + chat_id)
    elif fromid.forward_from_chat and fromid.forward_from_chat.type in [enums.ChatType.CHANNEL]:
        last_msg_id = fromid.forward_from_message_id
        chat_id = fromid.forward_from_chat.username or fromid.forward_from_chat.id
        if last_msg_id is None:
            return await reply_fn("<b>Could not read the message ID.</b> Please paste the last message link from that chat instead.")
    else:
        await reply_fn("<b>Invalid input.</b> Please paste a channel message link or forward a message from the source channel.")
        return

    if chat_id != "me":
        try:
            title = (await bot.get_chat(chat_id)).title
        except (PrivateChat, ChannelPrivate, ChannelInvalid):
            title = "Private Chat" if fromid.text else fromid.forward_from_chat.title
        except (UsernameInvalid, UsernameNotModified):
            return await reply_fn("<b>Invalid channel link or username.</b>")
        except Exception as e:
            return await reply_fn(f"<b>Error:</b> <code>{e}</code>")

    # Provide a 1-tap default for starting from the beginning instead of making every user type "0"
    skip_keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("0 (From Start)")], [KeyboardButton("Cancel")]],
        one_time_keyboard=True,
        resize_keyboard=True
    )
    skipno = await bot.ask(chat_id_ctx, Translation.SKIP_MSG, reply_markup=skip_keyboard)
    if not skipno.text or skipno.text.lower().startswith(('/cancel', '/')) or skipno.text.lower() == 'cancel':
        await reply_fn(Translation.CANCEL, reply_markup=ReplyKeyboardRemove())
        return

    skip_value = _parse_skip_value(skipno.text)
    if skip_value is None:
        await reply_fn("<b>Please enter a valid number (e.g. <code>0</code>).</b> Send /forward to try again.", reply_markup=ReplyKeyboardRemove())
        return

    # Clear the reply keyboard before presenting the inline confirmation card
    cleanup_msg = await reply_fn("⏳", reply_markup=ReplyKeyboardRemove())
    await cleanup_msg.delete()

    forward_id = f"{user_id}-{skipno.id}"
    buttons = [[
        InlineKeyboardButton('✅ Start Forwarding', callback_data=f"start_public_{forward_id}"),
        InlineKeyboardButton('✖ Cancel', callback_data="close_btn")
    ]]
    reply_markup = InlineKeyboardMarkup(buttons)
    await reply_fn(
        text=Translation.DOUBLE_CHECK.format(
            botname=_bot['name'],
            botuname=_bot['username'],
            from_chat=title,
            to_chat=to_title,
            skip=skip_value
        ),
        disable_web_page_preview=True,
        reply_markup=reply_markup
    )
    STS(forward_id).store(chat_id, toid, skip_value, int(last_msg_id), continuous=continuous)
