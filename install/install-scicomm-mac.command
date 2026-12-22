#!/bin/bash
# scicomm studio: installer for macOS. Double-click it (the first time: right-click, Open);
# run it again to update. It installs uv (https://docs.astral.sh/uv/), which brings
# its own Python, then scicomm with its web interface, and puts "scicomm studio" on the desktop.
set -e
echo
echo "  Installing scicomm studio. The first time takes a few minutes."
echo
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
# First with the versions scicomm was tested with; if that fails, with the latest ones.
tested="$(mktemp -d)/constraints.txt"
install_tested() {
  curl -fsSL -o "$tested" https://raw.githubusercontent.com/pablosancheznunez/scicomm-py/main/install/constraints.txt &&
    uv tool install --upgrade --python 3.12 --constraints "$tested" "scicomm[app]"
}
if ! install_tested && ! uv tool install --upgrade --python 3.12 "scicomm[app]"; then
  echo
  echo "  Installation failed. Check the internet connection and try again."
  read -r -p "  Press Enter to close "
  exit 1
fi
launcher="$HOME/Desktop/scicomm studio.command"
cat > "$launcher" <<'EOS'
#!/bin/bash
echo
echo "  scicomm studio opens in your browser. Keep this window open while you use it."
echo
cd "$HOME/Documents" 2>/dev/null || cd "$HOME"
exec "$HOME/.local/bin/scicomm" app
EOS
chmod +x "$launcher"
echo
echo "  Done. \"scicomm studio\" is on your desktop. It opens now."
echo
open "$launcher"
