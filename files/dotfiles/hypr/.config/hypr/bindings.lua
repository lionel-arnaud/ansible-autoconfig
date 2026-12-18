-- Keep only your personal keybinding overrides here. Add new bindings or
-- unbind defaults before replacing them.

-- See current bindings and descriptions:
--   omarchy menu keybindings --print

-- Reserve Alt+Tab for cycling TUIOS workspaces. Omarchy's workspace cycling
-- remains on Super+Tab / Super+Shift+Tab.
hl.unbind("ALT + TAB")
hl.unbind("ALT + SHIFT + TAB")

-- TUIOS owns Alt+Space for its terminal command launcher. Dictation remains
-- available through the preferred F9 push-to-talk binding below.
hl.unbind("ALT + SPACE")

-- Personal bindings ported from the pre-quattro Hyprland .conf config.
hl.unbind("SUPER + SHIFT + F")
o.rebind("SUPER + SHIFT + E", "File manager", { omarchy = "files" })

o.rebind("SUPER + SHIFT + W", "Editor", { omarchy = "editor" })

-- omacalc has a reproducible bug where the numpad stops sending digits after
-- it opens (floating or tiled, focus forced or not) -- switched to
-- gnome-calculator instead. Omarchy's defaults bind omacalc on three keys:
-- SUPER + SHIFT + C, SUPER + CTRL + Q, and the physical XF86Calculator key.
hl.unbind("SUPER + SHIFT + C")
o.bind("SUPER + SHIFT + C", "Calculator", { launch = "gnome-calculator" })

hl.unbind("SUPER + CTRL + Q")
o.bind("SUPER + CTRL + Q", "Calculator", { launch = "gnome-calculator" })

hl.unbind("XF86Calculator")
o.bind("XF86Calculator", "Calculator", { launch = "gnome-calculator" })

o.window("org.gnome.Calculator", { float = true })
o.window("org.gnome.Calculator", { center = true })

o.bind("SUPER + SHIFT + H", "Email", { launch = "thunderbird" })
o.bind("SUPER + SHIFT + O", "Obsidian", { launch = "obsidian" })

-- Toggle the custom Agents usage panel. The same key opens and closes it.
o.bind("SUPER + SHIFT + A", "Toggle Agents widget", { panel = "omarchy.agents" })

o.bind("SUPER + SHIFT + V", "Speak clipboard", "tts-clip")

hl.unbind("SUPER + SHIFT + S")
o.bind("SUPER + SHIFT + S", "Hyprmon", { tui = "hyprmon" })
o.bind("SUPER + SHIFT + CTRL + S", "External only", "omarchy hyprland monitor internal off")
o.bind("SUPER + SHIFT + ALT + S", "Laptop screen on", "omarchy hyprland monitor internal on")

o.bind("SUPER + SHIFT + ESCAPE", "Suspend", "systemctl suspend")
-- Keep this key for Espanso instead of moving a window to the Quake console.
o.rebind("SUPER + SHIFT + code:49", "Restart Espanso", "espanso restart")

local numpad_workspaces = {
  KP_End = 1,
  KP_Down = 2,
  KP_Next = 3,
  KP_Left = 4,
  KP_Begin = 5,
  KP_Right = 6,
  KP_Home = 7,
  KP_Up = 8,
  KP_Prior = 9,
  KP_Insert = 10,
}

for key, workspace in pairs(numpad_workspaces) do
  o.bind("SUPER + " .. key, "Switch to workspace " .. workspace, hl.dsp.focus({ workspace = tostring(workspace) }))
  o.bind("SUPER + SHIFT + " .. key, "Move window to workspace " .. workspace, hl.dsp.window.move({ workspace = tostring(workspace) }))
end

-- Replacing Super+Ctrl+X keeps dictation from also opening Omarchy's Agents panel.
if o.dictation_installed and o.dictation_installed() then
  o.rebind("SUPER + CTRL + X", "Toggle dictation", "omarchy-dictation toggle")
end

if not o.cmd_missing("voxtype") then
  o.bind_hold("F9", "Start Voxtype (push-to-talk)", "omarchy dictation voxtype start",
    "Stop Voxtype (push-to-talk)", "omarchy dictation voxtype stop")
end

if not o.cmd_missing("superwhisper") then
  local right_alt_keys = { "ALT + Alt_R" }
  local hold = { ignore_mods = true }
  -- Keep Omarchy's AltGr behavior: hold alone to dictate, or chord to type.
  if require("default.hypr.keyboard").altgr() then
    table.insert(right_alt_keys, "ISO_Level3_Shift")
    hold.long_press, hold.non_consuming = true, true
  end

  for _, key in ipairs(right_alt_keys) do
    hl.unbind(key)
    o.bind_hold(key, "Start Superwhisper (push-to-talk)", "omarchy dictation superwhisper start",
      "Stop Superwhisper (push-to-talk)", "omarchy dictation superwhisper stop", hold)
  end
end

-- The CHERRY keyboard has no microphone-mute media key. Keep the laptop's
-- dedicated XF86AudioMicMute binding and give F10 the same Omarchy action.
o.bind("F10", "Mute microphone", "omarchy-audio-input-mute", { locked = true })
