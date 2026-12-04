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

# One platform: its sha256 goes in its block. Both: one sha256 stanza at
# the top, keyed by platform (brew style wants that).
shas = {k: sha256(assets[a]) for k, a in (("arm", mac), ("x86_64_linux", linux)) if a in assets}
nested = len(shas) == 1


def own_sha(key):
    return f'    sha256 "{shas[key]}"\n\n' if nested else ""


blocks = []
if mac in assets:
    blocks.append(f'''  on_macos do
{own_sha("arm")}    url "https://github.com/{REPO}/releases/download/v#{{version}}/hex_#{{version}}_aarch64.dmg"

    depends_on arch: :arm64

    app "hex.app"
  end''')
if linux in assets:
    blocks.append(f'''  on_linux do
{own_sha("x86_64_linux")}    url "https://github.com/{REPO}/releases/download/v#{{version}}/hex_#{{version}}_amd64.AppImage"

    depends_on arch: :x86_64

    binary "squashfs-root/hex-launch", target: "hex"
    artifact "squashfs-root/hex-menu.desktop",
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
      # AppRun finds its files beside itself, so Homebrew's link runs it
      # through this script rather than directly.
      run "/bin/sh", args: ["-c", 'printf "#!/bin/sh\\nexec \\"%s/AppRun\\" \\"\\$@\\"\\n" "$1" > "$1/hex-launch"',
                            "sh", "{{{{staged_path}}}}/squashfs-root"]
      set_permissions "squashfs-root/hex-launch", "+x", recursive: false
      # The menu entry starts hex through Homebrew's link, so it survives
      # upgrades. A copy: AppRun reads the bundled hex.desktop to find hex.
      run "/bin/sh", args: ["-c", 'sed "s|^Exec=.*|Exec=$2|" "$1/hex.desktop" > "$1/hex-menu.desktop"',
                            "sh", "{{{{staged_path}}}}/squashfs-root", "{{{{HOMEBREW_PREFIX}}}}/bin/hex"]
    end
  end''')
if not blocks:
    sys.exit(f"v{version} has no macOS or Linux installer yet")

top_sha = "" if nested else (
    "  sha256 " + ",\n         ".join(f'{k + ":":<14}"{v}"' for k, v in shas.items()) + "\n"
)
text = f'''# Written by scripts/update.py from hex's latest release; edit that, not this.
cask "hex" do
  version "{version}"
{top_sha}
{chr(10).join(blocks)}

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
