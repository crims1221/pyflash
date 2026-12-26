import subprocess
import json

# Run lsblk command and capture the output
get_usb_flash_drive = subprocess.run(['lsblk' , '-J' , '-o' , 'NAME,SIZE,TYPE,MOUNTPOINT,RM,MODEL'], capture_output=True, text=True)
data = json.loads(get_usb_flash_drive.stdout)

safe_drives = []

    # Check for values of 'rm' and 'type' on block devices, basically filtering for safe drives
for device in data.get("blockdevices", []):
    if device.get("rm") is True and device.get('type') == 'disk':
        dev_path = f"/dev/{device['name']}"
        safe_drives.append(dev_path)
        print(f"Found: {device['name']} | Size: {device['size']} | Model: {device.get('model')} | rm: {device['rm']}")

    # Print error and exit if no safe drives found
if not safe_drives:
    print("No safe removable drives found!")
    exit()

iso_file = input("Enter the full path to your iso file: ")
target_dev = input("Enter USB name: ")

    # If the given input doesn't start with /dev/ then prepend it with /dev/
if not target_dev.startswith('/dev/'):
    target_dev = f'/dev/{target_dev}'

    # If user selects a non removable drive/non disk drive
if target_dev not in safe_drives:
    print(f'ERROR: {target_dev} is not a safe removable drive. Aborting!')
    exit()

    # Unmount the target device and its partitions before writing incase anything is mounted
for device in data.get('blockdevices', []):
    if f"/dev/{device['name']}" == target_dev:
        for child in device.get('children', []):
            subprocess.run(['umount', f"/dev/{child['name']}"])

subprocess.run(["dd", f"if={iso_file}", f"of={target_dev}", "bs=4M", "status=progress", "oflag=sync"])