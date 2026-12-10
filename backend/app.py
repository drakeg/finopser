"""Explicit Django WSGI entrypoint for hosted Python runtimes."""
from finopser.wsgi import application

app = application
