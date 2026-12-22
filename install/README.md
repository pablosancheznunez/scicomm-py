# Installers

Double-click installers for people who do not program. Each one installs
`scicomm[app]` from PyPI in a folder of its own, puts **scicomm studio** on the desktop
and opens it. On Windows it uses the official Python from python.org (signed,
so Smart App Control lets it run), installing it with winget if there is none;
on macOS it uses [uv](https://docs.astral.sh/uv/), which brings its own Python. Running it again updates to the latest release. The versions of the other packages come from `constraints.txt`, which the tests run against. They are attached to
every GitHub release, and the documentation links to the latest ones.

* `install-scicomm-windows.bat`: Windows 10 or 11. If Windows warns about an
  unknown publisher, choose *More info*, then *Run anyway*.
* `install-scicomm-mac.command`: macOS. The first time, right-click it and
  choose *Open*, because it is not signed.

To remove it: on Windows, delete the folder `%LOCALAPPDATA%\scicomm-studio`; on macOS,
run `uv tool uninstall scicomm`. Then delete the desktop shortcut.
