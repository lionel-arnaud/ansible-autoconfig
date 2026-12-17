# Notifications: what to expect on your phone

Managed jobs publish to [ntfy](https://ntfy.sh/) on hosts where the notifier is
enabled. Routine successful pulls and backups are quiet. A failed monitored
systemd job sends a high-priority message headed `<hostname>: <unit> failed`
with a short excerpt from the failed job's journal.

## What sends an alert?

| Message or source | What it means |
|---|---|
| `autoconfig-pull.service failed` | The host's Ansible pull failed or exceeded its time limit. Fix the error in the journal and [check the next deployment](updates.md#check-what-deployed). |
| Backup unit failed | A monitored backup job failed. An archive may already exist if a later step failed. Check the failing step and the [backup inventory](serverannah-storage-backups.md). |
| `Disk warning`, `Disk critical`, or `Disk recovered` | An hourly check of a configured filesystem changed state. Default thresholds are 80% and 90%; a missing mount or unreadable usage also counts as critical. Recovery means the mount is present and below the warning threshold. |
| `ScreenGuard update ready` or `TUIOS update ready` | Serverannah opened a PR. The link in the message shows the proposal; it may still need to pass checks, merge and deploy. Updater job failures are reported separately. |
| Private service failure or recovery from the Pi | The [ScreenGuard checks](../README.md#private-service-monitoring-from-raspi) failed twice in a row or are responding again. |
| Uptime Kuma | A monitor with ntfy enabled changed status or issued a configured certificate reminder. Check the named monitor at [status.dinnizer.com](https://status.dinnizer.com/). |

`fp` also shows a local desktop notification with the overall fleet result.
The Pi's trading notifications and desktop TUIOS session notifications are
separate from these systemd alerts.

## Subscribe and test

1. On the host you want to monitor, read the topic privately with
   `sudo cat /etc/ansible/secrets/notify-topic`. In the ntfy app, subscribe to
   that topic on `https://ntfy.sh` unless the host uses another `notify_base_url`.
   Subscribe to each distinct topic you need. Savannarchome has its own topic;
   Kidsbook is set up to use Serverannah's topic when that topic has been seeded
   on Kidsbook. The hostname in the alert identifies the sender.
2. On the same host, send a harmless test:

   ```sh
   sudo /usr/local/sbin/autoconfig-notify "Test notification" default "Checking phone delivery"
   ```

3. Check that the message appears in the app. Treat the topic name and full
   subscription URL like a password: anyone with the topic can read or publish
   messages on the public relay.

## Find the error or a missing alert

Run these commands on the host named in the message. Substitute the failed
unit from the alert for `autoconfig-pull.service`:

```sh
sudo journalctl -u autoconfig-pull.service -n 100 --no-pager
sudo journalctl -t autoconfig-notify -n 50 --no-pager
```

The first log explains the job failure. The second shows notification attempts
and HTTP delivery errors. If the helper has no readable, nonempty topic file,
it logs locally and skips delivery. If the message is in the app but there was
no phone banner, check the app's notification permissions.

Silence is also possible when a timer never fires, a host is off, or its
network connection is down. The [pull heartbeat](../README.md#dead-mans-switch)
can detect missed runs once configured. Use an external watcher if you also
want an alert when Serverannah, which hosts Uptime Kuma, is unreachable.
