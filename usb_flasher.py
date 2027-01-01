#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import subprocess
import sys
import shutil


def require_tool(tool_name, pkg_hint=''):
    if shutil.which(tool_name) is None:
        hint = f' (install {pkg_hint})' if pkg_hint else ''
        print(f"ERROR: Required tool '{tool_name}' is not installed{hint}.")
        sys.exit(1)


# Run lsblk command and capture the output
def get_safe_drives():
    require_tool('lsblk', 'util-linux')
    result = subprocess.run(
        ['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,RM,MODEL'],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print('ERROR: Failed to list block devices with lsblk.')
        sys.exit(1)

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        print('ERROR: Could not parse output from lsblk.')
        sys.exit(1)

    safe_drives = []
    for device in data.get('blockdevices', []):
        if device.get('rm') in (True,1,'1') and device.get('type') == 'disk':
            safe_drives.append(device)

    return safe_drives


def select_drive(safe_drives):
    print('\n--- Available USB Drives ---')
    for index, device in enumerate(safe_drives, start=1):
        print(
            f"[{index}] /dev/{device['name']} | Size: {device['size']} | Model:"
            f" {device.get('model')}"
        )

    drive_choice = input('Select USB drive number: ').strip()

    # Check if index is listed
    if (
        not drive_choice.isdigit()
        or int(drive_choice) < 1
        or int(drive_choice) > len(safe_drives)
    ):
        print('ERROR: Invalid drive selection. Aborting!')
        sys.exit(1)

    return safe_drives[int(drive_choice) - 1]


def find_images():
    # Search /home for .iso, .img, .xz, and .gz files
    find_iso_files = subprocess.run(
        [
            'find',
            '/home',
            '-maxdepth',
            '3',
            '-name',
            '.*',
            '-prune',
            '-o',
            '-type',
            'f',
            '(',
            '-iname',
            '*.iso',
            '-o',
            '-iname',
            '*.img',
            '-o',
            '-iname',
            '*.xz',
            '-o',
            '-iname',
            '*.gz',
            ')',
            '-print',
        ],
        stdout=subprocess.PIPE,
        text=True,
        stderr=subprocess.DEVNULL,
    )
    return find_iso_files.stdout.splitlines()


def select_image(iso_list):
    print('\n--- Found Image Files (.iso / .img / .xz / .gz) ---')
    if iso_list:
        for index, path in enumerate(iso_list, start=1):
            print(f'[{index}] {path}')
    else:
        print('No supported image files found in /home.')

    iso_choice = input('\nSelect image number (or paste full path): ').strip()

    if iso_choice.isdigit() and 1 <= int(iso_choice) <= len(iso_list):
        iso_file = iso_list[int(iso_choice) - 1]
    else:
        iso_file = os.path.expanduser(iso_choice.strip("'\""))

    if not os.path.isfile(iso_file):
        print(f"ERROR: Cannot find image file '{iso_file}'. Aborting!")
        sys.exit(1)

    return iso_file


def unmount_partitions(selected_device):
    require_tool('umount', 'util-linux')
    for child in [selected_device,*selected_device.get('children', [])]:
        part_path = f"/dev/{child['name']}"
        res = subprocess.run(['umount', part_path], capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C',})

        if res.returncode != 0 and 'not mounted' not in res.stderr.lower():
            print(f"ERROR: Failed to unmount {part_path}: {res.stderr.strip()}")
            sys.exit(1)
        kind = 'drive' if child is selected_device else 'partition'
        print(f"Ensuring {kind} '{child['name']}' is unmounted")

def restore_drive(target_dev):
    require_tool('wipefs', 'util-linux')
    require_tool('mkfs.vfat', 'dosfstools')
    print(f"\nWiping old signatures on {target_dev}...")
    wipe_result = subprocess.run(['wipefs', '-a', target_dev])
    if wipe_result.returncode != 0:
        print(f"\nERROR: Failed to wipe drive signatures!")
        sys.exit(1)

    print(f"Formatting {target_dev} as FAT32...")
    format_result = subprocess.run(['mkfs.vfat', '-F', '32',
     '-I' ,
     '-n',
     'PYFLASH',
     target_dev])

    if format_result.returncode != 0:
        print("\nERROR: Failed to format drive!")
        sys.exit(1)

    print(f"\nSUCCESS: {target_dev} has been restored to normal FAT32 storage!")


def finish_device(target_dev):
    subprocess.run(['sync'])
    if shutil.which('udisksctl'):
        eject = input('\nSafely power off USB drive now? (y/N): ').strip().lower()
        if eject in ('y', 'yes'):
            res = subprocess.run(['udisksctl', 'power-off', '-b', target_dev], capture_output=True, text=True)

            if res.returncode == 0:
                print(f'SUCCESS: {target_dev} is powered off and safe to remove.')
            else:
                print(f'Note: Could not power off drive ({res.stderr.strip()}), but sync is complete')

def check_image_fits(iso_file,target_dev):
    image_size = os.path.getsize(iso_file)
    if image_size == 0:
        print(f"ERROR: '{iso_file}' is empty. Aborting!")
        sys.exit(1)


    if iso_file.lower().endswith(('.xz', '.gz')):
        return

    require_tool('blockdev', 'util-linux')
    res = subprocess.run(['blockdev', '--getsize64', target_dev], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"ERROR: Could not read the size of {target_dev}: {res.stderr.strip()}")
        sys.exit(1)

    drive_size = int(res.stdout)
    if image_size > drive_size:
        print(
            f"ERROR: Image is too big for {target_dev}"
            f" ({image_size / 1e9:.2f} GB image, {drive_size / 1e9:.2f} GB drive). Nothing was written."
        )
        sys.exit(1)

def flash_image(iso_file, target_dev):
    require_tool('dd', 'coreutils')
    lower_name = iso_file.lower()

    # Check if the image is compressed
    if lower_name.endswith('.xz'):
        decompressor = ['xzcat', '-T0', iso_file]
    elif lower_name.endswith('.gz'):
        decompressor = ['zcat', iso_file]
    else:
        decompressor = None

    # Stream compressed image into dd, otherwise flash directly
    if decompressor is not None:
        print(f'\nStreaming compressed image {iso_file} -> {target_dev}...')
        decomp_proc = subprocess.Popen(decompressor, stdout=subprocess.PIPE)
        dd_proc = subprocess.Popen(
            [
                'dd',
                f'of={target_dev}',
                'bs=4M',
                'status=progress',
                'conv=fsync',
            ],
            stdin=decomp_proc.stdout,
        )

        if decomp_proc.stdout:
            decomp_proc.stdout.close()

        dd_returncode = dd_proc.wait()
        decomp_returncode = decomp_proc.wait()

        if dd_returncode != 0 or decomp_returncode != 0:
            print('\nERROR: Compressed flashing failed!')
            sys.exit(1)
    else:
        print(f'\nFlashing {iso_file} -> {target_dev}...')
        result = subprocess.run([
            'dd',
            f'if={iso_file}',
            f'of={target_dev}',
            'bs=4M',
            'status=progress',
            'conv=fsync',
        ])
        if result.returncode != 0:
            print('\nERROR: Flashing failed!')
            sys.exit(1)

    print('\nFlash complete!')


def verify_flash(iso_file, target_dev):
    image_hash = hashlib.sha256()
    device_hash = hashlib.sha256()
    chunk_size = 4 * 1024 * 1024
    lower_name = iso_file.lower()

    print('\nVerifying written data (this may take a moment)...')

    uncompressed_size = 0

    # Decompress on the fly if .xz or .gz, otherwise read raw image
    if lower_name.endswith('.xz') or lower_name.endswith('.gz'):
        cmd = (
            ['xzcat', '-T0', iso_file]
            if lower_name.endswith('.xz')
            else ['zcat', iso_file]
        )
        decomp_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        if decomp_proc.stdout:
            while chunk := decomp_proc.stdout.read(chunk_size):
                image_hash.update(chunk)
                uncompressed_size += len(chunk)
        if decomp_proc.wait() != 0:
            print('\nERROR: Failed to decompress image during verification!')
            return False
    else:
        with open(iso_file, 'rb') as f:
            while chunk := f.read(chunk_size):
                image_hash.update(chunk)
                uncompressed_size += len(chunk)

    require_tool('blockdev', 'util-linux')
    flush_res = subprocess.run(['blockdev', '--flushbufs', target_dev], capture_output=True, text=True)

    if flush_res.returncode != 0:
        print(
            'WARNING: Could not flush device cache'
            f'({flush_res.stderr.strip()}); verification may read cached data.'
        )


    # Read back the exact written bytes from the USB drive
    bytes_read = 0
    with open(target_dev, 'rb') as f:
        while bytes_read < uncompressed_size:
            to_read = min(chunk_size, uncompressed_size - bytes_read)
            chunk = f.read(to_read)
            if not chunk:
                break
            device_hash.update(chunk)
            bytes_read += len(chunk)

    return image_hash.hexdigest() == device_hash.hexdigest()


def parse_args():
    parser = argparse.ArgumentParser(
        prog='pyflash',
        description='A simple, safe CLI tool for flashing OS images onto USB drives on linux'
    )
    parser.add_argument(
        '-i', '--image',
        help='Path to the .iso, .img, .xz or .gz image file'
    )
    parser.add_argument(
        '-d', '--device',
        help='Target USB device path (e.g., /dev/sdb or sdb)'
    )
    parser.add_argument(
        '--verify',
        action='store_true',
        help='Automatically verify written USB bytes against the image after flashing'
    )
    parser.add_argument(
        '--sha256',
        help='Verify the image file against an official SHA256 hash before flashing to the USB drive'
    )
    parser.add_argument(
        '--restore',
        action='store_true',
        help='Wipe a flashed USB drive and format it back to normal FAT32 storage',
    )
    return parser.parse_args()


def verify_distro_checksum(iso_file, expected_hash):
    expected_hash = expected_hash.strip()

    if os.path.isfile(expected_hash):
        iso_basename = os.path.basename(iso_file)
        found_hash = None
        with open(expected_hash, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                if line.startswith(f'SHA256 ({iso_basename}) = '):
                    found_hash = line.split()[-1].lower()
                    break

                parts = line.split()
                if len(parts) >= 2 and parts[-1].lstrip('*') == iso_basename:
                    found_hash = parts[0].lower()
                    break

        if not found_hash:
            print(f"ERROR: Could not find checksum entry for '{iso_basename}' inside '{expected_hash}'")
            sys.exit(1)
        expected_hash = found_hash
    else:
        expected_hash = expected_hash.lower()
        if len(expected_hash) != 64 or not all(c in '0123456789abcdef' for c in expected_hash):
            print(f"ERROR: '{expected_hash}' is not a checksum file or a valid SHA256 hash.")
            sys.exit(1)

    print('\nChecking file against official SHA256 checksum...')
    file_hash = hashlib.sha256()
    chunk_size = 4 * 1024 * 1024

    with open(iso_file, 'rb') as f:
        while chunk := f.read(chunk_size):
            file_hash.update(chunk)

    actual_hash = file_hash.hexdigest()

    if actual_hash == expected_hash:
        print('SUCCESS: File matches the official distro checksum!')
    else:
        print('\nWARNING: Checksum mismatch! Your download may be corrupted or tampered with.')
        print(f'Expected: {expected_hash}')
        print(f'Actual:   {actual_hash}')
        proceed = input('Continue flashing anyway? (y/N): ').strip().lower()
        if proceed not in ('y', 'yes'):
            print('Aborting...')
            sys.exit(1)

def main():
    args = parse_args()

    # Auto-elevate with sudo if not running as root
    if os.geteuid() != 0:
        if shutil.which('sudo') is None:
            print('ERROR: Root privileges are required and sudo is not installed.')
            exit(1)
        print('Root privileges are required to write to USB drives')
        try:
            os.execvp(
                'sudo',
                ['sudo', sys.executable, os.path.abspath(__file__)] + sys.argv[1:],
            )
        except OSError as e:
            print(f'ERROR: Failed to run sudo: {e}')
            sys.exit(1)

    safe_drives = get_safe_drives()
    if not safe_drives:
        print('No safe removable drives found!')
        sys.exit(1)

    # Use -d flag if passed, otherwise show interactive drive menu
    if args.device:
        dev_input = args.device if args.device.startswith('/dev/') else f'/dev/{args.device}'
        selected_device = None
        for d in safe_drives:
            if f"/dev/{d['name']}" == dev_input:
                selected_device = d
                break
        if not selected_device:
            print(f"ERROR: '{dev_input}' is not a valid removable USB drive. Aborting!")
            sys.exit(1)
    else:
        selected_device = select_drive(safe_drives)

    target_dev = f"/dev/{selected_device['name']}"

    if args.restore:
        confirm_restore = (
            input(
                "Are you sure you want to wipe and format"
                f" '{selected_device['name']}' to FAT32? (y/N): "
            )
            .strip()
            .lower()
        )
        if confirm_restore in ('y', 'yes'):
            unmount_partitions(selected_device)
            restore_drive(target_dev)
            finish_device(target_dev)
        else:
            print("Cancelling...")
        return

    # Use -i flag if passed, otherwise scan /home and show interactive menu
    if args.image:
        iso_file = os.path.expanduser(args.image)
        if not os.path.isfile(iso_file):
            print(f"ERROR: Cannot find image file '{iso_file}'. Aborting!")
            sys.exit(1)
    else:
        iso_list = find_images()
        iso_file = select_image(iso_list)

    check_image_fits(iso_file,target_dev)

    # Check official distro hash if --sha256 was provided
    if args.sha256:
        verify_distro_checksum(iso_file, args.sha256)

    confirm_flash_device = (
        input(
            f"Are you sure you want to flash '{selected_device['name']}' with"
            f' {iso_file}? (y/N): '
        )
        .strip()
        .lower()
    )

    if confirm_flash_device in ('y','yes'):
        unmount_partitions(selected_device)
        flash_image(iso_file, target_dev)
    else:
        print('Cancelling...')
        sys.exit(1)

    # Auto-verify if --verify was passed, otherwise ask
    if args.verify:
        do_verify = True
    else:
        verify_choice = (
            input('Verify written data against original image? (y/N): ')
            .strip()
            .lower()
        )
        do_verify = verify_choice in ('y','yes')

    verify_failed = False
    if do_verify:
        if verify_flash(iso_file, target_dev):
            print('SUCCESS: Checksums match! The USB drive is 100% verified')
        else:
            print('WARNING: Checksums do NOT match! The USB drive may be corrupted')
            verify_failed = True
    finish_device(target_dev)

    if verify_failed:
        sys.exit(1)

if __name__ == '__main__':
    main()