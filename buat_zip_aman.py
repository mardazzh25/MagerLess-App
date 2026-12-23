                                                                     
                                  
                                                         
import os
import zipfile

                                                  
                                                                                         
SKIP_FOLDERS = ["__pycache__", ".git", "venv", ".venv"]
SKIP_FILES = [".env", "MagerLess_siap_kirim.zip"]

zip_name = "MagerLess_siap_kirim.zip"
with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zip_file:
    for folder, subfolders, files in os.walk("."):
                                                                  
        for skip in SKIP_FOLDERS:
            if skip in subfolders:
                subfolders.remove(skip)
        for name in files:
            if name in SKIP_FILES:
                continue
            zip_file.write(os.path.join(folder, name))
print("Selesai:", zip_name, "(.env tidak ikut)")
