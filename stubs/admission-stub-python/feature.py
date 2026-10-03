"""Your AI feature: one input from your product in, one validated Result out.

Run:   uv run python -m feature samples/<file>
Test:  uv run pytest

Change the signature of run() if that makes testing easier.
"""

import json
import sys
from dataclasses import asdict

from schema import Result


class FeatureError(Exception):
    """Raised when the model's output cannot be turned into a valid Result.

    Rename or extend it. Callers should be able to catch this one type.
    """


def run(input_text: str) -> Result:
    # TODO: call your model, validate against Result, retry once, then raise FeatureError.
    raise NotImplementedError


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python -m feature <path-to-sample>")
    with open(sys.argv[1], encoding="utf-8") as f:
        text = f.read()
    try:
        result = run(text)
    except FeatureError as e:
        print(json.dumps({"error": type(e).__name__, "detail": str(e)}))
        sys.exit(1)
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
