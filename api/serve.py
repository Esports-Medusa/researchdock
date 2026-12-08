"""Start only the local development API using an ignored private config file."""
import argparse
import json
import os
from pathlib import Path
import uvicorn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    os.environ["RESEARCHDOCK_DATABASE_URL"] = config["database_url"]
    os.environ["RESEARCHDOCK_DEV_TOKENS"] = json.dumps(config["dev_tokens"])
    if config.get('control_config'):
        os.environ['RESEARCHDOCK_CONTROL_CONFIG'] = config['control_config']
    uvicorn.run("api.main:create_app", factory=True, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
