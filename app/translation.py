class Translation(object):
    # Plain, scannable onboarding text so first-time users know the exact 3 steps immediately
    START_TXT = """<b>Hello {}!</b>

I can copy or forward messages and media from one Telegram channel/group to another — with custom captions, buttons, and filters.

<b>Quick Start:</b>
1. Open <b>⚙️ Settings → Channels</b> and add your destination channel.
2. Make me an <b>admin</b> in your destination channel.
3. Send <b>/forward</b> and paste the source channel's last post link."""

    HELP_TXT = """<b><u>📚 Commands &amp; Features</u></b>

<b>Commands:</b>
• /start — Show welcome menu
• /forward (or /fwd) — Start forwarding messages
• /settings — Configure target channels, bots, captions &amp; filters
• /unequify — Remove duplicate files from a channel (Userbot only)
• /reset — Reset your filters &amp; caption settings
• /cancel — Cancel the current setup step

<b>Features:</b>
• Copy from public channels without admin access in the source
• Forward from private channels or Saved Messages using a Userbot
• Works even when forwarding is restricted in the source (keep <b>Forward tag</b> OFF)
• Custom captions, inline buttons, media-type filters, size limits, and keyword/extension filters"""

    HOW_USE_TXT = """<b><u>🚀 How to Use (3 Simple Steps)</u></b>

<b>Step 1 — Add a Target Channel</b>
• Add this bot (or your userbot) as an <b>admin</b> in your destination channel.
• Open <b>/settings → Channels → Add Channel</b> and forward any message from it (or send its @username/link).

<b>Step 2 — (Optional) Private Sources &amp; Saved Messages</b>
• For public channels, the default bot works out of the box.
• For private channels where the bot isn't an admin, or for Saved Messages, add a <b>Userbot session</b> under <b>/settings → Bots</b>.

<b>Step 3 — Start Forwarding</b>
• Send <b>/forward</b>, paste the <b>last post link</b> (or forward the last message) from your source channel, choose where to start (<code>0</code> = from the beginning), and confirm."""

    ABOUT_TXT = """<b><u>🤖 Bot Details</u></b>

• <b>Name:</b> {my_name}
• <b>Language:</b> Python <code>{python_version}</code>
• <b>Library:</b> Pyrogram <code>{pyrogram_version}</code>
• <b>Database:</b> MongoDB <code>{mongodb_version}</code>"""

    STATUS_TXT = """<b><u>📊 Bot Status</u></b>

• <b>Users:</b> <code>{}</code>
• <b>Configured Bots:</b> <code>{}</code>
• <b>Active Forwardings:</b> <code>{}</code>
• <b>Saved Channels:</b> <code>{}</code>"""

    FROM_MSG = """<b><u>Step 1: Set Source Chat</u></b>

Send one of the following from the chat you want to copy <b>from</b>:
• <b>Last post link</b> (e.g. <code>https://t.me/channel/100</code> or <code>https://t.me/c/123456/100</code>) — <i>recommended, also works if forwarding is disabled</i>
• <b>Forward the last message</b> from the source channel
• Type <code>saved</code> to copy from your Saved Messages <i>(Userbot only)</i>

Send /cancel to abort."""

    TO_MSG = """<b><u>Choose Target Channel</u></b>

Select the destination channel where messages will be sent:

Send /cancel to abort."""

    SAVED_MSG_MODE = """<b><u>Select Saved Messages Mode</u></b>

1. <code>batch</code> — Forward a set number of existing messages (or all).
2. <code>live</code> — Forward existing messages and keep listening for new ones.

Reply with <code>batch</code> or <code>live</code> (or /cancel)."""

    SAVED_MSG_LIMIT = """<b><u>How Many Messages?</u></b>

Enter a number (e.g. <code>100</code>) or type <code>all</code> to forward everything.

Send /cancel to abort."""

    SKIP_MSG = """<b><u>Step 2: Starting Point</u></b>

Tap <b>0 (From Start)</b> to copy everything from the beginning, or send a message ID number to skip earlier posts (e.g. <code>500</code>).

Send /cancel to abort."""

    CANCEL = "<b>Cancelled.</b>"
    BOT_DETAILS = "<b><u>📄 Bot Details</u></b>\n\n• <b>Name:</b> <code>{}</code>\n• <b>ID:</b> <code>{}</code>\n• <b>Username:</b> @{}"
    USER_DETAILS = "<b><u>📄 Userbot Details</u></b>\n\n• <b>Name:</b> <code>{}</code>\n• <b>ID:</b> <code>{}</code>\n• <b>Username:</b> @{}"

    TEXT = """<b><u>Forwarding Status</u></b>

• <b>Fetched:</b> <code>{}</code>
• <b>Forwarded:</b> <code>{}</code>
• <b>Duplicates:</b> <code>{}</code>
• <b>Filtered:</b> <code>{}</code>
• <b>Skipped/Empty:</b> <code>{}</code>
• <b>Start ID:</b> <code>{}</code>
• <b>State:</b> <code>{}</code>
• <b>Progress:</b> <code>{}%</code>
• <b>ETA:</b> <code>{}</code>

<code>{}</code>"""

    DUPLICATE_TEXT = """<b><u>Unequify Status</u></b>

• <b>Scanned Files:</b> <code>{}</code>
• <b>Duplicates Deleted:</b> <code>{}</code>
• <b>State:</b> <code>{}</code>"""

    DOUBLE_CHECK = """<b><u>Confirm Forwarding</u></b>

• <b>Using:</b> [{botname}](https://t.me/{botuname})
• <b>From:</b> <code>{from_chat}</code>
• <b>To:</b> <code>{to_chat}</code>
• <b>Start from ID:</b> <code>{skip}</code>

<i>Make sure [{botname}](https://t.me/{botuname}) is an admin in <b>{to_chat}</b>.</i>"""
