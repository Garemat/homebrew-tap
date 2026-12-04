#!/usr/bin/env python3
"""Rewrite Casks/hex.rb from hex's latest published release.

Run by .github/workflows/update.yml. Needs `gh` (signed in, or GH_TOKEN).
A platform whose installer isn't in the release yet is left out of the
cask until it is.
"""
import hashlib, json, subprocess, sys, urllib.request
from pathlib import Path

REPO = "Garemat/hex"
CASK = Path(__file__).resolve().parent.parent / "Casks" / "hex.rb"


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def sha256(url):
    h = hashlib.sha256()
    with urllib.request.urlopen(url) as r:
        for chunk in iter(lambda: r.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


release = json.loads(gh("api", f"repos/{REPO}/releases/latest"))
version = release["tag_name"].removeprefix("v")
assets = {a["name"]: a["browser_download_url"] for a in release["assets"]}
mac = f"hex_{version}_aarch64.dmg"
linux = f"hex_{version}_amd64.AppImage"

blocks = []
if mac in assets:
    blocks.append(f'''  on_macos do
    sha256 "{sha256(assets[mac])}"

    url "https://github.com/{REPO}/releases/download/v#{{version}}/hex_#{{version}}_aarch64.dmg"

    depends_on arch: :arm64

    app "hex.app"
  end''')
if linux in assets:
    blocks.append(f'''  on_linux do
    sha256 "{sha256(assets[linux])}"

    url "https://github.com/{REPO}/releases/download/v#{{version}}/hex_#{{version}}_amd64.AppImage"

    depends_on arch: :x86_64

    binary "squashfs-root/AppRun", target: "hex"
    artifact "squashfs-root/hex.desktop",
             target: "#{{Dir.home}}/.local/share/applications/hex.desktop"
    artifact "squashfs-root/usr/share/icons/hicolor/128x128/apps/hex.png",
             target: "#{{Dir.home}}/.local/share/icons/hex.png"

    preflight_steps do
      set_permissions "hex_{{{{version}}}}_amd64.AppImage", "+x", recursive: false
      run "hex_{{{{version}}}}_amd64.AppImage", args: ["--appimage-extract"],
                                            base: :staged_path, chdir: "{{{{staged_path}}}}"
      remove "hex_{{{{version}}}}_amd64.AppImage"
      mkdir_p ".local/share/applications", base: :home
      mkdir_p ".local/share/icons", base: :home
      # Start hex through Homebrew's link, so the menu entry survives upgrades.
      run "/bin/sed", args: ["-i", "s|^Exec=.*|Exec={{{{HOMEBREW_PREFIX}}}}/bin/hex|",
                             "{{{{staged_path}}}}/squashfs-root/hex.desktop"]
    end
  end''')
if not blocks:
    sys.exit(f"v{version} has no macOS or Linux installer yet")

text = f'''# Written by scripts/update.py from hex's latest release; edit that, not this.
cask "hex" do
  version "{version}"

{(chr(10) + chr(10)).join(blocks)}

  name "hex"
  desc "Terminal for running many AI agent sessions at once"
  homepage "https://github.com/{REPO}"

  livecheck do
    url :url
    strategy :github_latest
  end

  zap trash: [
    "~/.config/hex",
    "~/.local/share/hex",
  ]
end
'''
old = CASK.read_text() if CASK.exists() else ""
if text != old:
    CASK.write_text(text)
    print(f"hex.rb now at v{version}")
else:
    print(f"hex.rb already at v{version}")
