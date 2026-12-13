# Android Linux Terminal

This configures the Debian VM inside Android's built-in Terminal, not Android
itself. It runs locally as the VM user and uses sudo only for Debian packages.
It installs Bash helpers, zoxide, Starship and the shared Debian CLI package
list, plus Bash completion, Git and Neovim. Packages without a candidate in the
VM's configured repositories are reported and skipped; snapd is deliberately
excluded because it is a system service. Recommended packages are not installed
automatically. Some tools may have limited access to Android hardware.

The playbook also configures the VM's existing SSH server for key-only login
(password and root login are disabled), authorizes the workstation public key,
and installs the official Tailscale package. Existing authorized keys are
preserved. Enrollment is manual; after applying the playbook run:

```bash
sudo tailscale up --hostname=pixel-debian
```

Follow the displayed browser authentication link. From the managed workstation,
`ssh debian` uses the pinned VM host key and the workstation's SSH key. This
works only while the VM and its network are running. Resetting the VM changes
its SSH host key; verify the new key on the VM before updating the pin.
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
There is no background timer. The shared desktop deployment aliases `ap` and `fp`
are disabled in this environment.

## Fleet pull

The laptop's `fp` (`fleet-pull`) can trigger `android-terminal-pull.service` through
Tailscale while the VM is awake. Its dedicated key is restricted to that trigger
and to the laptop's Tailscale address; SSH host keys are pinned. The service runs
as the terminal user, uses a lock, refuses a dirty checkout, fast-forwards the
repository and applies this playbook. It has a 45-minute timeout and no timer.
The laptop reports an unreachable phone as optional/offline, but reports a
reachable phone's failed pull as a failure. Lost connection mid-run is not
confirmation of success. Keep SSH password authentication disabled: the VM
user has passwordless sudo.
