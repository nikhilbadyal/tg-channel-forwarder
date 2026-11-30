import os
import re
import html
import time
import asyncio
import logging
from .utils import STS
from app.database import db
from .test import CLIENT, start_clone_bot
from app.config import Config, temp
from app.translation import Translation
from pyrogram import Client, filters, enums
from pyrogram.errors import FloodWait, MessageNotModified
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

CLIENT = CLIENT()
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
TEXT = Translation.TEXT

@Client.on_callback_query(filters.regex(r'^start_public'))
async def pub_(bot, message):
    user = message.from_user.id
    temp.CANCEL[user] = False
    frwd_id = message.data.split("_")[2]
    if temp.lock.get(user) and str(temp.lock.get(user))=="True":
      return await message.answer("please wait until previous task complete", show_alert=True)
    sts = STS(frwd_id)
    if not sts.verify():
      await message.answer("your are clicking on my old button", show_alert=True)
      return await message.message.delete()
    i = sts.get(full=True)
    if i.TO in temp.IS_FRWD_CHAT:
      return await message.answer("In Target chat a task is progressing. please wait until task complete", show_alert=True)
    m = await msg_edit(message.message, "<code>verifying your data's, please wait.</code>")
    _bot, caption, forward_tag, data, protect, button = await sts.get_data(user)
    if not _bot:
      return await msg_edit(m, "<code>You didn't added any bot. Please add a bot using /settings !</code>", wait=True)
    try:
      client = await start_clone_bot(CLIENT.client(_bot))
    except Exception as e:  
      return await m.edit(e)
    await msg_edit(m, "<code>processing..</code>")
    try: 
       # Just check if we can access messages. If continuous, limit might be huge.
       await client.get_messages(sts.get("FROM"), 1)
    except:
       await msg_edit(m, f"**Source chat may be a private channel / group. Use userbot (user must be member over there) or  if Make Your [Bot](t.me/{_bot['username']}) an admin over there**", retry_btn(frwd_id), True)
       return await stop(client, user)
    try:
       k = await client.send_message(i.TO, "Testing")
       await k.delete()
    except:
       await msg_edit(m, f"**Please Make Your [UserBot / Bot](t.me/{_bot['username']}) Admin In Target Channel With Full Permissions**", retry_btn(frwd_id), True)
       return await stop(client, user)
    temp.forwardings += 1
    await db.add_frwd(user)
    sts.add(time=True)
    sleep = 1 if _bot['is_bot'] else 10
    await msg_edit(m, "<code>Processing...</code>") 
    temp.IS_FRWD_CHAT.append(i.TO)
    temp.lock[user] = locked = True
    if locked:
        try:
          MSG = []
          pling=0
          await edit(m, '📊 Live Details', 10, sts)
          print(f"Starting Forwarding Process... From :{sts.get('FROM')} To: {sts.get('TO')} Totel: {sts.get('limit')} stats : {sts.get('skip')})")

          # Use getattr to safely check for 'continuous' attribute since old STS objects might not have it
          is_continuous = getattr(sts, 'continuous', False)

          async for message in client.iter_messages(
            client,
            chat_id=sts.get('FROM'), 
            limit=int(sts.get('limit')), 
            offset=int(sts.get('skip')) if sts.get('skip') else 0,
            continuous=is_continuous,
            filters=data.get('filters'),
            keywords=data.get('keywords'),
            media_size=data.get('media_size'),
            extensions=data.get('extensions'),
            skip_duplicate=data.get('skip_duplicate')
            ):
                if await is_cancelled(client, user, m, sts):
                   return
                if pling %20 == 0: 
                   await edit(m, '📊 Live Details', 10, sts)
                pling += 1
                sts.add('fetched')
                if message == "DUPLICATE":
                   sts.add('duplicate')
                   continue 
                elif message == "FILTERED":
                   sts.add('filtered')
                   continue 
                if message.empty or message.service:
                   sts.add('deleted')
                   continue
                if forward_tag:
                   MSG.append(message.id)
                   notcompleted = len(MSG)
                   completed = sts.get('total') - sts.get('fetched')
                   if ( notcompleted >= 100 
                        or completed <= 100): 
                      await forward(client, MSG, m, sts, protect)
                      sts.add('total_files', notcompleted)
                      await asyncio.sleep(10)
                      MSG = []
                else:
                   new_caption = custom_caption(message, caption, metadata_caption=data.get('metadata_caption', True))
                   details = {"msg_id": message.id, "media": media(message), "caption": new_caption, 'button': button, "protect": protect}
                   await copy(client, details, m, sts)
                   sts.add('total_files')
                   await asyncio.sleep(sleep)
          # Flush any remaining batch when forward_tag=True and trailing messages were filtered
          if forward_tag and MSG:
             await forward(client, MSG, m, sts, protect)
             sts.add('total_files', len(MSG))
             MSG = [] 
        except Exception as e:
            await msg_edit(m, f'<b>ERROR:</b>\n<code>{e}</code>', wait=True)
            temp.IS_FRWD_CHAT.remove(sts.TO)
            return await stop(client, user)
        temp.IS_FRWD_CHAT.remove(sts.TO)
        await send(client, user, "<b>✅ Forwarding completed!</b>")
        await edit(m, '✅ Completed', "completed", sts) 
        await stop(client, user)
            
