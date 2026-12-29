import os
import time
import mysql.connector
from flask import Flask, request, redirect, render_template_string

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "mysql"),
    "user": os.getenv("DB_USER", "taskuser"),
    "password": os.getenv("DB_PASSWORD", "taskpass"),
    "database": os.getenv("DB_NAME", "tasktracker")
}

def get_delay():
    try:
        with open("RESPONSE_DELAY", "r") as f:
            return max(0, min(int(f.read().strip()), 5))
    except (ValueError, OSError):
        return 0

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def initialize_db():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                status VARCHAR(30) DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
    except mysql.connector.Error as e:
        app.logger.error("Database initialization failed: %s", e)

@app.route("/")
def home():
    initialize_db()
    time.sleep(get_delay())

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tasks ORDER BY id DESC")
        tasks = cursor.fetchall()
        cursor.close()
        conn.close()
        db_status = "Connected"
    except mysql.connector.Error:
        tasks = []
        db_status = "Disconnected"

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Student Task Tracker</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body { font-family: Arial; max-width: 850px; margin: 40px auto;
                   padding: 20px; background: #f4f6f9; color: #222; }
            h1 { color: #183153; }
            .card { background: white; padding: 20px; margin: 15px 0;
                    border-radius: 8px; }
            input, textarea { width: 100%; padding: 10px; margin: 8px 0;
                              box-sizing: border-box; }
            button { padding: 9px 15px; cursor: pointer; }
            .done { color: green; }
            .pending { color: #b36b00; }
        </style>
    </head>
    <body>
        <h1>Student Task Tracker</h1>
        <p>Manage your academic tasks in one place.</p>
        <p>Database status: <strong>{{ db_status }}</strong></p>

        <div class="card">
            <h2>Add a task</h2>
            <form action="/add" method="POST">
                <input name="title" placeholder="Task title" required>
                <textarea name="description" placeholder="Description"></textarea>
                <button type="submit">Add Task</button>
            </form>
        </div>

        <h2>Your Tasks</h2>
        {% for task in tasks %}
        <div class="card">
            <h3>{{ task.title }}</h3>
            <p>{{ task.description or '' }}</p>
            <p>Status: <strong>{{ task.status }}</strong></p>
            <form action="/status/{{ task.id }}" method="POST"
                  style="display:inline">
                <button type="submit">Mark Complete</button>
            </form>
            <form action="/delete/{{ task.id }}" method="POST"
                  style="display:inline">
                <button type="submit">Delete</button>
            </form>
        </div>
        {% else %}
        <p>No tasks yet. Add your first task above.</p>
        {% endfor %}
    </body>
    </html>
    """, tasks=tasks, db_status=db_status)

@app.route("/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "")
    if title:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (title, description) VALUES (%s, %s)",
            (title, description)
        )
        conn.commit()
        cursor.close()
        conn.close()
    return redirect("/")

@app.route("/status/<int:task_id>", methods=["POST"])
def update_status(task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tasks SET status='Completed' WHERE id=%s", (task_id,)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return redirect("/")

@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id=%s", (task_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect("/")

@app.route("/health")
def health():
    return {"status": "healthy"}, 200

if __name__ == "__main__":
    initialize_db()
    app.run(host="0.0.0.0", port=5000)
