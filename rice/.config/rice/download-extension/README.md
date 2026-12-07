# Rice Downloads extension

A tiny extension that forwards download progress to the Waybar
`custom/downloads` module through the `com.rice.downloads` native host.

The install helper copies these files to
`~/.local/share/rice/download-extension/` and writes the native messaging
manifests:

```bash
rice-downloads-install          # install / refresh
rice-downloads-install --check  # show where everything lives
rice-downloads-install --uninstall
```

Then load the unpacked extension once per browser:

- **Chrome**: open `chrome://extensions`, enable *Developer mode*, choose
  *Load unpacked* and select
  `~/.local/share/rice/download-extension/chrome`.
- **Firefox**: open `about:debugging#/runtime/this-firefox`, choose
  *Load Temporary Add-on* and select
  `~/.local/share/rice/download-extension/firefox/manifest.json`.
  Firefox forgets temporary add-ons when it restarts; load it again after a
  restart or sign the extension for a permanent install.

The Chrome manifest carries a fixed public `key`, so the extension ID stays
the same no matter where the folder lives. That is what lets the native host
manifest allow it. No private key is stored here.

Downloads started in private/incognito windows are only visible when the
extension is explicitly allowed to run in those windows. The module is for
normal browsing sessions.
