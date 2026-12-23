# Admin login – design

**Why:** Guests should browse event photos freely but change nothing. One admin manages the site.

**Visitors** see only the home page: pick an event, view, enlarge and download photos, and see
their quality labels and scores (added 2026-12-23). No upload, delete or statistics. All photos are shown, not only the good ones.

**Admin** clicks "Yönetici girişi" (top right), enters the password on a separate page and gets the
existing Panel, Yükle, Galeri and İstatistik pages, with "Çıkış" at the top right.

**Rules**
- One admin, password only, no registration. The password is `QEVER_ADMIN_PASSWORD` in `backend/.env`
  (git-ignored). Without it, login is off.
- The backend enforces access: create/delete event, upload/delete photo and statistics need a token.
- Sessions last 8 hours and live in memory; a backend restart or a page refresh requires a new login.
- 5 wrong passwords block login for 60 seconds, for everyone: all logins reach the backend from the
  Streamlit server, so it cannot tell visitors apart.

**Approaches:** (1) backend token + password – chosen; (2) password only in the frontend – rejected,
the API stays open; (3) user accounts or Google login – too large for a single admin.

**Not included:** multiple admins, "remember me".
