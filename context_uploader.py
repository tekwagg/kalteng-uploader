
import sys
import os
import ctypes
import winreg
import requests
import datetime
import json
from tkinter import Tk, Label, Entry, Button, StringVar, messagebox, Frame, simpledialog, PhotoImage

# Using HKCU\Software\Classes is safer and doesn't always require Admin
REG_PATH_CONFIG = r"Software\KaltengUploader"
REG_PATH_CONTEXT_ROOT_HKCU = r"Software\Classes\*\shell\KaltengUploader"
REG_PATH_CONTEXT_ROOT_HKCR = r"*\shell\KaltengUploader"

# Post Mapping defined by user
POST_TYPES = {
    "Prakicu": "/cuaca/prakiraan",
    "PrakicuTiga": "/cuaca/prospek-3-harian",
    "PrakicuMinggu": "/cuaca/prospek-mingguan",
    "PrakicuWisata": "/cuaca/wisata",
    "RangkumanCuaca": "/cuaca/rangkuman",
    "BuletinBulanan": "/buletin-iklim/bulanan",
    "BuletinMusim": "/buletin-iklim/musiman"
}

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def get_executable_path():
    if getattr(sys, 'frozen', False):
        return sys.executable
    else:
        return os.path.abspath(__file__)

def get_icon_path():
    # Prefer png, since svg support is limited in winreg/tkinter without extra libs
    base_dir = os.path.dirname(get_executable_path())
    icon_png = os.path.join(base_dir, "icon.png")
    if os.path.exists(icon_png):
        return icon_png
    # Fallback to exe if frozen, or shell32
    if getattr(sys, 'frozen', False):
        return get_executable_path()
    return "shell32.dll,46"

# --- Registry Helpers for Config ---
def save_config(base_url, api_secret):
    try:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH_CONFIG)
        winreg.SetValueEx(key, "BaseUrl", 0, winreg.REG_SZ, base_url)
        # Setup specific secret handling if needed, but simple string for now
        winreg.SetValueEx(key, "ApiSecret", 0, winreg.REG_SZ, api_secret)
        winreg.CloseKey(key)
        return True
    except Exception as e:
        return False

def load_config():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH_CONFIG, 0, winreg.KEY_READ)
        base_url, _ = winreg.QueryValueEx(key, "BaseUrl")
        api_secret, _ = winreg.QueryValueEx(key, "ApiSecret")
        winreg.CloseKey(key)
        if base_url.endswith('/'): base_url = base_url[:-1]
        return base_url, api_secret
    except FileNotFoundError:
        return None, None

# --- Context Menu Registration ---
def install_context_menu():
    try:
        if is_admin():
            subprocess_cmd = f'reg delete "HKCR\\{REG_PATH_CONTEXT_ROOT_HKCR}" /f'
            os.system(subprocess_cmd)
    except:
        pass

    exe_path = get_executable_path()
    icon_path = get_icon_path()
    
    def get_cmd(mode, extra_arg=None):
        cmd = f'"{exe_path}" "%1" "{mode}"'
        if not getattr(sys, 'frozen', False):
             cmd = f'"{sys.executable}" "{exe_path}" "%1" "{mode}"'
        
        if extra_arg:
            cmd += f' "{extra_arg}"'
        return cmd

    try:
        # 1. Create Parent Key
        key_root = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH_CONTEXT_ROOT_HKCU)
        winreg.SetValueEx(key_root, "MUIVerb", 0, winreg.REG_SZ, "Kalteng Uploader")
        # Use the determined icon path
        winreg.SetValueEx(key_root, "Icon", 0, winreg.REG_SZ, icon_path)
        winreg.SetValueEx(key_root, "SubCommands", 0, winreg.REG_SZ, "")
        
        # 2. Create 'shell' subkey
        key_shell = winreg.CreateKey(key_root, "shell")
        
        # Item 1: Flight Doc (Standard)
        k1 = winreg.CreateKey(key_shell, "FlightDoc")
        winreg.SetValueEx(k1, "MUIVerb", 0, winreg.REG_SZ, "Upload Flight Doc")
        winreg.SetValueEx(k1, "Icon", 0, winreg.REG_SZ, icon_path)
        k1_cmd = winreg.CreateKey(k1, "command")
        winreg.SetValue(k1_cmd, "", winreg.REG_SZ, get_cmd("flight-doc"))
        winreg.CloseKey(k1_cmd)
        winreg.CloseKey(k1)

        # Separator (Only visually works in some versions, but standard keys handle it by order usually)
        
        # Specific Post Items
        for name, slug in POST_TYPES.items():
            key_name = f"Post_{name}"
            # Subkey for the specific post type
            k_post = winreg.CreateKey(key_shell, key_name)
            winreg.SetValueEx(k_post, "MUIVerb", 0, winreg.REG_SZ, f"Post: {name}")
            winreg.SetValueEx(k_post, "Icon", 0, winreg.REG_SZ, icon_path)
            
            k_post_cmd = winreg.CreateKey(k_post, "command")
            # We pass 'post-fixed' mode and the slug as the extra argument
            winreg.SetValue(k_post_cmd, "", winreg.REG_SZ, get_cmd("post-fixed", slug))
            
            winreg.CloseKey(k_post_cmd)
            winreg.CloseKey(k_post)

        winreg.CloseKey(key_shell)
        winreg.CloseKey(key_root)
        
        messagebox.showinfo("Success", "Cascading context menu installed!\n(User Scope: HKCU)")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to register context menu: {e}")

