from utils.gallery_template import build_gallery_html


def test_gallery_escapes_html_and_xss_payloads():
    xss = '<script>alert("xss")</script>'
    attr_break = '" onclick="evil()'
    data = [
        {
            "message_id": 7,
            "date": "2026-01-01 12:00:00",
            "caption": f"line1 {xss}\nline2",
            "filename": f"pic_{attr_break}.jpg",
            "file_size": 2048,
            "media_type": "photo",
            "topic_name": f"topic {xss}",
        }
    ]

    html_out = build_gallery_html(f"Title {xss}", data, chat_id=-100987654321)

    assert "<script>alert(" not in html_out
    assert '&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;' in html_out
    assert 'onclick="evil()"' not in html_out
    assert "&quot; onclick=&quot;evil()" in html_out
    assert "line2" in html_out
    assert "<br>" in html_out


def test_gallery_tme_link_with_and_without_numeric_chat_id():
    data = [
        {
            "message_id": 42,
            "date": "2026-01-01 12:00:00",
            "caption": "hello",
            "filename": "photo.jpg",
            "file_size": 1024,
            "media_type": "photo",
            "topic_name": "",
        }
    ]

    without_id = build_gallery_html("My Channel Name", data)
    assert "https://t.me/c/" not in without_id

    with_prefixed_id = build_gallery_html("My Channel Name", data, chat_id=-1001234567890)
    assert "https://t.me/c/1234567890/42" in with_prefixed_id

    with_positive_id = build_gallery_html("My Channel Name", data, chat_id=1234567890)
    assert "https://t.me/c/1234567890/42" in with_positive_id
