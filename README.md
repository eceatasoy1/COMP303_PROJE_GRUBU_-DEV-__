# EventLens

A smart event and photo analysis system. Upload the photos of an event, and EventLens
scores the quality of each one and explains the score.

## Team

| Name | Part | Files |
|---|---|---|
| Ece Atasoy | Frontend | `frontend/` |
| Umut Refik Korkmaz | Backend | `backend/app/` |
| Ömer Asaf Ağacık | Database | `backend/app/db.py`, `backend/app/models.py` |
| Yağız Dora Çiçek| Testing | `backend/tests/`, `frontend/tests/` |

## Features

- **Visitors** can view photos, see quality scores with reasons, and download photos one by one or as a ZIP.
- **The admin** can create and delete events, upload and delete photos, and see statistics.
- **Photo analysis** measures sharpness, exposure and faces, and uses the CLIP model.

## Technologies

Python, Streamlit, FastAPI, SQLAlchemy, SQLite, Pandas, OpenCV, CLIP, pytest

## Running

Tested with Python 3.13. On Windows, use `python` and `.venv\Scripts\` instead of
`python3` and `.venv/bin/`.

**1. Backend**

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Create a file named `.env` in the `backend` folder and choose an admin password:

```
QEVER_ADMIN_PASSWORD=your-password
```

Start the backend:

```bash
.venv/bin/uvicorn app.main:app --port 8000
```

**2. Frontend** (in a second terminal, from the project folder)

```bash
cd frontend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Then open http://localhost:8501.

The first photo analysis downloads the CLIP model (about 350 MB), so it needs an
internet connection and takes longer.

## Tests

Run this command in the `backend` folder and again in the `frontend` folder:

```bash
.venv/bin/python -m pytest
```

## More information

- [API contract](API.md)
- [Backend details](backend/README.md)
- [Frontend details](frontend/README.md)
