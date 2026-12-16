# One-week aerc trial with Gmail and Zoho SMTP

The trial has two aerc tabs on the same Gmail mailbox. **Gmail** sends via
Google; **Dinnizer** uses the Zoho EU SMTP identity. Both see the Gmail
folders and labels that Gmail exposes over IMAP. The Zoho tab saves its sent
copy to Gmail, as Thunderbird does. There is no separate Zoho inbox in this
setup.

## Set up the trial

On Omarchy, install the full Arch package and the tools used by the trial:

```sh
omarchy pkg add aerc w3m neovim python-html2text pandoc-cli man-db libsecret
```

The trial uses a desktop keyring providing the Secret Service interface.

Run the playbook as the desktop user, from the repository root. Supply just
the addresses and display name in a local extra-vars file:

```yaml
aerc_trial_gmail_address: username@gmail.com
aerc_trial_zoho_address: username@example.org
aerc_trial_name: Example User
```

```sh
ANSIBLE_LOG_PATH=/dev/null ansible-playbook -i localhost, \
  aerc_week_trial.yml -e @/path/to/local-vars.yml
```

Optionally add `aerc_trial_gmail_signature` and `aerc_trial_zoho_signature`
to the local extra-vars file as plain text. Both are used on new messages,
replies, and inline forwards. Restart aerc after updating the configuration.

Create separate app passwords named `aerc week trial` at
[Google App Passwords](https://myaccount.google.com/apppasswords) and in
[Zoho EU Security](https://accounts.zoho.eu/home#security/app_password).
Google requires 2-Step Verification. If the Google account does not offer
app passwords, it needs a separate OAuth setup before the trial can connect.

Paste each app password at the respective hidden terminal prompt (omit spaces
in the Google code). The app passwords go directly to the desktop keyring.

```sh
secret-tool store --label="aerc week trial: Gmail" service aerc-week-trial provider gmail
secret-tool store --label="aerc week trial: Zoho" service aerc-week-trial provider zoho
```

Open **aerc** from the Omarchy App Launcher or run `aerc` in a terminal.
Both use the standard configuration at `~/.config/aerc` (or
`$XDG_CONFIG_HOME/aerc`).

## Use it for a week

- Use `j` / `k` to move, Enter to read, and `q` to return to the message list.
  `?` shows the keybindings for the current screen. Use `:help tutorial`
  inside aerc or `man aerc-tutorial` in a shell.
- Use `Ctrl+n` / `Ctrl+p` to switch between Gmail and Dinnizer, then `C`
  to compose. To reply from the other identity directly, use
  `:reply -q -A Dinnizer` or `:reply -q -A Gmail`. Write in Neovim, save with
  `:wq`, and check the `From:` line on the review screen before pressing `y`.
- To archive a message from the inbox, press `a` in the message list or
  `A` while reading it. Both run `:archive flat`, which moves the message to
  `[Gmail]/All Mail` so it leaves the inbox and remains searchable.
- To send formatted mail, write Markdown in Neovim, save with `:wq`, and
  press `m` on the review screen. This runs `:multipart text/html`, adding
  rendered HTML alongside the plain-text version. Use `:multipart -d text/html`
  to remove it.
- HTML messages open in aerc's bundled interactive w3m viewer, which blocks
  network access. Press `Ctrl+j` or `Ctrl+k` to switch MIME parts when a
  plain-text version or attachments are available.
- The Gmail inbox, drafts and sent folders are live. Actions such as marking
  read, moving or archiving will be visible in Thunderbird. To move a message
  to Trash, use `:move [Gmail]/Trash`; `:delete` has different IMAP semantics.
- Open `[Gmail]/All Mail` with `:cf [Gmail]/All Mail`. Try
  `:search invoice` for a subject search or `:search -a invoice` to include
  the body. Direct IMAP does not create an offline Notmuch index or import
  Thunderbird's local-only folders, rules or address books.

After the trial, return to Thunderbird at any time. To end access for aerc,
revoke the two trial app passwords at the provider links above, then clear
their keyring entries:

```sh
secret-tool clear service aerc-week-trial provider gmail
secret-tool clear service aerc-week-trial provider zoho
```