async def copy(bot, msg, m, sts):
   try:
     # Force HTML parse mode when sending generated/HTML captions so underscores in filenames or channel titles are not parsed as italics
     caption_text = msg.get("caption")
     parse_mode = enums.ParseMode.HTML if caption_text else None
     if msg.get("media") and caption_text:
        await bot.send_cached_media(
              chat_id=sts.get('TO'),
              file_id=msg.get("media"),
              caption=caption_text,
              parse_mode=parse_mode,
              reply_markup=msg.get('button'),
              protect_content=msg.get("protect"))
     else:
        await bot.copy_message(
              chat_id=sts.get('TO'),
              from_chat_id=sts.get('FROM'),    
              caption=caption_text,
              parse_mode=parse_mode,
              message_id=msg.get("msg_id"),
              reply_markup=msg.get('button'),
              protect_content=msg.get("protect"))
   except FloodWait as e:
     await edit(m, 'Progressing', e.value, sts)
     await asyncio.sleep(e.value)
     await edit(m, 'Progressing', 10, sts)
     await copy(bot, msg, m, sts)
   except Exception as e:
     # Improved error logging to debug "Not Forwarding" issues
     print(f"Failed to copy message {msg.get('msg_id')}: {e}")
     sts.add('deleted')
        
async def forward(bot, msg, m, sts, protect):
   try:                             
     await bot.forward_messages(
           chat_id=sts.get('TO'),
           from_chat_id=sts.get('FROM'), 
           protect_content=protect,
           message_ids=msg)
   except FloodWait as e:
     await edit(m, 'Progressing', e.value, sts)
     await asyncio.sleep(e.value)
     await edit(m, 'Progressing', 10, sts)
     await forward(bot, msg, m, sts, protect)
   except Exception as e:
      print(f"Failed to forward messages {msg}: {e}")
      sts.add('deleted')

PROGRESS = """
📈 Percetage: {0} %

♻️ Feched: {1}

♻️ Fowarded: {2}

♻️ Remaining: {3}

♻️ Stataus: {4}

⏳️ ETA: {5}
"""

async def msg_edit(msg, text, button=None, wait=None):
    try:
        return await msg.edit(text, reply_markup=button)
    except MessageNotModified:
        pass 
    except FloodWait as e:
        if wait:
           await asyncio.sleep(e.value)
           return await msg_edit(msg, text, button, wait)
        
