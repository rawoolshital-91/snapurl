## Session 1 Decisions

### Used Application Factory Pattern (create_app())

Instead of creating the Flask app globally, we use a factory function.
This allows multiple app instances for testing and avoids circular imports.

### Used Docker for PostgreSQL and Redis

Instead of installing PostgreSQL and Redis manually on Windows,
Docker runs them as containers. Single command to start entire stack.
Reproducible across any machine.

### Used .env for configuration

No hardcoded credentials in code. Environment variables loaded via
python-dotenv. Safe to push code to GitHub without exposing secrets.

## app/**init**.py

- load_dotenv() → credentials out of code, safe for GitHub
- db outside create_app() → avoids circular imports
- create_app() pattern → application factory, Flask best practice
- init_app(app) → two step init, binds db to app
- blueprint import inside function → prevents circular import
- register_blueprint → modular routes

LineWhat it does**tablename** = 'urls'Creates a PostgreSQL table called urlsid = BigInteger PRIMARY KEYAuto-incrementing ID (for Base62 encoding later)short_code = String(10) UNIQUEStores short codes like "aB3xKz" — must be uniqueshort_code index=TrueThis is critical — indexes the short_code column for fast lookupslong_url = TextStores the full URL (unlimited length)created_at = DateTime DEFAULT NOW()Timestamp when link was createdexpires_at = DateTime nullableOptional expiry date (some links expire)click_count = IntegerCounts how many times link was clickedcreated_by = String(100)IP or user identifier (for analytics)

## Session 2 Decisions

### Used SQLAlchemy ORM instead of raw SQL

SQLAlchemy maps Python classes to database tables. Easier to maintain,
type-safe, prevents SQL injection. Alternative: psycopg2 raw queries —
but ORM is better for project this size.

### Indexed the short_code column

short_code is the primary lookup column (GET /:code). Every read query
filters by short_code. Indexing it speeds up lookups from full table scan
(O(n)) to B-Tree lookup (O(log n)).

### Used BigInteger for id

id is used for Base62 encoding. BigInteger handles up to 2^63 values —
enough for billions of short codes. SERIAL (32-bit) would max out at ~2 billion.

### Made expires_at nullable

Some URLs never expire (NULL), some expire on a date. Simpler than
a separate expires boolean column.

### Used click_count INTEGER, not a separate table

For this project, storing clicks as a count is fine. For real analytics
(clicks by country, device, referrer), we'd store individual click events
in a separate table and use Celery to batch insert them (Session 7).

## Session 3 Decisions

### Used Base62 encoding for short codes

Instead of random strings, we convert the auto-increment ID to Base62.
Benefits:

- Deterministic (same ID always gives same code)
- Reversible (can decode code back to ID if needed)
- Compact (62^6 = 56 billion combinations in 6 chars)
- URL-safe (no special characters)

Alternative: UUID or random strings. But they're longer (36 chars vs 6 chars)
and don't map to the database ID naturally.

### Generated short code AFTER inserting to database

We insert the URL first to get the auto-increment ID, THEN generate the
short code from that ID, THEN update the record. This ensures short codes
are derived from real IDs and never collide.

### Validated URL format before saving

Used regex to validate that long_url is actually a URL (starts with http://
or https://, has a domain, etc.). Prevents saving garbage data.

### Used request.remote_addr for created_by

Stores the IP address of whoever created the short link. For analytics/abuse detection.

## Session 4 Decisions

### Used HTTP 301 (Moved Permanently) for redirects

301 tells browsers to cache the redirect permanently. Next time the user
clicks the same short link, the browser redirects locally without hitting
our server. Huge performance win for hot links.

Alternative: 302 (temporary redirect) — used if redirects change frequently.
Trade-off: if we later want to change where a code points, 301-cached
responses won't update until browser cache expires (~days/weeks).

### Click counting is synchronous (for now)

Every redirect increments click_count and commits to database immediately.
Problem: at scale (millions of clicks), this slows down redirects.

Solution (Session 7): Move to Celery. Enqueue click as async task,
return redirect immediately, Celery writes to database in background.

### Added expiry support

URLs can have optional expires_at timestamp. If expired, return 410 Gone.
Allows temporary short links (event URLs, promotional links, etc.).

### Used datetime.utcnow() for comparisons

Always use UTC for timestamps. Never mix timezones. Prevents bugs.

## Session 5 Decisions

### Implemented Cache-Aside (Lazy Loading) Pattern

Cache-aside means:

1. Check Redis GET url:code
2. If found, return (cache hit)
3. If not, query PostgreSQL
4. Save result to Redis with TTL
5. Return to user

Benefits:

- Simple to implement
- Works great for read-heavy workloads
- No cache-database sync issues
- Cheap misses (just a database query)

Trade-off:

- First request after cache expires is slow (cold start)
- Stale data possible if URL changed (but URLs are immutable)

Alternatives (not used):

- Write-through: update cache AND database on every write (slower, always fresh)
- Write-behind: update cache, queue database write (risky, data loss on crash)

### Chose 24-hour TTL

Why 24 hours?

- Most URLs are accessed within a day
- Balances memory usage vs cache efficiency
- If a URL expires (Session 4), cache expires anyway

Could be tuned based on access patterns:

- Hot URLs (>1000 clicks/day) → 7 days TTL
- Cold URLs (<10 clicks/day) → 1 hour TTL
- Implement using Celery: periodically scan click_count, adjust TTL

### Used decode_responses=True in Redis client

Redis returns bytes by default. decode_responses=True returns strings.
Makes code cleaner (no b'...' byte strings).

### Caching happens immediately after POST /shorten

When a new URL is created, we cache it immediately:
cache_url(short_code, long_url)

Why? First user to click the link gets a cache hit. No cold start.

Alternative: wait for first click (natural cache population). Less code,
but first user experiences slowness.
