pyflash

A quick, simple, and safe CLI tool for flashing .iso and .img files onto USB drives on Linux, built with Python.
I made this because I wanted a super simple way to create bootable USB sticks straight from the terminal without dealing with heavy GUI apps—and without risking a typo in dd wiping my main hard drive.

OS Support

Linux only. This script calls native Linux tools (lsblk, find, umount, and dd) and writes directly to /dev/ block devices, so it won't work on Windows or macOS. Tested on Fedora, though it should run fine on Ubuntu, Arch, Debian, and most other distros.

What it does

• Blocks internal drives: Parses lsblk JSON output to only show removable whole disks (rm == True and type == "disk"). Your internal drives (sda, nvme0n1) and partitions (sdb1) are filtered out automatically.
• Auto-finds images & drives: Scans /home for .iso and .img files and gives you simple numbered menus for picking your image and USB stick (or lets you paste a custom path).
• Confirmation & auto-unmount: Asks you to confirm before unmounting any active partitions on the USB stick and overwriting the drive.
• Optional SHA256 verification: Can read back the written bytes from the USB stick after flashing and compare checksums against the original file to make sure nothing got corrupted.
• No extra dependencies: Uses Python's standard library alongside dd (bs=4M, oflag=sync) to copy bytes cleanly and show live progress.

What you need

• A Linux distro
• Python 3.8 or newer
• util-linux, findutils, and coreutils (already installed by default on pretty much every Linux system)
• sudo access

How to install and run it


Option 1: Install globally (Recommended)

1. Clone the repo and run the install script:bash
git clone https://github.com/crims1221/pyflash.git
cd pyflash
chmod +x install.sh
./install.sh
Use code with caution.
2. Run pyflash from any folder (it will automatically ask for your sudo password):bash
pyflash
Use code with caution.

Option 2: Run directly without installing

bash
python3 usb_flasher.py
Use code with caution.

Heads up

Flashing an image completely overwrites everything on the target USB stick. Double-check your drive selection before confirming.
