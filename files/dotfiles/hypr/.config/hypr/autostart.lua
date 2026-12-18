-- Extra autostart processes.
-- o.launch_on_start("my-service")

hl.on("hyprland.start", function()
	-- The focused monitor owns its own block of workspace IDs. Use Omarchy's
	-- slot mapping so these apps follow the number-row workspace shortcuts.
	local monitor = hl.get_active_monitor()
	local workspaces = require("default.hypr.monitor-workspaces")
	local function launch_on_slot(slot, command, launcher)
		local id = monitor and workspaces.workspace_id(monitor, slot) or slot
		hl.exec_cmd(launcher and launcher .. command or o.launch(command), { workspace = id .. " silent" })
	end

	-- In-place UWSM scopes keep these launches in Hyprland's
	-- workspace-tagged process tree. Start Kitty independently so it
	-- doesn't hand the window off to another Kitty process.
	local scope = "uwsm app -t scope -- "
	launch_on_slot(1, "kitty --single-instance=no tuios attach -c Default", scope)
	launch_on_slot(2, '"$(omarchy-cmd-default-browser)"', scope)
	launch_on_slot(3, "beeper")
	launch_on_slot(4, "chatgpt", scope)
	launch_on_slot(6, "folio")
	launch_on_slot(5, "obsidian")
	-- Google Drive is mounted by the rclone-gdrive-mount systemd user service
	-- (roles/workstation/tasks/rclone_gdrive.yml), not launched here. Running
	-- both raced for the same mountpoint and crash-looped the systemd unit.
	hl.exec_cmd(o.launch('bash "$HOME/serverannah_mount.sh"'))
	-- Freebox is likewise owned by freebox-mount.service. Starting its script
	-- here would race systemd for the FUSE mountpoint.
	-- Only the tray indicator is launched here. kdeconnectd is already started by
	-- /etc/xdg/autostart/org.kde.kdeconnect.daemon.desktop (uwsm turns XDG
	-- autostart entries into app-org.kde.kdeconnect.daemon@autostart.service).
	-- Launching it a second time raced the first instance for UDP/TCP 1716 and
	-- left a half-initialised daemon that could not discover devices.
	hl.exec_cmd(o.launch("kdeconnect-indicator"))
end)
