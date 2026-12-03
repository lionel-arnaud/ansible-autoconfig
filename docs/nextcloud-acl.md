# Nextcloud external-storage ACLs

Routine pulls manage only each external mount root's access and default ACL,
and remove the Nextcloud user's access and default entries from the roots of
configured protected paths, which are kept root-owned and mode 0700. This avoids
recursive scans of large storage trees. The root restriction blocks traversal
through that path, but does not erase existing ACLs in its descendants or
protect another hard link or alternate path to those descendants.

Existing directories need their own default ACL to give newly created children
the desired access; a default on the mount root does not retrofit descendants.
Files copied or moved in while preserving permissions may also need repair.
The prior recursive setup established ACLs on the existing tree, but a timed-out
run is not proof every descendant is correct. Test effective access on the
specific affected file and its parent directories as `www-data`, and check
`getfacl` including its effective mask before changing anything.

There is currently no automated recursive repair. If a specific file or import
is inaccessible, diagnose that path before changing its ACLs: check all parent
directories, configured exclusions, alternate paths, nested mounts, symlinks,
and ACL masks. Changing a mask can change effective access for other users and
groups too. Do not recursively grant access to the mount root: it contains
protected paths. Any bulk repair needs a separate exclusion-safe design and
should be tested on a disposable tree before use.
