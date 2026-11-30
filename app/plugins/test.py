import os
import re
import asyncio
import logging
from app.database import db
from app.config import Config
from pyrogram import Client, filters, enums
from pyrogram.errors import FloodWait

from typing import Union, Optional, AsyncGenerator

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

BTN_URL_REGEX = re.compile(r"(\[([^\[]+?)]\[buttonurl:/{0,2}(.+?)(:same)?])")
BOT_TOKEN_TEXT = "<b>1) create a bot using @BotFather\n2) Then you will get a message with bot token\n3) Forward that message to me</b>"
SESSION_STRING_SIZE = 351

def _get_media_obj(message):
    """Return the underlying media object for a message when present."""
    if not getattr(message, 'media', None):
        return None
    if message.media == enums.MessageMediaType.WEB_PAGE_PREVIEW:
        return None
    return getattr(message, message.media.value, None)


def _passes_filters(message, disabled_filters, blocked_exts, allowed_keywords, media_size):
    """Evaluate user-configured type, extension, keyword, and size filters against a message."""
    if message.empty or message.service:
        return True

    # Identify message category matching database.py filter keys
    if getattr(message, 'media', None) and message.media != enums.MessageMediaType.WEB_PAGE_PREVIEW:
        msg_type = message.media.value
    elif getattr(message, 'text', None):
        msg_type = 'text'
    else:
        msg_type = None

    if disabled_filters and msg_type in disabled_filters:
        return False

    media_obj = _get_media_obj(message)
    file_name = (getattr(media_obj, 'file_name', None) or '') if media_obj else ''
    file_size = getattr(media_obj, 'file_size', None) if media_obj else None

    if blocked_exts and file_name:
        ext = os.path.splitext(file_name)[1].lstrip('.').lower()
        if ext and ext in blocked_exts:
            return False

    if allowed_keywords:
        # Match against filename when available, falling back to caption/text for un-named media or text posts
        searchable = (file_name or getattr(message, 'caption', None) or getattr(message, 'text', None) or '').lower()
        if not any(kw in searchable for kw in allowed_keywords):
            return False

    if media_size and media_size[0]:
        limit_mb, mode = media_size
        if file_size is not None:
            size_mb = file_size / (1024 * 1024)
            if mode is True and not (size_mb > limit_mb):
                return False
            if mode is False and not (size_mb < limit_mb):
                return False
            if mode is None and not (round(size_mb) == limit_mb):
                return False

    return True


async def start_clone_bot(FwdBot, data=None):
   await FwdBot.start()
   #
   async def iter_messages(
      self, 
      chat_id: Union[int, str], 
      limit: int, 
      offset: int = 0,
      search: str = None,
      filter: "types.TypeMessagesFilter" = None,
      continuous: bool = False,
      filters: list = None,
      keywords: list = None,
      media_size: list = None,
      extensions: list = None,
      skip_duplicate = False,
      sts = None,
      ) -> Optional[AsyncGenerator["types.Message", None]]:
        """Iterate through a chat sequentially while applying configured filters and duplicate checks."""
        disabled_filters = set(filters or [])
        blocked_exts = {e.lstrip('.').lower() for e in (extensions or []) if e}
        allowed_keywords = [k.lower() for k in (keywords or []) if k]

        # Track seen file_unique_ids in memory and persist via the bot's local MongoDB
        seen_files = set()
        target_chat_id = skip_duplicate if skip_duplicate else None

        current = offset
        while True:
            new_diff = 200  # Telegram get_messages allows up to 200 IDs per call

            if not continuous and limit > 0:
                new_diff = min(200, limit - current)
                if new_diff <= 0:
                    return

            # Track batch end explicitly so current advances once per batch rather than skipping IDs
            batch_end = current + new_diff

            try:
                messages = await self.get_messages(chat_id, list(range(current, batch_end + 1)))
            except FloodWait as e:
                await asyncio.sleep(e.value)
                continue
            except Exception:
                messages = []

            valid_messages = [m for m in messages if m and not m.empty]

            if not valid_messages:
                if continuous:
                    await asyncio.sleep(10)
                    continue
                elif limit > 0 and batch_end < limit:
                    # Continue past deleted/empty ID ranges until reaching the requested end message ID
                    current = batch_end + 1
                    continue
                else:
                    return

            for message in valid_messages:
                if sts is not None and getattr(message, 'id', None):
                    # Advance checkpoint cursor even for filtered/duplicate messages so restarts skip already-inspected IDs
                    sts.data[sts.id]['next_id'] = message.id + 1

                if not _passes_filters(message, disabled_filters, blocked_exts, allowed_keywords, media_size):
                    yield "FILTERED"
                    continue

                if target_chat_id and not (message.empty or message.service):
                    media_obj = _get_media_obj(message)
                    unique_id = getattr(media_obj, 'file_unique_id', None) if media_obj else None
                    if unique_id:
                        if unique_id in seen_files:
                            yield "DUPLICATE"
                            continue
                        try:
                            if await db.is_duplicate(target_chat_id, unique_id):
                                seen_files.add(unique_id)
                                yield "DUPLICATE"
                                continue
                            await db.add_duplicate(target_chat_id, unique_id)
                        except Exception as e:
                            logger.warning(f"Duplicate DB check failed, continuing with in-memory set: {e}")
                        seen_files.add(unique_id)

                yield message

            current = batch_end + 1

   #
   FwdBot.iter_messages = iter_messages
   return FwdBot

