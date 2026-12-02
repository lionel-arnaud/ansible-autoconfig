# Android Linux Terminal

This configures the Debian VM inside Android's built-in Terminal, not Android
itself. It runs locally as the VM user and uses sudo only for Debian packages.
It installs Bash helpers, zoxide, Starship and a small set of supporting tools.
The shared Starship theme uses Nerd Font glyphs; rendering depends on the
Terminal app's font support.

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
