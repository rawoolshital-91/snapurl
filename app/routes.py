from flask import Blueprint, jsonify, request, redirect
from app import db
from app.models import URL
from app.cache import (
    get_cached_url,
    cache_url,
    delete_cached_url,
    cache_health_check,
)
from app.utils import encode
from datetime import datetime
import re

main = Blueprint("main", __name__)

# Regex to validate URLs
URL_REGEX = re.compile(
    r"^https?://"
    r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
    r"localhost|"
    r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
    r"(?::\d+)?"
    r"(?:/?|[/?]\S+)$",
    re.IGNORECASE,
)


@main.route("/")
def hello():
    return jsonify({"message": "SnapURL is running!"})


@main.route("/health")
def health():
    """
    Health check — verify database and cache connections.
    """
    try:
        db.session.execute(db.text("SELECT 1"))
        redis_ok = cache_health_check()

        return (
            jsonify(
                {
                    "status": "healthy",
                    "database": "connected",
                    "cache": "connected" if redis_ok else "disconnected",
                }
            ),
            200,
        )

    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 500


@main.route("/shorten", methods=["POST"])
def shorten():
    """
    POST /shorten

    Input:
    {
        "long_url": "https://example.com",
        "expires_at": "2026-12-31T23:59:59"
    }

    Rate limited: 100 requests per minute per IP
    """
    try:
        client_ip = request.remote_addr

        from app.cache import (
            is_rate_limited,
            get_rate_limit_remaining,
        )

        if is_rate_limited(client_ip):
            remaining = get_rate_limit_remaining(client_ip)

            return (
                jsonify(
                    {
                        "error": "Rate limit exceeded",
                        "limit": 100,
                        "window": "1 minute",
                        "remaining": remaining,
                    }
                ),
                429,
            )

        data = request.get_json()

        if not data or "long_url" not in data:
            return jsonify({"error": "Missing 'long_url' field"}), 400

        long_url = data["long_url"].strip()

        if not long_url:
            return jsonify({"error": "'long_url' cannot be empty"}), 400

        if not URL_REGEX.match(long_url):
            return jsonify({"error": "Invalid URL format"}), 400

        expires_at = None

        if data.get("expires_at"):
            expires_at = datetime.fromisoformat(data["expires_at"])

        url_record = URL(
            long_url=long_url,
            created_by=client_ip,
            expires_at=expires_at,
        )

        db.session.add(url_record)
        db.session.commit()

        short_code = encode(url_record.id)

        url_record.short_code = short_code
        db.session.commit()

        cache_url(short_code, long_url)

        short_url = f"http://localhost:5000/{short_code}"

        return (
            jsonify(
                {
                    "short_url": short_url,
                    "code": short_code,
                    "long_url": long_url,
                    "created_at": url_record.created_at.isoformat(),
                    "rate_limit_remaining": get_rate_limit_remaining(client_ip),
                }
            ),
            201,
        )

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@main.route("/<code>")
def redirect_to_url(code):
    """
    GET /:code

    Cache-Aside Pattern:
    1. Check Redis
    2. If cache hit -> redirect
    3. If cache miss -> query PostgreSQL
    4. Store in Redis
    5. Record click asynchronously
    6. Redirect
    """
    try:
        # Check Redis cache
        cached_url = get_cached_url(code)

        if cached_url:
            from app.tasks import record_click

            record_click.delay(code, request.remote_addr)

            return redirect(cached_url, code=301)

        # Cache miss -> query database
        url_record = URL.query.filter_by(short_code=code).first()

        if not url_record:
            return jsonify({"error": "Short code not found"}), 404

        # Check expiry
        if url_record.expires_at and url_record.expires_at < datetime.utcnow():
            return jsonify({"error": "Link has expired"}), 410

        # Store in Redis cache
        cache_url(code, url_record.long_url)

        # Record click in background
        from app.tasks import record_click

        record_click.delay(code, request.remote_addr)

        return redirect(url_record.long_url, code=301)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@main.route("/analytics/<code>")
def analytics(code):
    """
    GET /analytics/<code>

    Returns analytics for a short URL.
    """
    try:
        url_record = URL.query.filter_by(short_code=code).first()

        if not url_record:
            return jsonify({"error": "Short code not found"}), 404

        return (
            jsonify(
                {
                    "code": url_record.short_code,
                    "long_url": url_record.long_url,
                    "clicks": url_record.click_count,
                    "created_at": url_record.created_at.isoformat(),
                    "created_by": url_record.created_by,
                }
            ),
            200,
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500
