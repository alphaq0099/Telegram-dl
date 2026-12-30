import string

from hypothesis import given
from hypothesis import strategies as st

from utils.parser import parse_chat_identifier, parse_telegram_link

VALID_USERNAMES = st.text(
    alphabet=string.ascii_letters + string.digits + "_",
    min_size=1,
    max_size=32,
)
POSITIVE_IDS = st.integers(min_value=1, max_value=10**12)


def test_parse_private_message_link():
    assert parse_telegram_link("https://t.me/c/123456789/456") == (
        -100123456789,
        456,
        None,
    )


def test_parse_public_message_link():
    assert parse_telegram_link("https://t.me/channel_name/456") == (
        "channel_name",
        456,
        None,
    )


def test_parse_public_topic_link():
    assert parse_telegram_link("https://t.me/channel_name/7844/11632") == (
        "channel_name",
        11632,
        7844,
    )


def test_parse_private_topic_link():
    assert parse_telegram_link("https://t.me/c/123456789/7844/11632") == (
        -100123456789,
        11632,
        7844,
    )


def test_parse_telegram_me_without_scheme():
    assert parse_telegram_link("telegram.me/my_chan/99") == ("my_chan", 99, None)


def test_parse_invalid_link_returns_nones():
    assert parse_telegram_link("not a link") == (None, None, None)
    assert parse_telegram_link("https://example.com/123") == (None, None, None)


def test_parse_chat_identifier_variants():
    assert parse_chat_identifier(-100123456789) == -100123456789
    assert parse_chat_identifier("  -100123456789  ") == -100123456789
    assert parse_chat_identifier("12345") == 12345
    assert parse_chat_identifier("@some_channel") == "some_channel"
    assert parse_chat_identifier("some_channel") == "some_channel"
    assert parse_chat_identifier("https://t.me/c/123456789/42") == -100123456789
    assert parse_chat_identifier("https://t.me/c/123456789") == -100123456789
    assert parse_chat_identifier("https://t.me/public_chan/") == "public_chan"
    assert parse_chat_identifier("https://t.me/public_chan/55") == "public_chan"


@given(chat_id=POSITIVE_IDS, msg_id=POSITIVE_IDS)
def test_property_private_link_roundtrip(chat_id, msg_id):
    link = f"https://t.me/c/{chat_id}/{msg_id}"
    assert parse_telegram_link(link) == (int(f"-100{chat_id}"), msg_id, None)


@given(chat_id=POSITIVE_IDS, topic_id=POSITIVE_IDS, msg_id=POSITIVE_IDS)
def test_property_private_topic_link_roundtrip(chat_id, topic_id, msg_id):
    link = f"https://t.me/c/{chat_id}/{topic_id}/{msg_id}"
    assert parse_telegram_link(link) == (int(f"-100{chat_id}"), msg_id, topic_id)


@given(username=VALID_USERNAMES, msg_id=POSITIVE_IDS)
def test_property_public_link_roundtrip(username, msg_id):
    # Purely numeric usernames are coerced to int by parse_telegram_link
    link = f"https://t.me/{username}/{msg_id}"
    parsed_chat, parsed_msg, parsed_topic = parse_telegram_link(link)
    expected_chat = int(username) if username.isdigit() else username
    assert (parsed_chat, parsed_msg, parsed_topic) == (expected_chat, msg_id, None)


@given(value=st.integers(min_value=-10**15, max_value=10**15))
def test_property_parse_chat_identifier_int_identity(value):
    assert parse_chat_identifier(value) == value
    assert parse_chat_identifier(str(value)) == value


@given(username=VALID_USERNAMES)
def test_property_parse_chat_identifier_strips_at(username):
    assert parse_chat_identifier(f"@{username}") == username
