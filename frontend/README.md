# EventLens – Frontend

The user interface in Python (Streamlit). It uses the API in `../API.md`.

Setup and run commands are in `../README.md`. The backend must be running first.
Then open http://localhost:8501.

Visitors see the photos with their quality labels and can download them, one by one or all as a ZIP. The other pages open after "Yönetici girişi" (top right); the password
is set in the backend, see `../backend/README.md`.

| File | Purpose |
|---|---|
| `app.py` | Pages, dialogs and charts |
| `api_client.py` | One function per backend endpoint |
| `.streamlit/config.toml` | Colours and upload limit |
| `tests/` | `python -m pytest` (no backend needed) |

Set `QEVER_API_URL` if the backend runs at another address.
