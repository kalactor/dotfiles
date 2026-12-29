local vars = require("vars")

-- Tag an array of window matches.  With `field`, each entry is a plain string
-- matched against that field; otherwise each entry is already a match table.
local function tagged_rule(tag, matches, field)
    for _, match in ipairs(matches) do
        if field then
            match = { [field] = match }
        end
        hl.window_rule({ match = match, tag = "+" .. tag })
    end
end

-- Define a tag once.  Hyprland requires tag definitions to come after every
-- window that uses them.
local function create_tag(tag, rules)
    local rule = { match = { tag = tag } }
    for key, value in pairs(rules) do
        rule[key] = value
    end
    hl.window_rule(rule)
end

local opaque_tag          = "opaque"
local float_tag           = "float"
local float_50_60_tag     = "float_50_60"
local float_60_70_tag     = "float_60_70"
local float_70_80_tag     = "float_70_80"
local game_tag            = "game"
local xwl_popup_tag       = "xwl_popup"
local system_monitor_tag  = "system_monitor"
local communication_tag   = "communication"

-----------------------
---- Default rules ----
-----------------------

hl.window_rule({
    -- Ignore client maximize requests; Hyprland owns window layout.
    name = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name = "fix-xwayland-drags",
    match = {
        class = "^$",
        title = "^$",
        xwayland = true,
        float = true,
        fullscreen = false,
        pin = false,
    },
    no_focus = true,
})

-- Center every floating window except Xwayland popups, which often position
-- themselves relative to their parent.
hl.window_rule({
    name = "center-floaters",
    match = { float = true, xwayland = false },
    center = true,
})

hl.window_rule({
    name = "move-hyprland-run",
    match = { class = "hyprland-run" },
    move = "20 monitor_h-120",
    float = true,
})

hl.window_rule({
    name = "About Mozilla Firefox",
    match = { title = "^About Mozilla Firefox$" },
    float = true,
    center = true,
})

-- Satty sizes itself to the screenshot, which can cover the whole monitor.
-- Keep the annotation window floating at a comfortable, centered size.
hl.window_rule({
    name = "satty-float",
    match = { class = "^(com\\.gabm\\.satty|satty)$" },
    float = true,
    size = "(monitor_w*0.8) (monitor_h*0.8)",
    center = true,
})

-- Picture-in-picture: float, pin and keep the player's aspect ratio.  The
-- initial move keeps it from jumping before the PiP keybind resizes it.
hl.window_rule({
    name = "picture-in-picture",
    match = { title = "Picture(-| )in(-| )[Pp]icture" },
    move = "(monitor_w*0.98-window_w) (monitor_h*0.97-window_h)",
    pin = true,
    float = true,
    keep_aspect_ratio = true,
})

-- VoiceFlow's recording pill.  It must stay a tiny floating window and must
-- never take focus: otherwise the compositor tiles it and wtype pastes the
-- transcript into the pill instead of the app the user was typing in.
hl.window_rule({
    name = "voiceflow-overlay",
    -- Match the title only: the overlay and Settings share the app class,
    -- and the class changed when the executable was renamed to voiceflow.
    match = { title = "^VoiceFlow Overlay$" },
    float = true,
    pin = true,
    no_focus = true,
    size = "200 44",
    move = "(monitor_w*0.5-window_w*0.5) (monitor_h-window_h-48)",
    border_size = 0,
    no_shadow = true,
    no_anim = true,
    no_blur = true,
    no_dim = true,
    -- Clip the (otherwise rectangular) WebKitGTK surface into the capsule
    -- shape: 22 = half of the 44px overlay height.
    rounding = 22,
    -- The pill never takes focus, so the global inactive_opacity (0.85)
    -- would permanently wash it out / tint the transparent window. The
    -- `override` keywords are required: without them the global
    -- decoration opacity still multiplies over this rule.
    opacity = "1.0 override 1.0 override",
})

-- Android emulator: both the phone window and its transient side panel stay
-- floating above the tiled app.  Neither takes focus on open, so launching the
-- emulator does not interrupt whatever the user is typing in the main app.
-- The panel is owned by the emulator, which keeps it attached when the phone
-- window is moved or resized; only the phone window gets an opening position.
hl.window_rule({
    name = "android-emulator",
    match = { class = "Emulator" },
    float = true,
    no_initial_focus = true,
})

