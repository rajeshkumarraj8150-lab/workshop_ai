# Events API

Flask API backed by Supabase. Render configuration is in the repository's
`render.yaml` and uses this directory as the service root.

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
