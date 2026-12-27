#!/usr/bin/env python3

import hashlib
import sys
import json
import os
import subprocess

# Run lsblk command and capture the output
def get_safe_drives():
  get_usb_flash_drive = subprocess.run(
      ['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,RM,MODEL'],
      capture_output=True,
      text=True,
  )
  data = json.loads(get_usb_flash_drive.stdout)
  safe_drives = []
  # Filter for safe removable whole disks
  for device in data.get('blockdevices', []):
    if device.get('rm') is True and device.get('type') == 'disk':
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
    exit()

  return safe_drives[int(drive_choice) - 1]

def find_images():
  # Search /home for .iso and .img files
  find_iso_files = subprocess.run(
      [
          'find',
          '/home',
          '-maxdepth',
          '3',
          '-not',
          '-path',
          '*/.*',
          '-type',
          'f',
          '(',
          '-iname',
          '*.iso',
          '-o',
          '-iname',
          '*.img',
          ')',
      ],
      stdout=subprocess.PIPE,
      text=True,
      stderr=subprocess.DEVNULL,
  )
  return find_iso_files.stdout.splitlines()

def select_image(iso_list):
  print('\n--- Found ISO / IMG Files ---')
  if iso_list:
    for index, path in enumerate(iso_list, start=1):
      print(f'[{index}] {path}')
  else:
    print('No .iso or .img files found in /home.')

  iso_choice = input('\nSelect ISO number (or paste full path): ').strip()

  if iso_choice.isdigit() and 1 <= int(iso_choice) <= len(iso_list):
    iso_file = iso_list[int(iso_choice) - 1]
  else:
    iso_file = os.path.expanduser(iso_choice.strip("'\""))

  if not os.path.isfile(iso_file):
    print(f"ERROR: Cannot find ISO file '{iso_file}'. Aborting!")
    exit()

  return iso_file

def unmount_partitions(selected_device):
  # Unmount any mounted partitions on the selected USB drive
  for child in selected_device.get('children', []):
    subprocess.run(
        ['umount', f"/dev/{child['name']}"], stderr=subprocess.DEVNULL
    )
    print(f"Ensuring partition '{child['name']}' is unmounted")

def flash_image(iso_file, target_dev):
  result = subprocess.run([
      'dd',
      f'if={iso_file}',
      f'of={target_dev}',
      'bs=4M',
      'status=progress',
      'oflag=sync',
  ])
  if result.returncode != 0:
    print('\nERROR: Flashing failed!')
    exit()

def verify_flash(iso_file, target_dev):
  image_size = os.path.getsize(iso_file)
  image_hash = hashlib.sha256()
  device_hash = hashlib.sha256()
  chunk_size = 4 * 1024 * 1024

  print('\nVerifying written data (this may take a moment)...')

  with open(iso_file, 'rb') as f:
    while chunk := f.read(chunk_size):
      image_hash.update(chunk)
  bytes_read = 0
  with open(target_dev, 'rb') as f:
    while bytes_read < image_size:
      to_read = min(chunk_size, image_size - bytes_read)
      chunk = f.read(to_read)
      if not chunk:
        break
      device_hash.update(chunk)
      bytes_read += len(chunk)

  return image_hash.hexdigest() == device_hash.hexdigest()

def main():
  if os.geteuid() != 0:
    print('Root privilleges are required to write to USB drives')
    os.execvp('sudo', ['sudo', sys.executable] + sys.argv)


  safe_drives = get_safe_drives()
  if not safe_drives:
    print('No safe removable drives found!')
    exit()

  selected_device = select_drive(safe_drives)
  target_dev = f"/dev/{selected_device['name']}"

  iso_list = find_images()
  iso_file = select_image(iso_list)

  confirm_flash_device = input(f"Are you sure you want to flash '{selected_device['name']}' with {iso_file}? (Y/n): ").strip().lower()

  if(confirm_flash_device == "y"):
    unmount_partitions(selected_device)
    flash_image(iso_file, target_dev)
  else:
    print("Cancelling...")
    exit()
  verify_choice = (
      input('Verify written data against original image? (Y/n): ').strip().lower()
  )

  if verify_choice == 'y':
    if verify_flash(iso_file, target_dev):
      print('SUCCESS: Checksums match! The USB drive is 100% verified.')
    else:
      print('WARNING: Checksums do NOT match! The USB drive may be corrupted.')

if __name__ == '__main__':
  main()