hl.window_rule({
    name = "android-emulator-phone",
    match = { class = "Emulator", title = "Android Emulator.*" },
    -- Leave a 60px strip on the right: 54px panel + 4px gap + 2px margin.
    move = "(monitor_w-window_w-60) 46",
})

---------------------
---- Tagged rules ----
---------------------

-- Apps that should not be transparent.
tagged_rule(opaque_tag, {
    "io[.]github[.]kalactor[.]RiceCenter",
    "mpv",
    "swayimg",
    "satty",
    "com\\.gabm\\.satty",
    "gimp",
    "krita",
    "inkscape",
    "darktable",
    "blender",
    "godot",
    "kdenlive",
    "shotcut",
    "obs",
}, "class")

-- Floating apps.
tagged_rule(float_tag, {
    "swayimg",
    "blueman-manager",
    "nm-connection-editor",
    "file-roller",
    "yad",
    "zenity",
}, "class")
tagged_rule(float_tag, {
    "File (Operation|Upload)( Progress)?",
    ".* Properties",
    'Rename ".*"',
}, "title")

-- Monitor-relative sized floaters.
tagged_rule(float_60_70_tag, {
    "(Select|Open)( a)? (File|Folder)(s)?",
    "Save As",
    "File Upload",
}, "title")
tagged_rule(float_60_70_tag, {
    "pavucontrol|org.pulseaudio.pavucontrol|com.saivert.pwvucontrol",
    "xdg-desktop-portal-gtk",
}, "class")

tagged_rule(float_70_80_tag, {
    "io[.]github[.]kalactor[.]RiceCenter",
    "org.gnome.Settings|gnome-control-center",
}, "class")

tagged_rule(float_50_60_tag, {
    "nwg-look",
    "system-config-printer",
}, "class")

-- Games get opaque windows, immediate tearing and no idle inhibition.
tagged_rule(game_tag, {
    "steam_app_[0-9]+",
    "steam_app_default",
    "gamescope",
}, "class")

-- Xwayland popups are tiny and should not inherit blur or shadows.
tagged_rule(xwl_popup_tag, {
    { xwayland = true, title = "win[0-9]+" },
    { xwayland = true, title = "", class = "", initial_title = "", initial_class = "" },
})

-- Special workspaces.
tagged_rule(system_monitor_tag, { "btop" }, "class")
tagged_rule(communication_tag, {
    "Telegram",
    "telegram",
    "org.telegram.desktop",
    "discord",
    "vesktop",
    "equibop",
    "whatsapp",
}, "class")

-------------------------
---- Tag definitions ----
-------------------------

create_tag(opaque_tag, { opaque = true })
create_tag(float_tag, { float = true })
create_tag(float_50_60_tag, { float = true, size = "(monitor_w*0.5) (monitor_h*0.6)", center = true })
create_tag(float_60_70_tag, { float = true, size = "(monitor_w*0.6) (monitor_h*0.7)", center = true })
create_tag(float_70_80_tag, { float = true, size = "(monitor_w*0.7) (monitor_h*0.8)", center = true })
create_tag(game_tag, { opaque = true, immediate = true, idle_inhibit = "always" })
create_tag(xwl_popup_tag, {
    no_dim = true,
    no_shadow = true,
    no_blur = true,
    opaque = true,
    rounding = math.min(10, vars.rounding),
})
create_tag(system_monitor_tag, { workspace = "special:sysmon" })
create_tag(communication_tag, { workspace = "special:communication" })

-------------------------
---- Workspace rules ----
-------------------------

hl.workspace_rule({ workspace = "w[tv1]s[false]", gaps_out = vars.single_window_gaps_out })
hl.workspace_rule({ workspace = "f[1]s[false]", gaps_out = vars.single_window_gaps_out })

---------------------
---- Layer rules ----
---------------------

hl.layer_rule({ name = "rofi-blur", match = { namespace = "^rofi$" }, blur = true })
hl.layer_rule({ name = "swaync-blur", match = { namespace = "^swaync" }, blur = true })
-- wlogout 1.2.x uses the "logout_dialog" layer namespace.
hl.layer_rule({ name = "wlogout-blur", match = { namespace = "^logout_dialog$" }, blur = true })
hl.layer_rule({ name = "wlogout-animation", match = { namespace = "^logout_dialog$" }, animation = "fade" })
hl.layer_rule({ name = "overview-animation", match = { namespace = "^rice-overview$" }, animation = "fade" })
