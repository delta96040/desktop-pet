"""The `pet` command. Talks only to the pet app on this computer, never to the internet.

  pet run -- make build     run something, and have a pet tell you how it went
  pet say "Tea is ready"    have a pet hold up a sign
"""
import json
import re
import shutil
import socket
import subprocess
import sys
import time

from petapp import paths

NOT_OPEN = "pet: the pet app isn't open, so no pet will tell you."


def send(message: dict) -> bool:
    """Hand one message to the app. False if it isn't running."""
    line = json.dumps(message).encode() + b"\n"
    try:
        if sys.platform == "win32":
            with open(rf"\\.\pipe\{paths.channel()}", "r+b", buffering=0) as pipe:
                pipe.write(line)
                return pipe.read(3) == b"ok\n"
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(3)
            s.connect(paths.channel())
            s.sendall(line)
            return s.recv(3) == b"ok\n"
    except OSError:
        return False


def title(args: list[str]) -> str:
    """The program and its first plain word. The rest may hold passwords, so it's left out."""
    name = re.split(r"[\\/]", args[0])[-1]
    plain = len(args) > 1 and re.fullmatch(r"[A-Za-z][\w.:-]{0,24}", args[1])
    return f"{name} {args[1]}" if plain else name


def length(seconds: float) -> str:
    n, unit = (round(seconds), "second") if seconds < 90 else (round(seconds / 60), "minute")
    n = max(1, n)
    return f"{n} {unit}{'' if n == 1 else 's'}"


def run(args: list[str]) -> int:
    program = shutil.which(args[0])
    if program is None:
        print(f"pet: can't find {args[0]}", file=sys.stderr)
        return 127
    began = time.monotonic()
    try:
        code = subprocess.call([program, *args[1:]])
    except KeyboardInterrupt:
        return 130                                # you stopped it yourself, so there's nothing to tell
    took = length(time.monotonic() - began)
    text = f"{title(args)} finished in {took}" if code == 0 else f"{title(args)} failed after {took}"
    if not send({"do": "done", "ok": code == 0, "text": text}):
        print(NOT_OPEN, file=sys.stderr)
    return code


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    if len(args) > 1 and args[0] == "run":
        rest = args[2:] if args[1] == "--" else args[1:]
        if rest:
            return run(rest)
    if len(args) > 1 and args[0] == "say":
        if send({"do": "say", "text": " ".join(args[1:])}):
            return 0
        print(NOT_OPEN, file=sys.stderr)
        return 1
    print(__doc__.strip(), file=sys.stderr)
    return 0 if args and args[0] in ("-h", "--help", "help") else 2


if __name__ == "__main__":
    sys.exit(main())
