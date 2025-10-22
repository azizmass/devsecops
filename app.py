import sqlite3
import os
from flask import Flask, request, render_template, abort
from werkzeug.wrappers import Response  # Correct type for Flask responses

# --- App Configuration ---

app = Flask(__name__)
DB_NAME = "users.db"


# --- Database ---

def init_db():
    """
    Initializes (or re-initializes) the SQLite database.
    This creates the 'users' table and inserts sample data.
    """
    # Use 'with' to ensure the connection is automatically closed
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS users")
        cur.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT)"
        )
        cur.executemany("INSERT INTO users (username, password) VALUES (?, ?)", [
            ("alice", "password123"),
            ("bob", "qwerty"),
            ("admin", "admin123"),
        ])
    print(f"Database {DB_NAME} initialized with sample users.")


@app.route("/init-db")
def setup() -> str:
    """
    A web endpoint to manually trigger database initialization.
    Note: This is useful for development but not recommended for production.
    """
    init_db()
    return "Database initialized!"


# --- Security Headers ---

@app.after_request
def add_security_headers(response: Response) -> Response:
    """Adds common security headers to every outgoing response."""
    
    # Clickjacking protection
    response.headers['X-Frame-Options'] = 'DENY'
    
    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    
    # Content Security Policy (formatted for readability)
    csp = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self'; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "frame-ancestors 'none';"
    )
    response.headers['Content-Security-Policy'] = csp
    
    # Permissions Policy
    response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
    
    # Hide server version (basic obfuscation)
    response.headers['Server'] = 'MyApp'
    
    return response


# --- Application Routes ---

@app.route("/")
def index() -> str:
    """Serves the main index page."""
    return render_template("index.html")


@app.route("/search")
def search() -> dict:
    """
    Searches the database for usernames matching the 'q' query parameter.
    Uses parameterized queries to prevent SQL injection.
    """
    q = request.args.get("q", "")
    query = "SELECT username FROM users WHERE username LIKE ?"
    
    try:
        # 'with' statement handles connection opening and closing
        with sqlite3.connect(DB_NAME) as conn:
            cur = conn.cursor()
            # Parameterized query is safe against SQLi
            cur.execute(query, (f"%{q}%",))
            results = cur.fetchall()
    except Exception as e:
        # In a real app, you'd log this error
        print(f"Database search error: {e}")
        results = [("Error", str(e))]
        
    return {"results": results}


@app.route("/greet")
def greet() -> str:
    """
    Greets a user by name.
    The name must be in a predefined allow-list.
    """
    name = request.args.get("name", "Guest")
    
    # Using an allow-list is a good security practice
    allowed_names = {"Alice", "Bob", "Charlie", "Guest"}
    
    if name not in allowed_names:
        abort(400, "Invalid name provided.")
        
    return render_template("name.html", name=name)


# --- Main Execution ---

if __name__ == "__main__":
    # Check if the database file exists on startup
    if not os.path.exists(DB_NAME):
        print(f"Database {DB_NAME} not found. Creating...")
        init_db()

    # Get port from environment variables, default to 5000
    port = int(os.environ.get("PORT", 5000))
    
    # Debug mode must be False in production
    print(f"Starting Flask server on http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)