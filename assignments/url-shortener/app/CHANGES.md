Documentation of Code Changes and Features
Project: URL Shortener API
Language: Python
Framework: Flask
Database: SQLite3

1. Application Initialization
Created a Flask application instance named app.
Defined the SQLite database file as 'url_shortener.db'.

2. Database Connection and Management
Implemented get_db() helper method to open a SQLite database connection stored in Flask’s g context, ensuring one connection per request.
Registered close_db() function with @app.teardown_appcontext to cleanly close the database connection after each request.

Added init_db() function that:

Initializes the URL data table urls with columns:
short_code (TEXT PRIMARY KEY)
original_url (TEXT NOT NULL)
created_at (TEXT NOT NULL)
click_count (INTEGER DEFAULT 0)

3. URL Validation
Added is_valid_url(url) function that validates URL strings via regex to ensure:
URLs start with http:// or https://.
Properly structured domain names.
Optional ports and paths are supported.

4. Short Code Generation
Created a utility function generate_short_code(length=6) that generates random alphanumeric strings for the short URL codes.
Developed create_unique_short_code(db, length=6) to guarantee uniqueness by checking the database for existing codes and retrying up to 10 times.

5. API Endpoints
5.1 Health Check Endpoints
/ (GET) — Returns a JSON response indicating service status:
json
{ "status": "healthy", "service": "URL Shortener API" }
/api/health (GET) — Returns API-specific status and message:
json
{ "status": "ok", "message": "URL Shortener API is running" }

5.2 URL Shortening Endpoint
/api/shorten (POST) — Accepts JSON input { "url": "<original_url>" }.
Validates the request content type and URL format.
Checks for duplicate URL entries to reuse existing short codes.
Generates and assigns a unique short code if URL is new.
Stores the mapping in the database with the current UTC timestamp.
Returns JSON response containing the short code:
json
{ "short_code": "<code>" }
Returns appropriate HTTP status codes based on success or failure (201 Created, 400 Bad Request, or 500 Internal Server Error).

5.3 URL Redirection
/<short_code> (GET) — Looks up the original URL via short_code.
If found, increments the click count in the database.
Redirects the client to the original URL with HTTP 302 status.
Returns HTTP 404 if short_code is not found.

5.4 URL Statistics
/api/stats/<short_code> (GET) — Returns metadata about the short URL including:
original_url
created_at timestamp
click_count total nuber of redirects
Returns HTTP 404 if the code does not exist.

6. Application Entrypoint
Used the standard Python if __name__ == '__main__': guard to:
Initialize the database schema before running the app.
Start the Flask development server, listening on 0.0.0.0:5000 with debug mode off.

Summary of Notable Changes / Features
Use of Flask’s g object for database connection lifecycle management.
Regex-based URL validation enforcing proper URL format rules.
Short code generation with uniqueness checking and retry logic.
Prevention of repeated short URLs generating multiple codes (returns existing short code if URL already shortened).
Inclusion of click count tracking for analytics.
Comprehensive API endpoint coverage for health, creation, redirection, and stats.
Proper HTTP status codes and error handling in JSON format for API clients.
Database schema created with sensible defaults and constraints.
