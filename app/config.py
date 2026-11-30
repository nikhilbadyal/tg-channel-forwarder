# Import decouple to allow reading configuration from both shell environment variables and .env file
from decouple import config 

class Config:
    # Empty defaults prevent falling back to upstream placeholder credentials when env vars are missing
    API_ID = config("API_ID", default="")
    API_HASH = config("API_HASH", default="")
    BOT_TOKEN = config("BOT_TOKEN", default="")
    BOT_SESSION = config("BOT_SESSION", default="bot")
    # Local MongoDB container URI used by Docker Compose
    DATABASE_URI = config("DATABASE", default="mongodb://localhost:27017")
    DATABASE_NAME = config("DATABASE_NAME", default="forward-bot")
    # Guard against empty strings so an unset BOT_OWNER_ID yields no admins rather than crashing or granting access to a hardcoded ID
    BOT_OWNER_ID = [int(id) for id in config("BOT_OWNER_ID", default="").split() if id.strip()]


class temp(object): 
    lock = {}
    CANCEL = {}
    forwardings = 0
    IS_FRWD_CHAT = []
    
