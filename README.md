
pyflash

https://github.com/user-attachments/assets/65013096-0546-40ad-aad5-f58f3d13a99e


A lightweight, safety-focused terminal tool for writing .iso, .img, .xz, and .gz disk images to USB drives on Linux.
Built in Python using only the standard library and native system utilities, pyflash eliminates dd typos while adding compressed streaming, hardware-level verification, and one-command drive restoration.

Platform Support

Linux only. Interacts directly with /dev/ block devices via native Linux utilities (lsblk, dd, blockdev, wipefs, mkfs.vfat, xzcat, zcat, and udisksctl). Tested on Fedora and compatible with Ubuntu, Debian, Arch, and other major distributions.

Key Features

• Internal Drive Protection: Filters lsblk JSON output to allow only removable whole physical disks, automatically blocking internal system drives and individual partitions.
• Automatic Discovery: Scans /home for supported image files and detects plugged-in USB drives via numbered interactive menus, or accepts direct paths via CLI flags.
• Direct Compressed Streaming: Pipes multi-core xzcat and zcat output straight into dd (conv=fsync) so .xz and .gz archives flash without extracting to disk first.
• Pre-Flash & Hardware Post-Flash Verification: Checks downloads against either a raw SHA256 string or a SHA256SUMS file (--sha256), flushes the kernel page cache (blockdev --flushbufs), and reads back physical USB bytes (--verify).
• Drive Restoration (--restore): Wipes leftover ISO partition tables (wipefs -a) and formats USB sticks back to standard FAT32 storage (mkfs.vfat).
• Safe Unmounting & Eject: Unmounts active partitions before writing and optionally powers down the USB port via udisksctl when finished.

Requirements

• Linux with sudo access
• Python 3.8+
• Standard system packages: util-linux, coreutils, findutils, dosfstools, xz, gzip, and udisks2 (optional, for safe power-off)

Installation & Usage


Global Install (Recommended)

git clone https://github.com
cd pyflash
chmod +x install.sh
./install.sh
pyflash
Use code with caution.

Run Directly

python3 usb_flasher.py