def uninstall_context_menu():
    try:
        subprocess_cmd = f'reg delete "HKCU\\{REG_PATH_CONTEXT_ROOT_HKCU}" /f'
        os.system(subprocess_cmd)
    except: pass
    
    if is_admin():
        try:
             subprocess_cmd = f'reg delete "HKCR\\{REG_PATH_CONTEXT_ROOT_HKCR}" /f'
             os.system(subprocess_cmd)
        except: pass

    messagebox.showinfo("Success", "Context menu removed.")

# --- GUI Application ---
def run_config_gui():
    root = Tk()
    root.title("Kalteng Uploader Config")
    root.geometry("450x300")
    
    # Try to set valid icon
    try:
        icon_path = get_icon_path()
        if icon_path and icon_path.endswith('.png'):
            img = PhotoImage(file=icon_path)
            root.iconphoto(False, img)
    except:
        pass
    
    current_url, current_secret = load_config()
    if not current_url: current_url = "http://localhost:3000"
    if not current_secret: current_secret = ""

    Label(root, text="Base URL (e.g. http://localhost:3000):").pack(pady=(15, 0))
    entry_url = Entry(root, width=60)
    entry_url.insert(0, current_url)
    entry_url.pack(pady=5)

    Label(root, text="API Secret (Bearer Token):").pack(pady=(10, 0))
    # Masking input enabled
    entry_secret = Entry(root, width=60, show="*")
    entry_secret.insert(0, current_secret)
    entry_secret.pack(pady=5)

    def on_save():
        url = entry_url.get().strip()
        secret = entry_secret.get().strip()
        if save_config(url, secret):
            messagebox.showinfo("Saved", "Configuration saved.")
        else:
            messagebox.showerror("Error", "Failed to save configuration.")

    def on_install():
        on_save()
        install_context_menu()

    def on_uninstall():
        uninstall_context_menu()

    btn_frame = Frame(root)
    btn_frame.pack(pady=20)

    Button(btn_frame, text="Save Config", command=on_save).grid(row=0, column=0, padx=5)
    Button(btn_frame, text="Install Menu", command=on_install).grid(row=0, column=1, padx=5)
    Button(btn_frame, text="Uninstall", command=on_uninstall, fg="red").grid(row=0, column=2, padx=5)

    Label(root, text="Note: Uninstall before Installing updates!").pack(pady=10)
    
    root.mainloop()

# --- Helper Logic ---
def perform_request(endpoint, data, files, headers):
    try:
        # Ensure timeout to avoid hanging
        response = requests.post(endpoint, headers=headers, data=data, files=files, timeout=30)
        if response.status_code in [200, 201]:
             ctypes.windll.user32.MessageBoxW(0, f"Success!\nStatus: {response.status_code}", "Upload Success", 0x40)
        else:
             # Basic error extraction
             error_text = response.text[:500]
             ctypes.windll.user32.MessageBoxW(0, f"Failed!\nStatus: {response.status_code}\n{error_text}", "Upload Error", 0x10)
    except Exception as e:
        ctypes.windll.user32.MessageBoxW(0, f"Exception:\n{str(e)}", "Error", 0x10)

# --- API Logic ---
def handle_flight_doc(base_url, headers, file_path):
    url = f"{base_url}/api/flight-doc"
    filename = os.path.basename(file_path)
    # FIX: Use strict UTC ISO format ending in Z i.e. 2023-11-01T10:00:00Z
    now_iso = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    
    data = { "title": filename, "date": now_iso }
    files = { "file": open(file_path, 'rb') }
    
    perform_request(url, data, files, headers)

def handle_post_fixed(base_url, headers, file_path, slug):
    url = f"{base_url}/api/posts/update"
    
    # We are updating a post with a specific slug.
    # API.md says: slug (Required), file (Optional), title (Optional)
    # We just send the file and the preset slug.
    
    data = { "slug": slug }
    files = { "file": open(file_path, 'rb') }
    
    perform_request(url, data, files, headers)

def run_uploader(file_path, mode, extra_arg=None):
    base_url, api_secret = load_config()
    if not base_url or not api_secret:
        ctypes.windll.user32.MessageBoxW(0, "Config missing. Run app directly.", "Error", 0x10)
        return

    headers = { "Authorization": f"Bearer {api_secret}" }

    if mode == "flight-doc":
        handle_flight_doc(base_url, headers, file_path)
    elif mode == "post-fixed":
        if not extra_arg:
            ctypes.windll.user32.MessageBoxW(0, "Missing slug argument for post.", "Error", 0x10)
            return
        handle_post_fixed(base_url, headers, file_path, extra_arg)
    else:
        ctypes.windll.user32.MessageBoxW(0, f"Unknown mode: {mode}", "Error", 0x10)

if __name__ == "__main__":
    # Args structure:
    # 0: script/exe
    # 1: file path (%1)
    # 2: mode
    # 3: extra_arg (optional, for slug)
    
    if len(sys.argv) > 2:
        file_path = sys.argv[1]
        mode = sys.argv[2]
        extra = sys.argv[3] if len(sys.argv) > 3 else None
        run_uploader(file_path, mode, extra)
    elif len(sys.argv) > 1:
        # Fallback default
        run_uploader(sys.argv[1], "flight-doc")
    else:
        run_config_gui()
