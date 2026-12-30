def format_size(bytes_val, precision: int = 2) -> str:
    """Formats a byte count into a human-readable 1024-based size string."""
    if not bytes_val:
        return "0 B"
    try:
        size = float(bytes_val)
    except (TypeError, ValueError):
        return "0 B"
    if size <= 0:
        return "0 B"

    units = ("B", "KB", "MB", "GB", "TB")
    for unit in units[:-1]:
        if size < 1024:
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.{precision}f} {unit}"
        size /= 1024
    return f"{size:.{precision}f} {units[-1]}"


def format_chat_title(chat, fallback: str = "Unknown Chat") -> str:
    """Returns a display title for a Telegram chat or entity object."""
    if chat is None:
        return fallback

    title = getattr(chat, "title", None)
    if title:
        return str(title)

    first_name = getattr(chat, "first_name", None)
    last_name = getattr(chat, "last_name", None)
    if first_name:
        if last_name:
            return f"{first_name} {last_name}".strip()
        return str(first_name)
    if last_name:
        return str(last_name)

    username = getattr(chat, "username", None)
    if username:
        return str(username)

    return fallback


def format_entity_label(entity) -> str:
    """Returns a short human-readable label (Bot/User/Group/Channel/Chat)."""
    if entity is None:
        return "Chat"

    cls_name = type(entity).__name__
    if cls_name == "User" or hasattr(entity, "bot"):
        return "Bot" if getattr(entity, "bot", False) else "User"
    if cls_name == "Channel" or hasattr(entity, "broadcast") or hasattr(entity, "megagroup"):
        if getattr(entity, "broadcast", False):
            return "Channel"
        return "Group"
    if cls_name == "Chat":
        return "Group"

    try:
        from telethon.tl.types import Channel, Chat, User

        if isinstance(entity, User):
            return "Bot" if getattr(entity, "bot", False) else "User"
        if isinstance(entity, Channel):
            return "Channel" if getattr(entity, "broadcast", False) else "Group"
        if isinstance(entity, Chat):
            return "Group"
    except Exception:
        pass

    return "Chat"
