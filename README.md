# Homebrew tap for hex

[hex](https://github.com/Garemat/hex): a terminal for running many AI agent
sessions at once.

```sh
brew install --cask garemat/tap/hex
```

Works on macOS (Apple silicon) and Linux (x86_64). `brew upgrade` keeps it
current: the cask follows hex's latest release, checked every hour.

On Linux the AppImage is unpacked into Homebrew's prefix, `hex` is linked
onto your PATH, and a menu entry and icon go in `~/.local/share`.
