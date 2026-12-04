# Written by scripts/update.py from hex's latest release; edit that, not this.
cask "hex" do
  version "0.2.1"

  on_macos do
    sha256 "55408ae5d8f2b3f051d0f3aa8abec8ffe8541582e3edc98764dc51241429c566"

    url "https://github.com/Garemat/hex/releases/download/v#{version}/hex_#{version}_aarch64.dmg"

    depends_on arch: :arm64

    app "hex.app"
  end

  on_linux do
    sha256 "4f729e729efe06b8cfc38536d0793534a9f095b5ce47782487247c89334fba88"

    url "https://github.com/Garemat/hex/releases/download/v#{version}/hex_#{version}_amd64.AppImage"

    depends_on arch: :x86_64

    binary "squashfs-root/AppRun", target: "hex"
    artifact "squashfs-root/hex.desktop",
             target: "#{Dir.home}/.local/share/applications/hex.desktop"
    artifact "squashfs-root/usr/share/icons/hicolor/128x128/apps/hex.png",
             target: "#{Dir.home}/.local/share/icons/hex.png"

    preflight_steps do
      set_permissions "hex_{{version}}_amd64.AppImage", "+x", recursive: false
      run "hex_{{version}}_amd64.AppImage", args: ["--appimage-extract"],
                                            base: :staged_path, chdir: "{{staged_path}}"
      remove "hex_{{version}}_amd64.AppImage"
      mkdir_p ".local/share/applications", base: :home
      mkdir_p ".local/share/icons", base: :home
      # Start hex through Homebrew's link, so the menu entry survives upgrades.
      run "/bin/sed", args: ["-i", "s|^Exec=.*|Exec={{HOMEBREW_PREFIX}}/bin/hex|",
                             "{{staged_path}}/squashfs-root/hex.desktop"]
    end
  end

  name "hex"
  desc "Terminal for running many AI agent sessions at once"
  homepage "https://github.com/Garemat/hex"

  livecheck do
    url :url
    strategy :github_latest
  end

  zap trash: [
    "~/.config/hex",
    "~/.local/share/hex",
  ]
end
