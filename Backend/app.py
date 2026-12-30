import os
from pathlib import Path

from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client
from dotenv import load_dotenv

# Resolve the local environment file relative to this module so startup works
# whether Python is launched from the repository root or from Backend/.
load_dotenv(Path(__file__).with_name(".env"))

app = Flask(__name__)

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
if not supabase_url or not supabase_key:
    raise RuntimeError("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set.")

supabase: Client = create_client(supabase_url, supabase_key)


@app.after_request
def add_cors_headers(response):
    """Allow browser clients from any origin to call this public API."""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Max-Age"] = "86400"
    return response


@app.route("/api/<path:_path>", methods=["OPTIONS"])
def cors_preflight(_path):
    return ("", 204)


def api_error(message, status):
    return jsonify({"error": message}), status


def response_data(response):
    """Return Supabase response data across SDK response shapes."""
    if isinstance(response, dict):
        return response.get("data")
    return response.data


def response_count(response):
    """Return an optional count across SDK response shapes."""
    if isinstance(response, dict):
        return response.get("count")
    return getattr(response, "count", None)


def database_error(error):
    app.logger.exception("Supabase request failed: %s", error)
    return api_error("Database request failed.", 500)


def database_unavailable(error):
    """Return a JSON error when the Supabase service cannot be reached."""
    app.logger.exception("Supabase service is unavailable: %s", error)
    return api_error("Database service is unavailable.", 503)


@app.get("/")
def index():
    return jsonify({"service": "events-api", "endpoints": [
        "GET /api/events",
        "GET /api/events/<id>",
        "POST /api/registrations",
        "GET /api/me/registrations?user_id=<uuid>",
        "GET /api/events/<id>/registrations?organizer_id=<uuid>",
    ]})


@app.get("/api/events")
def list_events():
    try:
        response = supabase.table("events").select("*").execute()
        return jsonify(response_data(response)), 200
    except APIError as error:
        return database_error(error)
    except Exception as error:
        return database_unavailable(error)


@app.get("/api/events/<event_id>")
def get_event(event_id):
    try:
        response = (
            supabase.table("events")
            .select("*")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        event = response_data(response)
        if not event:
            return api_error("Event not found.", 404)
        return jsonify(event), 200
    except APIError as error:
        return database_error(error)
    except Exception as error:
        return database_unavailable(error)


@app.post("/api/registrations")
def create_registration():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return api_error("Request body must be a JSON object.", 400)

    user_id = payload.get("user_id")
    event_id = payload.get("event_id")
    if not user_id or not event_id:
        return api_error("Both user_id and event_id are required.", 400)

    try:
        event_response = (
            supabase.table("events")
            .select("id,capacity")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        event = response_data(event_response)
        if not event:
            return api_error("Event not found.", 404)
        existing = (
            supabase.table("registrations")
            .select("id")
            .eq("user_id", user_id)
            .eq("event_id", event_id)
            .limit(1)
            .execute()
        )
        if response_data(existing):
            return api_error("User is already registered for this event.", 409)

        count_response = (
            supabase.table("registrations")
            .select("id", count="exact")
            .eq("event_id", event_id)
            .execute()
        )
        capacity = event.get("capacity")
        if capacity is not None and (response_count(count_response) or 0) >= capacity:
            return api_error("Event is full.", 409)

        inserted = (
            supabase.table("registrations")
            .insert({"user_id": user_id, "event_id": event_id})
            .execute()
        )
        inserted_data = response_data(inserted) or []
        return jsonify(inserted_data[0]), 201
    except APIError as error:
        # A unique constraint, if present in the database, may catch a race
        # between the duplicate check and insert.
        if getattr(error, "code", None) == "23505":
            return api_error("User is already registered for this event.", 409)
        return database_error(error)
    except Exception as error:
        return database_unavailable(error)


@app.get("/api/me/registrations")
def my_registrations():
    user_id = request.args.get("user_id")
    if not user_id:
        return api_error("user_id query parameter is required.", 400)
    try:
        response = (
            supabase.table("registrations")
            .select("*,events(*)")
            .eq("user_id", user_id)
            .execute()
        )
        return jsonify(response_data(response)), 200
    except APIError as error:
        return database_error(error)
    except Exception as error:
        return database_unavailable(error)


@app.get("/api/events/<event_id>/registrations")
def event_registrations(event_id):
    organizer_id = request.args.get("organizer_id")
    if not organizer_id:
        return api_error("organizer_id query parameter is required.", 400)
    try:
        event_response = (
            supabase.table("events")
            .select("id,organizer_id")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        event = response_data(event_response)
        if not event:
            return api_error("Event not found.", 404)
        if event.get("organizer_id") != organizer_id:
            return api_error("Only the event organizer can view its registrations.", 403)

        response = (
            supabase.table("registrations")
            .select("*,users(id,email,role)")
            .eq("event_id", event_id)
            .execute()
        )
        return jsonify(response_data(response)), 200
    except APIError as error:
        return database_error(error)
    except Exception as error:
        return database_unavailable(error)

 
if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"},
    )
