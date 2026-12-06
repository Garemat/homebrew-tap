# Written by scripts/update.py from hex's latest release; edit that, not this.
cask "hex" do
  version "0.2.2"
  sha256 arm:          "946481541ad8cd98b65cebcde7daaa4bcfff800b90ce2605031f2f640aa10e76",
         x86_64_linux: "c7f43ebb8f0d73fcc4852b9854188f05b46ed695463179ece8d67dbdd7264d4f"

  on_macos do
    url "https://github.com/Garemat/hex/releases/download/v#{version}/hex_#{version}_aarch64.dmg"

    depends_on arch: :arm64

    app "hex.app"
  end
  on_linux do
    url "https://github.com/Garemat/hex/releases/download/v#{version}/hex_#{version}_amd64.AppImage"

    depends_on arch: :x86_64

    binary "squashfs-root/hex-launch", target: "hex"
    artifact "squashfs-root/hex-menu.desktop",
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
      # AppRun finds its files beside itself, so Homebrew's link runs it
      # through this script rather than directly.
      run "/bin/sh", args: ["-c", 'printf "#!/bin/sh\nexec \"%s/AppRun\" \"\$@\"\n" "$1" > "$1/hex-launch"',
                            "sh", "{{staged_path}}/squashfs-root"]
      set_permissions "squashfs-root/hex-launch", "+x", recursive: false
      # The menu entry starts hex through Homebrew's link, so it survives
      # upgrades. A copy: AppRun reads the bundled hex.desktop to find hex.
      run "/bin/sh", args: ["-c", 'sed "s|^Exec=.*|Exec=$2|" "$1/hex.desktop" > "$1/hex-menu.desktop"',
                            "sh", "{{staged_path}}/squashfs-root", "{{HOMEBREW_PREFIX}}/bin/hex"]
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
