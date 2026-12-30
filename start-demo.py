"""Run the local review site with a temporary demo-only password."""
import os
from getpass import getpass

import uvicorn

if __name__ == "__main__":
    password = getpass("Enter your local demo password (hidden): ")
    if not password.strip():
        raise SystemExit("Enter a non-empty password.")
    os.environ["LEDGERLOCK_DEMO_PASSWORD"] = password
    os.environ["USE_CLOUD_SERVICES"] = "false"
    print("Open http://127.0.0.1:18764/ and select Start guided demo. Username: admin")
    uvicorn.run("app.main:app", host="127.0.0.1", port=18764)
