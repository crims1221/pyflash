import json
import os
import subprocess

# Run lsblk command and capture the output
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

# Print error and exit if no safe drives found
if not safe_drives:
  print('No safe removable drives found!')
  exit()

print('\n--- Available USB Drives ---')
for index, device in enumerate(safe_drives, start=1):
  print(
      f"[{index}] /dev/{device['name']} | Size: {device['size']} | Model:"
      f" {device.get('model')}"
  )

# Search /home for .iso files
find_iso_files = subprocess.run(
    ['find', '/home','-maxdepth','3','-not','-path','*/.*', '-type', 'f', '-iname', '*.iso'],
    stdout=subprocess.PIPE,
    text=True,
    stderr=subprocess.DEVNULL,
)
iso_list = find_iso_files.stdout.splitlines()

print('\n--- Found ISO Files ---')
if iso_list:
  for index, path in enumerate(iso_list, start=1):
    print(f'[{index}] {path}')
else:
  print('No .iso files found in /home.')

iso_choice = input('\nSelect ISO number (or paste full path): ').strip()

# Check if index is listed
if iso_choice.isdigit() and 1 <= int(iso_choice) <= len(iso_list):
  iso_file = iso_list[int(iso_choice) - 1]
else:
  iso_file = os.path.expanduser(iso_choice.strip("'\""))

if not os.path.isfile(iso_file):
  print(f"ERROR: Cannot find ISO file '{iso_file}'. Aborting!")
  exit()

drive_choice = input('Select USB drive number: ').strip()

# Check if index is listed
if (
    not drive_choice.isdigit()
    or int(drive_choice) < 1
    or int(drive_choice) > len(safe_drives)
):
  print('ERROR: Invalid drive selection. Aborting!')
  exit()

selected_device = safe_drives[int(drive_choice) - 1]
target_dev = f"/dev/{selected_device['name']}"

# Unmount any mounted partitions on the selected USB drive
for child in selected_device.get('children', []):
  subprocess.run(
      ['umount', f"/dev/{child['name']}"], stderr=subprocess.DEVNULL
  )
  print(f"Ensuring partition '{child['name']}' is unmounted")

subprocess.run([
    'dd',
    f'if={iso_file}',
    f'of={target_dev}',
    'bs=4M',
    'status=progress',
    'oflag=sync',
])
