import os

def check_file_exists(path):
    if not os.path.exists(path):
        print(f"[Warning] File {path} not found!")
        return False
    return True
