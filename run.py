"""Launch with: flask --app run.py run --debug (local development only)."""
from project import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=False)
