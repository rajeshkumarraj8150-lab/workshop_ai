# Events API

Flask API backed by Supabase. Render configuration is in the repository's
`render.yaml` and uses this directory as the service root.

## Run locally on Windows

The entry point is `Backend/app.py`. From the repository root, install the
declared dependencies and start the server with the repository's virtual
environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r .\Backend\requirements.txt
.\venv\Scripts\python.exe .\Backend\app.py
```

The app loads `Backend/.env` relative to `app.py`, so the same command works
from the repository root. `Backend/.env` must define `SUPABASE_URL` and
`SUPABASE_PUBLISHABLE_KEY`; keep real values out of source control. The server
listens on `http://127.0.0.1:5000` by default. `HOST`, `PORT`, and `FLASK_DEBUG`
can override the local defaults.

Open `http://127.0.0.1:5000/` to check the health response, then
`http://127.0.0.1:5000/api/events` to fetch event rows. The second URL requires
working Supabase credentials, network access, and a readable `events` table.
The repository has no frontend source, so it cannot render an events page here;
a frontend in another folder should fetch the absolute API URL above. CORS
headers are enabled for browser requests.

## Deploy to Render

1. Push this repository to GitHub, GitLab, or Bitbucket.
2. In Render, create a Blueprint instance from that repository so it reads
   `render.yaml`.
3. Provide `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` when prompted. These
   values come from your Supabase project settings. Keep them in Render's
   environment settings; do not commit `.env`.
4. Deploy. Render installs `requirements.txt` and starts the app with Gunicorn.

The health check is `GET /`. For a manual Web Service setup, set **Root
Directory** to `Backend`, **Build Command** to `pip install -r requirements.txt`,
and **Start Command** to `gunicorn --bind 0.0.0.0:$PORT app:app`. Add the same
two Supabase environment variables in the Render dashboard.

## API routes

- `GET /api/events`
- `GET /api/events/<id>`
- `POST /api/registrations`
- `GET /api/me/registrations?user_id=<uuid>`
- `GET /api/events/<id>/registrations?organizer_id=<uuid>`

The app currently allows CORS from every origin and does not authenticate
callers. IDs passed in requests are not proof of identity.
