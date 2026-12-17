import sys
from pathlib import Path

from quoted.service import Service

if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    Service(root).run()
