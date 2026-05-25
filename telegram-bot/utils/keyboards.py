from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import CATEGORIES, SUBJECTS, FILES_PER_PAGE


def main_menu_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    items = list(CATEGORIES.items())
    for i in range(0, len(items), 2):
        row = [InlineKeyboardButton(items[i][1], callback_data=f"cat:{items[i][0]}")]
        if i + 1 < len(items):
            row.append(InlineKeyboardButton(items[i + 1][1], callback_data=f"cat:{items[i + 1][0]}"))
        buttons.append(row)
    buttons.append([
        InlineKeyboardButton("🔍 Search", callback_data="search"),
        InlineKeyboardButton("📊 Stats", callback_data="stats"),
    ])
    buttons.append([InlineKeyboardButton("ℹ️ About", callback_data="about")])
    return InlineKeyboardMarkup(buttons)


def subject_keyboard(category: str) -> InlineKeyboardMarkup:
    buttons = []
    items = list(SUBJECTS.items())
    for i in range(0, len(items), 2):
        row = [InlineKeyboardButton(items[i][1], callback_data=f"subj:{category}:{items[i][0]}")]
        if i + 1 < len(items):
            row.append(InlineKeyboardButton(items[i + 1][1], callback_data=f"subj:{category}:{items[i + 1][0]}"))
        buttons.append(row)
    buttons.append([InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


def files_keyboard(
    files: list[dict],
    category: str,
    subject: str,
    page: int,
    total: int,
) -> InlineKeyboardMarkup:
    buttons = []
    for f in files:
        name = f.get("name", "Unknown")
        ftype = f.get("file_type", "doc")
        icon = _file_icon(ftype)
        label = f"{icon} {name[:35]}{'...' if len(name) > 35 else ''}"
        buttons.append([InlineKeyboardButton(label, callback_data=f"dl:{f['id']}")])

    nav_row = []
    per_page = FILES_PER_PAGE
    total_pages = (total + per_page - 1) // per_page
    if page > 0:
        nav_row.append(InlineKeyboardButton("◀️ Prev", callback_data=f"page:{category}:{subject}:{page - 1}"))
    if total_pages > 1:
        nav_row.append(InlineKeyboardButton(f"📄 {page + 1}/{total_pages}", callback_data="noop"))
    if (page + 1) * per_page < total:
        nav_row.append(InlineKeyboardButton("Next ▶️", callback_data=f"page:{category}:{subject}:{page + 1}"))
    if nav_row:
        buttons.append(nav_row)

    buttons.append([InlineKeyboardButton("🔙 Back", callback_data=f"cat:{category}")])
    return InlineKeyboardMarkup(buttons)


def admin_panel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📤 Upload Material", callback_data="admin:upload"),
            InlineKeyboardButton("🗑️ Remove Material", callback_data="admin:remove"),
        ],
        [
            InlineKeyboardButton("📢 Broadcast", callback_data="admin:broadcast"),
            InlineKeyboardButton("📊 Full Stats", callback_data="admin:stats"),
        ],
        [
            InlineKeyboardButton("💾 Backup Now", callback_data="admin:backup"),
            InlineKeyboardButton("📋 All Files", callback_data="admin:listfiles"),
        ],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu")],
    ])


def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="cancel")]])


def confirm_keyboard(action: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Confirm", callback_data=f"confirm:{action}"),
            InlineKeyboardButton("❌ Cancel", callback_data="cancel"),
        ]
    ])


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]])


def upload_category_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    items = list(CATEGORIES.items())
    for i in range(0, len(items), 2):
        row = [InlineKeyboardButton(items[i][1], callback_data=f"upcat:{items[i][0]}")]
        if i + 1 < len(items):
            row.append(InlineKeyboardButton(items[i + 1][1], callback_data=f"upcat:{items[i + 1][0]}"))
        buttons.append(row)
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    return InlineKeyboardMarkup(buttons)


def upload_subject_keyboard(category: str) -> InlineKeyboardMarkup:
    buttons = []
    items = list(SUBJECTS.items())
    for i in range(0, len(items), 2):
        row = [InlineKeyboardButton(items[i][1], callback_data=f"upsubj:{category}:{items[i][0]}")]
        if i + 1 < len(items):
            row.append(InlineKeyboardButton(items[i + 1][1], callback_data=f"upsubj:{category}:{items[i + 1][0]}"))
        buttons.append(row)
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    return InlineKeyboardMarkup(buttons)


def force_sub_keyboard(channel: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{channel.lstrip('@')}")],
        [InlineKeyboardButton("✅ I've Joined", callback_data="check_sub")],
    ])


def _file_icon(file_type: str) -> str:
    icons = {
        "pdf": "📄",
        "zip": "🗜️",
        "photo": "🖼️",
        "video": "🎥",
        "document": "📎",
        "audio": "🎵",
    }
    return icons.get(file_type, "📎")
