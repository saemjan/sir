#!/usr/bin/env python3
import os
import sys
import zipfile
import tarfile
import shutil
import glob

def setup_directories(base_dir):
    """Create standard directory layout for QCOS components."""
    subdirs = ['src', 'include', 'runtime', 'kernel', 'build', 'config']
    for d in subdirs:
        path = os.path.join(base_dir, d)
        os.makedirs(path, exist_ok=True)
    print(f"[+] Initialized standard QCOS directory structure under: {base_dir}")

def extract_archives(target_dir):
    """Find and extract any zip or tar archives present in the directory."""
    os.chdir(target_dir)
    
    # Handle ZIP files
    zip_files = glob.glob("*.zip")
    for zf in zip_files:
        print(f"[*] Extracting ZIP archive: {zf}")
        with zipfile.ZipFile(zf, 'r') as zip_ref:
            zip_ref.extractall("extracted_temp")
            
    # Handle TAR archives
    tar_files = glob.glob("*.tar.gz") + glob.glob("*.tgz") + glob.glob("*.tar")
    for tf in tar_files:
        print(f"[*] Extracting TAR archive: {tf}")
        with tarfile.open(tf, 'r:*') as tar_ref:
            tar_ref.extractall("extracted_temp")

def organize_files(target_dir):
    """Sort files into respective structured subdirectories based on extension/type."""
    temp_dir = os.path.join(target_dir, "extracted_temp")
    if not os.path.exists(temp_dir):
        # If no temp dir, organize files directly in target_dir
        temp_dir = target_dir

    for root, dirs, files in os.walk(temp_dir):
        if "extracted_temp" in root and root != temp_dir:
            pass
        for file in files:
            if file == "extract_qcos.py" or file.endswith(('.zip', '.tar.gz', '.tgz', '.tar')):
                continue
            
            src_path = os.path.join(root, file)
            ext = os.path.splitext(file)[1].lower()
            
            # Destination routing
            if ext in ['.h', '.hpp']:
                dest_dir = os.path.join(target_dir, 'include')
            elif ext in ['.c', '.cpp', '.cc', '.cs']:
                if 'kernel' in root.lower() or 'core' in file.lower():
                    dest_dir = os.path.join(target_dir, 'kernel')
                elif 'runtime' in root.lower():
                    dest_dir = os.path.join(target_dir, 'runtime')
                else:
                    dest_dir = os.path.join(target_dir, 'src')
            elif ext in ['.ld', '.s', '.asm']:
                dest_dir = os.path.join(target_dir, 'kernel')
            elif ext in ['.json', '.yml', '.yaml', '.config']:
                dest_dir = os.path.join(target_dir, 'config')
            else:
                dest_dir = os.path.join(target_dir, 'src')
                
            dest_path = os.path.join(dest_dir, file)
            if os.path.abspath(src_path) != os.path.abspath(dest_path):
                shutil.copy2(src_path, dest_path)
                print(f"    -> Moved {file} to {os.path.basename(dest_dir)}/")

    # Cleanup temp extraction folder if used
    if os.path.exists(os.path.join(target_dir, "extracted_temp")):
        shutil.rmtree(os.path.join(target_dir, "extracted_temp"))
    print("[+] File arrangement completed successfully.")

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    abs_target = os.path.abspath(target)
    print(f"[*] Processing QCOS workspace at: {abs_target}")
    setup_directories(abs_target)
    extract_archives(abs_target)
    organize_files(abs_target)