async def edit(msg, title, status, sts):
   i = sts.get(full=True)
   status = 'Forwarding' if status == 10 else f"Sleeping {status}s" if str(status).isnumeric() else status

   # Compute progress and speed relative to skip offset so resumed jobs don't skew ETA
   processed = max(0, int(i.fetched) - int(i.skip))
   total_work = max(1, int(i.total) - int(i.skip)) if int(i.total) > int(i.skip) else 1
   pct_num = min(100, max(0, round(processed * 100 / total_work)))
   percentage = str(pct_num)

   now = time.time()
   diff = max(1, int(now - i.start))
   speed = processed / diff
   remaining_msgs = max(0, int(i.total) - int(i.fetched))
   if status in ["cancelled", "completed"]:
      eta_str = "Done"
   elif speed > 0:
      eta_ms = round((remaining_msgs / speed) * 1000)
      eta_str = TimeFormatter(milliseconds=eta_ms) or "0s"
   else:
      eta_str = "Calculating..."

   # Use an exact 10-slot progress bar (clamped 0..10) instead of 11 dots
   filled = min(10, pct_num // 10)
   progress = f"[{'█' * filled}{'░' * (10 - filled)}]"
   fetched_display = f"{i.fetched} / {i.total}" if (int(i.total) > 0 and not getattr(i, 'continuous', False)) else str(i.fetched)

   button = [[InlineKeyboardButton(title, f'fwrdstatus#{status}#{eta_str}#{percentage}#{i.id}')]]
   text = TEXT.format(fetched_display, i.total_files, i.duplicate, i.filtered, i.deleted, i.skip, status, percentage, eta_str, progress)
   if status in ["cancelled", "completed"]:
      # Keep completed/cancelled cards clean with a close button instead of third-party promo links
      button.append([InlineKeyboardButton('✖ Close', 'close_btn')])
   else:
      button.append([InlineKeyboardButton('✖ Cancel', 'terminate_frwd')])
   await msg_edit(msg, text, InlineKeyboardMarkup(button))
   
async def is_cancelled(client, user, msg, sts):
   if temp.CANCEL.get(user)==True:
      temp.IS_FRWD_CHAT.remove(sts.TO)
      await edit(msg, "✖ Cancelled", "cancelled", sts)
      await send(client, user, "<b>❌ Forwarding Process Cancelled</b>")
      await stop(client, user)
      return True 
   return False 

async def stop(client, user):
   try:
     await client.stop()
   except:
     pass 
   await db.rmve_frwd(user)
   temp.forwardings -= 1
   temp.lock[user] = False 
    
async def send(bot, user, text):
   try:
      await bot.send_message(user, text=text)
   except:
      pass 
     
def _format_duration(seconds):
  """Format media duration in seconds into MM:SS or H:MM:SS for captions."""
  if not seconds:
    return ""
  total = int(seconds)
  hours, rem = divmod(total, 3600)
  minutes, secs = divmod(rem, 60)
  return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def _extract_media_meta(msg):
  """Collect escaped metadata fields from a Telegram media message."""
  media_obj = getattr(msg, msg.media.value, None)
  file_name = getattr(media_obj, 'file_name', '') or ''
  file_size_raw = getattr(media_obj, 'file_size', 0) or 0
  size_str = get_size(file_size_raw) if file_size_raw else ""

  # Prefer uppercase file extension (e.g. PDF, MKV), falling back to MIME subtype or media kind
  ext = os.path.splitext(file_name)[1].lstrip('.').upper() if file_name else ""
  mime = getattr(media_obj, 'mime_type', '') or ''
  type_label = ext or (mime.split('/')[-1].upper() if '/' in mime else msg.media.value.capitalize())

  duration_str = _format_duration(getattr(media_obj, 'duration', None))
  width = getattr(media_obj, 'width', None)
  height = getattr(media_obj, 'height', None)
  dimensions = f"{width}×{height}" if (width and height and (msg.video or msg.photo or msg.animation)) else ""

  date_str = ""
  if getattr(msg, 'date', None):
    local_dt = msg.date.astimezone()
    date_str = local_dt.strftime("%d %b %Y, %I:%M %p %Z").strip()

  chat = getattr(msg, 'chat', None)
  source_name = ""
  if chat:
    source_name = chat.title or chat.first_name or (f"@{chat.username}" if chat.username else "Unknown")

  try:
    msg_link = msg.link or ""
  except Exception:
    # Private/Saved Messages without from_user can fail inside Message.link; degrade gracefully
    msg_link = ""

  return {
    "filename": file_name,
    "size": size_str,
    "type": type_label,
    "duration": duration_str,
    "dimensions": dimensions,
    "date": date_str,
    "source": source_name,
    "link": msg_link,
    "msg_id": str(msg.id),
  }


def _build_metadata_caption(msg, original_html):
  """Build a compact HTML metadata block for blind dumps while respecting Telegram's 1024-char limit."""
  meta = _extract_media_meta(msg)
  lines = []

  if meta["filename"]:
    lines.append(f"📄 <b>File:</b> <code>{html.escape(meta['filename'])}</code>")

  info_parts = [p for p in (meta["size"], meta["type"], meta["duration"], meta["dimensions"]) if p]
  if info_parts:
    lines.append(f"📦 <b>Info:</b> {' • '.join(html.escape(p) for p in info_parts)}")

  if meta["date"]:
    lines.append(f"🕒 <b>Posted:</b> {html.escape(meta['date'])}")

  if meta["source"]:
    escaped_source = html.escape(meta["source"])
    if meta["link"]:
      lines.append(f"📢 <b>Source:</b> <a href=\"{html.escape(meta['link'], quote=True)}\">{escaped_source}</a> (#{meta['msg_id']})")
    else:
      lines.append(f"📢 <b>Source:</b> {escaped_source} (#{meta['msg_id']})")
  elif meta["link"]:
    lines.append(f"🔗 <b>Source:</b> <a href=\"{html.escape(meta['link'], quote=True)}\">Original Post (#{meta['msg_id']})</a>")

  meta_block = "\n".join(lines)
  if not meta_block:
    return original_html or None

  if not original_html:
    return meta_block[:1024]

  combined = f"{original_html}\n\n{meta_block}"
  if len(combined) <= 1024:
    return combined

  # Strip HTML tags before trimming long original captions so we never slice inside an open tag
  plain_orig = html.unescape(re.sub(r"<[^>]+>", "", original_html)).strip()
  available = 1024 - len(meta_block) - 5
  if available > 20:
    return f"{html.escape(plain_orig[:available])}...\n\n{meta_block}"
  return meta_block[:1024]


def custom_caption(msg, caption, metadata_caption=True):
  # Skip stickers because Telegram rejects captions on sticker messages
  if msg.media and (msg.video or msg.document or msg.audio or msg.photo or msg.voice or msg.animation):
    media_obj = getattr(msg, msg.media.value, None)
    if media_obj:
      fcaption = msg.caption.html if getattr(msg, 'caption', None) else ''
      if caption:
        meta = _extract_media_meta(msg)
        formatted = caption.format(
          filename=html.escape(meta["filename"]),
          size=html.escape(meta["size"]),
          type=html.escape(meta["type"]),
          duration=html.escape(meta["duration"]),
          date=html.escape(meta["date"]),
          source=html.escape(meta["source"]),
          link=html.escape(meta["link"], quote=True),
          msg_id=meta["msg_id"],
          caption=fcaption,
        )
        return formatted[:1024]
      if metadata_caption:
        return _build_metadata_caption(msg, fcaption)
      return fcaption or None
  return None

def get_size(size):
  units = ["Bytes", "KB", "MB", "GB", "TB", "PB", "EB"]
  size = float(size)
  i = 0
  while size >= 1024.0 and i < len(units):
     i += 1
     size /= 1024.0
  return "%.2f %s" % (size, units[i]) 

def media(msg):
  if msg.media:
     media = getattr(msg, msg.media.value, None)
     if media:
        return getattr(media, 'file_id', None)
  return None 

def TimeFormatter(milliseconds: int) -> str:
    seconds, milliseconds = divmod(int(milliseconds), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if seconds:
        parts.append(f"{seconds}s")
    if not parts and milliseconds:
        parts.append(f"{milliseconds}ms")
    return " ".join(parts)

def retry_btn(id):
    return InlineKeyboardMarkup([[InlineKeyboardButton('♻️ RETRY ♻️', f"start_public_{id}")]])

@Client.on_callback_query(filters.regex(r'^terminate_frwd$'))
async def terminate_frwding(bot, m):
    user_id = m.from_user.id 
    temp.lock[user_id] = False
    temp.CANCEL[user_id] = True 
    await m.answer("Forwarding cancelled !", show_alert=True)
          
@Client.on_callback_query(filters.regex(r'^fwrdstatus'))
async def status_msg(bot, msg):
    _, status, est_time, percentage, frwd_id = msg.data.split("#")
    sts = STS(frwd_id)
    if not sts.verify():
       fetched = forwarded = remaining = 0
    else:
       fetched, forwarded = sts.get('fetched'), sts.get('total_files')
       remaining = max(0, int(sts.get('total')) - int(fetched))
    return await msg.answer(PROGRESS.format(percentage, fetched, forwarded, remaining, status, est_time), show_alert=True)
                  
@Client.on_callback_query(filters.regex(r'^close_btn$'))
async def close(bot, update):
    await update.answer()
    await update.message.delete()
