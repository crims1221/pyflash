# pyflash

![pyflash demo](assets/demo.gif)

A lightweight, safety-focused terminal tool for writing `.iso`, `.img`, `.xz`, and `.gz` disk images to USB drives on Linux.

Built in Python using only the standard library and native system utilities, pyflash eliminates `dd` typos while adding compressed streaming, post-flash verification, and one-command drive restoration.

## Platform Support

Linux only. pyflash works directly with `/dev/` block devices using native Linux utilities (`lsblk`, `dd`, `blockdev`, `wipefs`, `mkfs.vfat`, `xzcat`, `zcat`, and `udisksctl`).

Tested on Fedora. It should also work on Ubuntu, Debian, Arch, and most other major distributions.

## Key Features

- **Internal Drive Protection:** Filters `lsblk` output to allow only whole, removable disks, so non-removable system drives and individual partitions can't be selected.
- **Automatic Discovery:** Scans `/home` for supported image files and detects plugged-in USB drives via numbered interactive menus, or accepts direct paths via CLI flags.
- **Direct Compressed Streaming:** Pipes `xzcat` and `zcat` output straight into `dd`, so `.xz` and `.gz` images flash without being extracted to disk first.
- **Size Check:** Refuses uncompressed images that are too big for the drive before anything is written.
- **Pre-Flash Verification (`--sha256`):** Checks downloads against a SHA256 hash or a checksum file, including Ubuntu-style `SHA256SUMS` and Fedora-style `CHECKSUM` files.
- **Post-Flash Verification (`--verify`):** Flushes the kernel cache, then reads the data back from the USB drive and compares it with the image.
- **Drive Restoration (`--restore`):** Wipes leftover ISO signatures and formats the USB drive back to standard FAT32 storage.
- **Safe Unmounting & Eject:** Unmounts the drive and its partitions before writing, and optionally powers it off with `udisksctl` when finished.

## Requirements

- Linux with `sudo` access
- Python 3.8+
- Standard system packages: `util-linux`, `coreutils`, `findutils`, `dosfstools`, `xz`, and `gzip`
- `udisks2` (optional, for safe power-off)

## Installation & Usage

### Global Install (Recommended)

```bash
git clone https://github.com/crims1221/pyflash.git
cd pyflash
chmod +x install.sh
./install.sh
pyflash
```

### Run Directly

From inside the `pyflash` folder:

```bash
python3 usb_flasher.py
```

## License

[MIT](LICENSE)