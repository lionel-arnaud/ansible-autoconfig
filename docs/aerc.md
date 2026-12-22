# aerc on Savannarchome

The workstation role in `local.yml` installs aerc, its rendering tools, and
its configuration when `workstation_aerc_enabled` is true on Arch. It is
enabled on Savannarchome. Open **aerc** from the app launcher or run `aerc`
in a terminal.

## Accounts and credentials

Both aerc tabs read the same Gmail mailbox over IMAP. **Gmail** sends via
Google; **Dinnizer** sends via Zoho EU SMTP and saves a sent copy to Gmail.
There is no separate Zoho inbox. Routine playbook runs preserve existing
accounts, signatures, and keyring entries.

To configure accounts on a fresh setup, put the addresses, display name,
and optional signatures in a private local extra-vars file:

```yaml
workstation_aerc_account:
  gmail_address: username@gmail.com
  zoho_address: username@example.org
  name: Example User
workstation_aerc_signatures:
  gmail: Your personal signature
  zoho: Your work signature
```

```sh
sudo ansible-playbook -i hosts local.yml --limit savannarchome \
  --tags workstation_aerc --skip-tags always -e @/path/to/local-vars.yml
```

For a fresh keyring, create separate app passwords in
[Google](https://myaccount.google.com/apppasswords) and
[Zoho EU](https://accounts.zoho.eu/home#security/app_password). Google
requires 2-Step Verification. If it does not offer app passwords for the
account, configure OAuth separately. Run these commands as the desktop user
and enter the password at each prompt:

```sh
secret-tool store --label="aerc: Gmail" service aerc-week-trial provider gmail
secret-tool store --label="aerc: Zoho" service aerc-week-trial provider zoho
```

The keyring lookup keeps the original service name so passwords from the
trial continue to work.

## Everyday use

- Use `j` / `k` to move, Enter to read, and `q` to return to the message list.
  `?` shows the current bindings; `:help tutorial` opens the tutorial.
- With SplitView open (`s` or `S`), `Ctrl+d` / `Ctrl+u` page through the
  selected message's preview. `Page Down` / `Page Up` still page through the
  message list. The preview shortcuts require a message with an active pager.
- Switch accounts with `Ctrl+n` / `Ctrl+p`, then press `C` to compose.
  The Dinnizer tab has an orange accent. In a draft, use
  `:switch-account Dinnizer` or `:switch-account Gmail` to change the sending
  account and SMTP transport; editing `From:` alone leaves the transport as is.
  `:reply -q -A Dinnizer` or `:reply -q -A Gmail` replies using the named
  identity. Check the `From:` line on the review screen before sending.
- Press `Ra` (uppercase `R`, then lowercase `a`) on an open email or on the
  selected email in the message list, including in SplitView. OpenCode V2
  drafts a reply in the background. The shortcut clears any message marks and
  passes only that email's subject and readable body to your configured model.
  When aerc reports `completed with status 0`, the draft is on the clipboard
  and appears in Omarchy's clipboard history (`Super+Ctrl+V`). Press `Rr` to
  open the reply and paste with `Shift+Insert` or from the history.
  Review and send manually.
- In the Neovim composer, type at least two characters of a name or email
  address after `To:`, `Cc:` or `Bcc:` to search the local contacts. Use the
  arrow keys to select a suggestion and Enter to insert its address. Separate
  multiple recipients with a comma. The lookup uses `aerc/contacts.tsv` in
  `$XDG_DATA_HOME` (normally `~/.local/share`), with each row containing an
  email address, a tab, and a name. The contact list is local user data.
- On the review screen, `:attach -m` opens `fzf` in your home directory.
  Mark files with `Tab` and confirm with Enter. aerc warns before sending
  with an empty subject or when the body mentions an attachment in French or
  English but none is attached.
- Write Markdown in Neovim, save with `:wq`, and press `m` on the review
  screen to add formatted HTML alongside the plain-text version. This runs
  `:multipart text/html`; `:multipart -d text/html` removes the HTML part.
- The default editor is `nvim -u NONE -i NONE`, which starts Neovim without
  the user's configuration or ShaDa file. Set `workstation_aerc_editor: nvim`
  in host vars to use the desktop user's regular Neovim configuration,
  including LazyVim where installed.
- HTML messages use aerc's bundled w3m viewer, which blocks network access.
  On Savannarchome, a single left click on a web link opens it in your
  browser, including from the inbox SplitView. Restart aerc after enabling
  `workstation_aerc_click_links` so mouse reporting is initialized.
  `Ctrl+j` / `Ctrl+k` switch MIME parts in the full message viewer.
- Press `a` in the inbox or `A` in the full viewer to archive into
  `[Gmail]/All Mail`. `:move [Gmail]/Trash` moves to Trash. These actions
  affect the live Gmail mailbox and are visible in other mail clients.
- Use `:cf [Gmail]/All Mail` to open the archive, `:search invoice` for a
  subject search, or `:search -a invoice` to include message bodies.
  IMAP does not import Thunderbird's local folders, rules or address books.

Run `:reload -C` to reload `aerc.conf` and its stylesets, or `:reload -B` to
reload bindings alone. Restart aerc after changing account configuration.
