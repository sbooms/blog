import os


LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
BROWSER_TIMEOUT = int(os.getenv("BROWSER_TIMEOUT", "30000"))
