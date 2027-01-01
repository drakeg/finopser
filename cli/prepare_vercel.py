"""Generate local Vercel frontend routing for a verified HTTPS API origin."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit


def build_config(api_origin):
    try:
        parsed = urlsplit(api_origin)
        valid = (
            parsed.scheme == "https" and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None
            and parsed.path in ("", "/") and not parsed.query and not parsed.fragment
            and parsed.port in (None, 443) and "*" not in api_origin
            and not any(char.isspace() for char in api_origin)
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("Provide an HTTPS API origin without credentials, path, or query")
    origin = api_origin.rstrip("/")
    return {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "framework": "vite",
        "buildCommand": "npm run build",
        "outputDirectory": "dist",
        "rewrites": [
            {"source": "/api/:path*", "destination": origin + "/api/:path*"},
            {"source": "/(.*)", "destination": "/index.html"},
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("api_origin", help="Verified HTTPS API deployment origin")
    parser.add_argument("--output", type=Path, default=Path("frontend/vercel.json"))
    args = parser.parse_args(argv)
    try:
        config = build_config(args.api_origin)
        # Refuse to silently replace an existing deployment's routing configuration.
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(config, stream, indent=2)
            stream.write("\n")
    except (ValueError, OSError):
        print("Unable to generate routing. Check the HTTPS origin and output path; existing files are not overwritten.", file=sys.stderr)
        return 1
    print(f"Generated {args.output}; verify same-origin sessions before exposing the deployment.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
