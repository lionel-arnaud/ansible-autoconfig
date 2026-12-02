# Android Linux Terminal

This configures the Debian VM inside Android's built-in Terminal, not Android
itself. It runs locally as the VM user and uses sudo only for Debian packages.
It installs Bash helpers, zoxide, Starship and a small set of supporting tools.
The shared Starship theme uses Nerd Font glyphs; rendering depends on the
Terminal app's font support.

## Import the terminal font on Android

The Terminal app renders text on Android, so installing a font in the Debian
VM does not necessarily make it available to the app. On versions with font
import support, do this once on the phone:

1. Download [JetBrainsMono Nerd Font](https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.zip)
   in the Android browser.
2. Extract the ZIP using Android's Files app.
3. In the Terminal app's font settings, import and select
   `JetBrainsMonoNerdFontMono-Regular.ttf`.

This Android-side app setting is manual; the playbook manages the Linux VM,
not the app's font picker. Import again if the app's settings are reset.

## Initial setup

In the Android Terminal, as the normal user:

```bash
sudo apt update
sudo apt install -y git ansible
git clone https://github.com/lionel-arnaud/ansible-autoconfig.git "$HOME/ansible-autoconfig"
cd "$HOME/ansible-autoconfig"
ANSIBLE_CONFIG="$PWD/files/android-terminal/ansible.cfg" ansible-playbook -i localhost, android-terminal.yml
```

Start a new shell with `exec bash` after a successful run. Existing regular
configuration files are saved alongside their original paths with the suffix
`.pre-android-terminal`. Unexpected symlinks and existing backups stop the
playbook rather than being overwritten.

## Update

```bash
cd "$HOME/ansible-autoconfig"
git pull --ff-only
ANSIBLE_CONFIG="$PWD/files/android-terminal/ansible.cfg" ansible-playbook -i localhost, android-terminal.yml
```

The checkout must remain in place because the shell configuration links to it.
There is no background timer or inbound SSH service. The shared desktop fleet
aliases `ap` and `apull` are disabled in this environment.
