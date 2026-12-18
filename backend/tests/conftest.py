import os

# App import reads settings. HTTP tests use ASGITransport without the production lifespan.
os.environ["MONGODB_URL"] = "mongodb://127.0.0.1:37028"
os.environ["MONGODB_LOCAL"] = "true"
os.environ["SECRET_KEY"] = "disposable-test-signing-key"
os.environ["DEBUG"] = "false"
