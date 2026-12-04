# Excalidraw guest access

`draw.dinnizer.com` accepts the Authelia administrator and the five Excalidraw
guest logins, `guest-01` through `guest-05`. Guest accounts are restricted to
Excalidraw. They can create rooms, and the full room invite link is still
needed to join an existing room.

Run the guest account manager on `serverannah`:

```sh
ssh -t serverannah sudo /usr/local/sbin/excalidraw-guests list
ssh -t serverannah sudo /usr/local/sbin/excalidraw-guests show guest-01
ssh -t serverannah sudo /usr/local/sbin/excalidraw-guests revoke guest-01
ssh -t serverannah sudo /usr/local/sbin/excalidraw-guests issue guest-01
```

`show` prints the current credential. `revoke` disables the account, and
`issue` gives a revoked account a fresh password. `issue` returns the existing
password if the account is already active. Passwords are generated on the
server and kept in the root-only Authelia secrets directory. Revocation
survives scheduled Ansible runs.

Share the guest credential separately from the invite link. If Authelia sends
a signed-out guest back to the blank editor after login, have them reopen the
original invite link in the same browser. Revocation denies later requests and
reconnects; it does not close an already established collaboration WebSocket.
