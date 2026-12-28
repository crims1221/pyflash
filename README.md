pyflash

A quick, simple, and safe CLI tool for flashing .iso, .img, .xz, and .gz files onto USB drives on Linux, built with Python.
I made this because I wanted a super simple way to create bootable USB sticks straight from the terminal without dealing with heavy GUI apps—and without risking a typo in dd wiping my main hard drive.

OS Support

Linux only. This script calls native Linux tools (lsblk, find, umount, dd, xzcat, and zcat) and writes directly to /dev/ block devices, so it won't work on Windows or macOS. Tested on Fedora, though it should run fine on Ubuntu, Arch, Debian, and most other distros.

What it does

• Blocks internal drives: Parses lsblk JSON output to only show removable whole disks (rm == True and type == "disk"). Your internal drives (sda, nvme0n1) and partitions (sdb1) are filtered out automatically.
• Auto-finds images & drives: Scans /home for .iso, .img, .xz, and .gz files and gives you simple numbered menus for picking your image and USB stick (or lets you paste a custom path).
• Streams compressed images directly: Uses multi-core xzcat and zcat piped straight into dd so you can flash .img.xz or .iso.gz archives without extracting them first.
• Confirmation & auto-unmount: Asks you to confirm before unmounting any active partitions on the USB stick and overwriting the drive.
• Optional SHA256 verification: Reads back the written bytes from the USB stick after flashing and compares checksums against the uncompressed image data to make sure nothing got corrupted.
• No extra dependencies: Uses Python's standard library alongside native Linux tools to copy bytes cleanly and show live progress.

What you need

• A Linux distro
• Python 3.8 or newer
• util-linux, findutils, coreutils, xz, and gzip (already installed by default on pretty much every Linux system)
• sudo access

How to install and run it


Option 1: Install globally (Recommended)

1. Clone the repo and run the install script:bash
git clone https://github.com/crims1221/pyflash.git
cd pyflash
chmod +x install.sh
./install.sh
2. Run pyflash from any folder (it will automatically ask for your sudo password):bash
pyflash

Option 2: Run directly without installing

bash
python3 usb_flasher.py


Heads up

Flashing an image completely overwrites everything on the target USB stick. Double-check your drive selection before confirming.
