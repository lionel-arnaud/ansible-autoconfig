#!/usr/bin/env python3
"""Run aerc, Notmuch and Neovim against a fresh, synthetic mailbox."""

import argparse
from email.message import EmailMessage
from email.policy import SMTP
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile


def seed_mail(mail: Path) -> None:
    for folder in ("INBOX", "Archive", "Drafts", "Sent", "Trash"):
        for part in ("cur", "new", "tmp"):
            (mail / folder / part).mkdir(parents=True)

    samples = (
        ("agenda", "Alice <alice@example.test>", "Workshop agenda",
         "Can we move the CLI workshop to Friday? Please reply with a time."),
        ("agenda-reply", "Benoît <benoit@example.test>", "Re: Workshop agenda",
         "Friday at 10 works for me."),
        ("receipt", "Bookshop <orders@example.test>", "December receipt",
         "Your practice receipt is attached."),
        ("newsletter", "Community <news@example.test>", "December newsletter",
         "This is a low-priority message you can archive or delete."),
    )
    for day, (name, sender, subject, body) in enumerate(samples, 1):
        message = EmailMessage(policy=SMTP)
        message["From"] = sender
        message["To"] = "Mail Lab <lab@example.test>"
        message["Subject"] = subject
        message["Date"] = f"{day:02d} Dec 2026 10:00:00 +0000"
        message["Message-ID"] = f"<{name}@example.test>"
        message.set_content(body)
        if name == "agenda-reply":
            message["In-Reply-To"] = "<agenda@example.test>"
            message["References"] = "<agenda@example.test>"
        if name == "receipt":
            message.add_attachment("Practice receipt: EUR 12.50\n", filename="receipt.txt")
        (mail / "INBOX" / "new" / name).write_bytes(message.as_bytes())


def run_lab(root: Path, aerc: Path) -> int:
    mail = root / "mail"
    seed_mail(mail)
    for name in ("config", "cache", "data", "state", "runtime", "tmp", "outbox"):
        (root / name).mkdir(mode=0o700)
    assets = aerc.parent.parent / "share" / "aerc"
    if assets.is_dir():
        (root / "data" / "aerc").symlink_to(assets, target_is_directory=True)

    config = root / "notmuch-config"
    config.write_text(
        f"[database]\npath={mail}\n"
        "[user]\nname=Mail Lab\nprimary_email=lab@example.test\n"
        "[new]\ntags=unread\n"
        "[maildir]\nsynchronize_flags=true\n"
    )
    env = os.environ.copy()
    env.pop("NOTMUCH_DATABASE", None)
    env.pop("NOTMUCH_PROFILE", None)
    env.update(
        HOME=str(root),
        XDG_CONFIG_HOME=str(root / "config"),
        XDG_CACHE_HOME=str(root / "cache"),
        XDG_DATA_HOME=str(root / "data"),
        XDG_STATE_HOME=str(root / "state"),
        XDG_RUNTIME_DIR=str(root / "runtime"),
        XDG_DATA_DIRS=str(aerc.parent.parent / "share"),
        TMPDIR=str(root / "tmp"),
        NOTMUCH_CONFIG=str(config),
    )

    # aerc invokes this like sendmail, with recipients as arguments and MIME
    # data on stdin. The only output is a local .eml file.
    capture = root / "capture"
    capture.write_text(
        'set -eu\n'
        'outbox=${0%/*}/outbox\n'
        'message=$(mktemp "$outbox/.message.XXXXXXXX")\n'
        "trap 'rm -f -- \"$message\"' EXIT\n"
        'cat > "$message"\n'
        'mv -- "$message" "$outbox/${message##*.}.eml"\n'
    )
    accounts = root / "accounts.conf"
    accounts.touch(mode=0o600)
    accounts.write_text(
        "[Offline Mail Lab]\n"
        "source = notmuch://\n"
        f"outgoing = {shlex.join(['/bin/sh', str(capture)])}\n"
        "from = Mail Lab <lab@example.test>\n"
        "default = INBOX\n"
        "copy-to = Sent\n"
        "postpone = Drafts\n"
        "archive = Archive\n"
        "check-mail = 0\n"
    )
    settings = root / "aerc.conf"
    settings.write_text(
        f"[general]\ndefault-save-path = {root}\n"
        "[compose]\neditor = nvim -u NONE -i NONE\nedit-headers = true\n"
        "[filters]\ntext/plain = cat\n"
    )
    subprocess.run(["notmuch", "new", "--no-hooks"], cwd=root, env=env, check=True)
    return subprocess.call(
        [aerc, "-I", "-A", accounts, "-C", settings], cwd=root, env=env
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aerc", default="aerc", help="aerc executable (default: on PATH)")
    parser.add_argument("--keep", action="store_true", help="keep the lab files after exit")
    args = parser.parse_args()
    executables = (args.aerc, "notmuch", "nvim")
    missing = [exe for exe in executables if not shutil.which(exe)]
    if missing:
        parser.error(f"missing executable(s): {', '.join(missing)}")
    aerc = Path(shutil.which(args.aerc)).resolve()
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache").resolve()
    # aerc 0.22 appends the draft path unquoted to the shell's editor command.
    if not re.fullmatch(r"[/\w.-]+", str(cache)):
        parser.error("set XDG_CACHE_HOME to a path without spaces or shell punctuation")
    cache.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="cli-mail-lab-", dir=cache))
    try:
        return run_lab(root, aerc)
    finally:
        if args.keep:
            print(f"Lab files kept in {root}")
        else:
            shutil.rmtree(root)


if __name__ == "__main__":
    raise SystemExit(main())