class CLIENT: 
  def __init__(self):
     self.api_id = Config.API_ID
     self.api_hash = Config.API_HASH
    
  def client(self, data, user=None):
     if user == None and data.get('is_bot') == False:
        return Client("USERBOT", self.api_id, self.api_hash, session_string=data.get('session'))
     elif user == True:
        return Client("USERBOT", self.api_id, self.api_hash, session_string=data)
     elif user != False:
        data = data.get('token')
     return Client("BOT", self.api_id, self.api_hash, bot_token=data, in_memory=True)
  
  async def add_bot(self, bot, message):
     user_id = int(message.from_user.id)
     msg = await bot.ask(chat_id=user_id, text=BOT_TOKEN_TEXT)
     if msg.text=='/cancel':
        return await msg.reply('<b>process cancelled !</b>')
     elif not msg.forward_date:
       return await msg.reply_text("<b>This is not a forward message</b>")
     elif str(msg.forward_from.id) != "93372553":
       return await msg.reply_text("<b>This message was not forward from bot father</b>")
     bot_token = re.findall(r'\d[0-9]{8,10}:[0-9A-Za-z_-]{35}', msg.text, re.IGNORECASE)
     bot_token = bot_token[0] if bot_token else None
     if not bot_token:
       return await msg.reply_text("<b>There is no bot token in that message</b>")
     try:
       _client = await start_clone_bot(self.client(bot_token, False), True)
     except Exception as e:
       await msg.reply_text(f"<b>BOT ERROR:</b> `{e}`")
       return
     _bot = _client.me
     details = {
       'id': _bot.id,
       'is_bot': True,
       'user_id': user_id,
       'name': _bot.first_name,
       'token': bot_token,
       'username': _bot.username 
     }
     await db.add_bot(details)
     return True
    
  async def add_session(self, bot, message):
     user_id = int(message.from_user.id)
     text = "<b>⚠️ DISCLAIMER ⚠️</b>\n\n<code>you can use your session for forward message from private chat to another chat.\nPlease add your pyrogram session with your own risk. Their is a chance to ban your account. My developer is not responsible if your account may get banned.</code>"
     await bot.send_message(user_id, text=text)
     msg = await bot.ask(chat_id=user_id, text="<b>send your pyrogram session.\nGet it from trusted sources.\n\n/cancel - cancel the process</b>")
     if msg.text=='/cancel':
        return await msg.reply('<b>process cancelled !</b>')
     elif len(msg.text) < SESSION_STRING_SIZE:
        return await msg.reply('<b>invalid session sring</b>')
     try:
       client = await start_clone_bot(self.client(msg.text, True), True)
     except Exception as e:
       await msg.reply_text(f"<b>USER BOT ERROR:</b> `{e}`")
       return
     user = client.me
     details = {
       'id': user.id,
       'is_bot': False,
       'user_id': user_id,
       'name': user.first_name,
       'session': msg.text,
       'username': user.username
     }
     await db.add_bot(details)
     return True
    
@Client.on_message(filters.private & filters.command('reset'))
async def forward_tag(bot, m):
   # Fetch factory defaults using a non-existent sentinel user ID and overwrite user's config
   default = await db.get_configs("01")
   await db.update_configs(m.from_user.id, default)
   await m.reply("<b>✅ Your settings have been reset to defaults.</b>")

@Client.on_message(filters.command('resetall') & filters.user(Config.BOT_OWNER_ID))
async def resetall(bot, message):
  users = await db.get_all_users()
  sts = await message.reply("**processing**")
  TEXT = "total: {}\nsuccess: {}\nfailed: {}\nexcept: {}"
  total = success = failed = already = 0
  ERRORS = []
  async for user in users:
      user_id = user['id']
      default = await db.get_configs("01")
      total += 1
      if total %10 == 0:
         await sts.edit(TEXT.format(total, success, failed, already))
      try: 
         await db.update_configs(user_id, default)
         success += 1
      except Exception as e:
         ERRORS.append(e)
         failed += 1
  if ERRORS:
     await message.reply(ERRORS[:100])
  await sts.edit("completed\n" + TEXT.format(total, success, failed, already))
  
async def get_configs(user_id):
  #configs = temp.CONFIGS.get(user_id)
  #if not configs:
  configs = await db.get_configs(user_id)
  #temp.CONFIGS[user_id] = configs 
  return configs
                          
async def update_configs(user_id, key, value):
  current = await db.get_configs(user_id)
  if key in ['caption', 'metadata_caption', 'duplicate', 'forward_tag', 'protect', 'file_size', 'size_limit', 'extension', 'keywords', 'button']:
     current[key] = value
  else: 
     current['filters'][key] = value
 # temp.CONFIGS[user_id] = value
  await db.update_configs(user_id, current)
    
def parse_buttons(text, markup=True):
    buttons = []
    for match in BTN_URL_REGEX.finditer(text):
        n_escapes = 0
        to_check = match.start(1) - 1
        while to_check > 0 and text[to_check] == "\\":
            n_escapes += 1
            to_check -= 1

        if n_escapes % 2 == 0:
            if bool(match.group(4)) and buttons:
                buttons[-1].append(InlineKeyboardButton(
                    text=match.group(2),
                    url=match.group(3).replace(" ", "")))
            else:
                buttons.append([InlineKeyboardButton(
                    text=match.group(2),
                    url=match.group(3).replace(" ", ""))])
    if markup and buttons:
       buttons = InlineKeyboardMarkup(buttons)
    return buttons if buttons else None
