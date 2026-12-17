# Try terminal email with aerc, Notmuch and Neovim

Start with **aerc + Neovim**: aerc handles reading, triage, attachments and
delivery; Neovim is the composer. This lab uses **Notmuch** as aerc's backend
so you can try instant search and labels on a local mailbox. Notmuch indexes
mail; it doesn't fetch or deliver it. LazyVim is optional for composing and
isn't needed to get started. **NeoMutt** is another terminal client worth
trying if you prefer a more configurable, traditional Mutt workflow.

## Launch the offline mailbox

From the repository root, with Python 3, aerc built with Notmuch support,
`notmuch`, and `nvim` available:

```sh
python3 tools/cli_mail_lab.py
```

For an unpacked distro package, pass `--aerc /path/to/usr/bin/aerc`; the
launcher looks for its assets in the package's adjacent `usr/share/aerc`.
On Arch/Omarchy the packages are `aerc`, `notmuch` and `neovim`.

The lab creates four sample messages in a private directory under
`$XDG_CACHE_HOME` (normally `~/.cache`). It uses its own settings, index,
drafts and sender. **Send** writes an `.eml` file to the lab's `outbox/`
and puts a copy in **Sent**. There is no IMAP or SMTP connection. Neovim
loads no personal configuration.

## A 10-minute trial

Type commands beginning with `:` in aerc and press Enter to run them.

| Try | How | Expected result |
| --- | --- | --- |
| Read | `j` / `k` to move, Enter to open, `q` to return | The body is readable and the message is marked read. |
| Search | `:query -n Workshop subject:workshop` | A virtual folder shows the two workshop messages. |
| Tag | `:tag +followup`, then `:query -n Follow-up tag:followup` | The tagged message appears in Follow-up. |
| Reply | `:reply -q`, edit in Neovim, then `Esc`, `:wq`, `y` | The reply is captured locally. `:cf Sent` shows the sent copy. |
| Save an attachment | `:cf INBOX`, `:filter subject:receipt`, Enter, `:save -a ./` | `receipt.txt` is saved in the lab directory. |
| Archive | `q` to return, `:clear`, `:filter subject:newsletter`, `:archive flat`, then `:cf Archive` | The newsletter moves from INBOX to Archive. |
| End the trial | `:quit` from the message list | The directory is removed; relaunch for a fresh mailbox. |

Use `--keep` to inspect the matching `.eml` files and saved attachment after
quitting. The launcher prints the directory to keep or delete. For example,
you can search that mailbox from a shell:

```sh
notmuch --config="/path/to/lab/notmuch-config" search tag:followup
```

If the workflow feels good, the next trial can use one real account.
Start with aerc's direct IMAP (or JMAP, where available) before adding Maildir
sync and Notmuch, unless offline search and local tagging are the main draw.
The right setup depends on what the provider supports for authentication,
sync and sending.
