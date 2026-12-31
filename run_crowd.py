import os
import sys

import certifi

# a packaged app has no certificates of its own
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

if __name__ == "__main__":
    if "--check" in sys.argv:
        from crowd.check import main
    else:
        from crowd.app import main
    sys.exit(main())
