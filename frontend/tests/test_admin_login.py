"""What visitors and the admin see. The backend is replaced by simple functions."""
import pytest
from streamlit.testing.v1 import AppTest

import api_client as api

EVENT = {"id": 1, "name": "Düğün", "date": "2026-11-02", "location": "İstanbul", "guest_count": 5}
PHOTO = {"id": 7, "event_id": 1, "filename": "a.jpg", "url": "/a", "thumbnail_url": "/t",
         "uploaded_at": "2026-11-02T20:00:00", "status": "done", "quality_class": "good",
         "quality_score": 88.0, "quality_reasons": ["sharp", "well_lit"], "sharpness": 1.0, "brightness": 0.5, "faces": 0, "width": 8, "height": 6}
STATS = {"photo_count": 1, "video_count": 0, "guest_count": 5, "avg_quality": 88.0}


@pytest.fixture
def app(monkeypatch):
    sessions = set()

    def login(password):
        if password != "right":
            raise api.ApiError("Şifre yanlış")
        sessions.add("token")
        return "token"

    def no_image(url):
        raise api.ApiError("no image")

    def get_stats(event_id, token):
        assert token in sessions
        return STATS

    fakes = {"is_online": lambda: True, "get_events": lambda: [EVENT],
             "get_photos": lambda *a: [PHOTO], "get_image": no_image, "get_stats": get_stats,
             "login": login, "logout": sessions.discard, "is_admin": sessions.__contains__}
    for name, fake in fakes.items():
        monkeypatch.setattr(api, name, fake)
    at = AppTest.from_file("../app.py", default_timeout=20).run()
    at.sessions = sessions
    return at


def labels(at):
    return [b.label for b in at.button]


def click(at, label):
    next(b for b in at.button if b.label == label).click()
    return at.run()


def log_in(at, password="right"):
    click(at, "Yönetici girişi")
    at.text_input[0].input(password)
    return click(at, "Giriş yap")


def assert_visitor_view(at):
    assert not at.exception
    assert labels(at) == ["Yönetici girişi", "Büyüt"]
    assert not at.metric
    assert "🟢 İyi · 88" in [m.value for m in at.markdown]
    assert "Net, ışığı iyi" in [c.value for c in at.caption]


def test_visitor_sees_photos_with_quality(app):
    assert_visitor_view(app)


def test_wrong_password_stays_on_login(app):
    log_in(app, "wrong")
    assert [e.value for e in app.error] == ["Şifre yanlış"]
    assert "token" not in app.session_state
    assert_visitor_view(click(app, "Fotoğraflara dön"))


def test_admin_login_and_logout(app):
    log_in(app)
    assert not app.exception
    assert {"Çıkış", "Etkinliği sil", "Fotoğraf yükle", "+ Yeni etkinlik", "Detay"} <= set(labels(app))
    click(app, "Çıkış")
    assert not app.sessions
    assert_visitor_view(app)


def test_expired_session_asks_for_login(app):
    log_in(app)
    app.sessions.clear()
    app.run()
    assert not app.exception
    assert [w.value for w in app.warning] == ["Oturum sona erdi, yeniden giriş yap."]
    assert labels(app) == ["Fotoğraflara dön", "Giriş yap"]


def test_gallery_has_filter_and_sort_but_no_search(app):
    log_in(app)
    app.session_state.page = "Galeri"
    app.run()
    assert not app.exception
    assert [t.value for t in app.title] == ["Galeri"]
    assert "Sıralama" in [s.label for s in app.selectbox]
    assert not app.text_input
    assert "Detay" in labels(app)


def test_visitor_can_download(app):
    assert [d.label for d in app.get("download_button")] == ["Tümünü indir (ZIP)"]
    click(app, "Büyüt")
    assert not app.exception
    assert {d.label for d in app.get("download_button")} == {"Tümünü indir (ZIP)", "İndir"}
    assert not any("None" in m.value for m in app.markdown)
