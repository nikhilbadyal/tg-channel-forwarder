import asyncio
import logging
import logging.config
from pathlib import Path
from app.database import db
from app.config import Config
from pyrogram import Client, __version__
from pyrogram.raw.all import layer
from pyrogram.enums import ParseMode
from pyrogram.errors import FloodWait
from pyrogram.types import BotCommand

# Load logging configuration relative to this package so it works from any working directory
logging.config.fileConfig(Path(__file__).resolve().parent / 'logging.conf')
logging.getLogger().setLevel(logging.INFO)
logging.getLogger("pyrogram").setLevel(logging.ERROR)

class Bot(Client): 
    def __init__(self):
        # Ensure parent directory exists when BOT_SESSION points to a mounted volume subdirectory
        session_parent = Path(Config.BOT_SESSION).parent
        if str(session_parent) not in ("", "."):
            session_parent.mkdir(parents=True, exist_ok=True)
        super().__init__(
            Config.BOT_SESSION,
            api_hash=Config.API_HASH,
            api_id=Config.API_ID,
            plugins={
                "root": "app.plugins"
            },
            workers=50,
            bot_token=Config.BOT_TOKEN
        )
        self.log = logging

    async def start(self):
        await super().start()
        me = await self.get_me()
        logging.info(f"{me.first_name} with for pyrogram v{__version__} (Layer {layer}) started on @{me.username}.")
        self.id = me.id
        self.username = me.username
        self.first_name = me.first_name
        self.set_parse_mode(ParseMode.DEFAULT)
        # Register Telegram's "/" command menu so users get autocomplete without memorizing commands
        try:
            await self.set_bot_commands([
                BotCommand("start", "Open main menu & quick start"),
                BotCommand("forward", "Start forwarding messages"),
                BotCommand("settings", "Configure channels, bots & captions"),
                BotCommand("unequify", "Delete duplicate files in a chat"),
                BotCommand("reset", "Reset your filter & caption settings"),
                BotCommand("cancel", "Cancel the current setup step"),
            ])
        except Exception as e:
            logging.warning(f"Could not set bot commands menu: {e}")

        text = "<b>🔄 Bot restarted and is ready!</b>"
        logging.info("Bot restarted and is ready.")

        if not Config.DATABASE_URI:
            logging.error("DATABASE environment variable is empty. Set it in .env before starting.")
            return

        # Auto-register main bot credentials for owner(s) in DB if no worker bot/session is configured yet
        for owner_id in Config.BOT_OWNER_ID:
            if not await db.is_bot_exist(owner_id):
                bot_details = {
                    'id': me.id,
                    'is_bot': True,
                    'user_id': owner_id,
                    'name': me.first_name,
                    'token': Config.BOT_TOKEN,
                    'username': me.username
                }
                await db.add_bot(bot_details)
                logging.info(f"Auto-registered main bot token for owner ID {owner_id}")

        try:
            checkpoints = await db.get_all_checkpoints()
            if checkpoints:
                # Import lazily after Bot initialization so plugin handlers and client state are ready
                from app.plugins.regix import resume_checkpoint
                for cp in checkpoints:
                    asyncio.create_task(resume_checkpoint(self, cp))
                logging.info(f"Scheduled auto-resume for {len(checkpoints)} interrupted forwarding job(s).")
        except Exception as e:
            logging.error(f"Failed to check/resume saved forwarding checkpoints: {e}")

    async def stop(self, *args):
        msg = f"@{self.username} stopped. Bye."
        await super().stop()
        logging.info(msg)
