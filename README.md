# tg-channel-forwarder

Copy or forward messages, PDFs, videos, and files from any Telegram channel to your own channel — automatically adding file metadata (file name, size, post time, and link to the original message).

---

## What You Need Before Starting

1. **Docker Desktop** installed and running on your computer ([Download Docker Desktop](https://www.docker.com/products/docker-desktop/) — or **OrbStack** on Mac).
2. A **Telegram account**.

No Python or database setup required — Docker runs everything for you.

---

## Setup in 3 Easy Steps

### Step 1: Download This Project

- **Option A (Git):**
  ```bash
  git clone https://github.com/nikhilbadyal/tg-channel-forwarder.git
  cd tg-channel-forwarder
  ```
- **Option B (No Git):** Click **Code → Download ZIP** on GitHub, unzip the folder, and open a Terminal / Command Prompt inside that folder.

---

### Step 2: Get Your 4 Telegram Keys & Create `.env`

1. Make a copy of `.env.sample` and name it **`.env`**:
   - **Mac / Linux:** `cp .env.sample .env`
   - **Windows (CMD):** `copy .env.sample .env`
   - *(Or simply duplicate `.env.sample` in Finder/Explorer and rename it to `.env`.)*

2. Open **`.env`** in any text editor (Notepad, TextEdit, VS Code) and fill in these 4 values:

   | Variable | Where to get it |
   | --- | --- |
   | `BOT_TOKEN` | Open [@BotFather](https://t.me/BotFather) on Telegram → send `/newbot` → follow prompts → copy the token |
   | `API_ID` | Go to [my.telegram.org](https://my.telegram.org) → log in → click **API development tools** → copy `App api_id` |
   | `API_HASH` | On the same **API development tools** page → copy `App api_hash` |
   | `BOT_OWNER_ID` | Open [@userinfobot](https://t.me/userinfobot) on Telegram → send `/start` → copy your numeric `Id` |

   > Leave `DATABASE=mongodb://mongo:27017` as-is — Docker sets up the local database automatically.

---

### Step 3: Start the Bot

Make sure **Docker Desktop** (or OrbStack) is open, then run:

```bash
docker compose up -d
```

That's it! Wait ~1 minute on the first run while it builds, then your bot is live.

---

## How to Use It on Telegram

1. Open your new bot on Telegram and tap **Start** (`/start`).
2. Add your bot as an **Admin** in your **destination channel** (where files should be sent).
3. In the bot, tap **⚙️ Settings → 🏷 Channels → ✚ Add Channel ✚**, and forward any message from your destination channel (or send its `@username` / link).
4. Tap **🚀 Forward Messages** (or send `/forward`):
   - Paste the **last message link** of the channel you want to copy from (e.g. `https://t.me/channel_name/500`).
   - Tap **`0 (From Start)`** (or type a message number to resume from).
   - Tap **✅ Start Forwarding**.

### Helpful Tips
- **Source channel has forwarding disabled?** Keep **Settings → 🔎 Filters → Forward tag** set to **❌** (the default) and paste the **link** of the last message in `/forward`.
- **Source is a private channel where your bot isn't admin?** Add a Userbot session in **Settings → 🤖 Bots → Add User bot**.
- **Auto Metadata Captions:** Enabled by default — every file automatically gets its file name, size/type, original post time, and link to the source post. Toggle or customize it under **Settings → 🖋️ Caption**.
- **Auto-Resume Checkpoints:** Active forwarding progress is saved in MongoDB, so if the bot restarts mid-job it automatically resumes from the last processed message ID.

---

## Managing the Bot

```bash
docker compose logs -f bot      # Watch live logs
docker compose down             # Stop the bot
docker compose up --build -d    # Rebuild & start after updating code
```

---

## Bot Commands

| Command | What it does |
| --- | --- |
| `/start` | Open welcome menu & quick start |
| `/forward` | Start forwarding messages |
| `/settings` | Set channels, bots, captions, metadata & filters |
| `/unequify` | Delete duplicate files in a channel (Userbot required) |
| `/reset` | Reset your filters and caption settings |
| `/cancel` | Cancel the current setup step |

*Owner-only (`BOT_OWNER_ID`): `/broadcast` (reply to a message), `/restart`, `/resetall`.*

---

## Project Structure

```text
├── README.md            # Setup & usage guide
├── .env.sample          # Template for your .env config
├── docker-compose.yml   # Runs the bot + local MongoDB together
├── Dockerfile           # Container image definition
├── requirements.txt     # Python dependencies
└── app/                 # Bot source code & plugins
```

## License

Licensed under the [MIT License](LICENSE).
