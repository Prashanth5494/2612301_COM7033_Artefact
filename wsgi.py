# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Entry point for the WSGI server and the flask command.

Development:   flask --app wsgi run
Production:    waitress-serve --listen=127.0.0.1:8000 wsgi:app
"""

from app import create_app

app = create_app()
