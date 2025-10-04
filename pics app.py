import os
import tkinter as tk
from tkinter import filedialog, messagebox, Button, Label, Frame, Scrollbar, Canvas
from PIL import Image, ImageTk, ImageOps, ImageFilter

# --- Global State ---
root = tk.Tk()
root.title("Pics Modifier")
root.geometry("1100x650")

original_image = None      # PIL Image
display_image = None       # PIL Image (edited)
tk_photo = None            # Tkinter PhotoImage for display
saved_photos = []          # Only saved images (replaces history)
saved_index = -1           # Index of currently viewed saved photo
blur_enabled = False
bw_enabled = False

# UI Widgets
preview_label = None
blur_button = None
bw_button = None
history_canvas = None
history_frame = None
history_thumbnails = []

# --- Helper Functions ---

def update_preview():
    global display_image, tk_photo, preview_label
    if display_image is None:
        preview_label.config(image='', text="Image preview\n(Open an image to start)")
        return

    img = display_image.copy()
    img.thumbnail((500, 500), Image.LANCZOS)
    tk_photo = ImageTk.PhotoImage(img)
    preview_label.config(image=tk_photo, text="")
    preview_label.image = tk_photo

def update_saved_list():
    global history_thumbnails
    for widget in history_frame.winfo_children():
        widget.destroy()
    history_thumbnails.clear()

    for i, img in enumerate(saved_photos):
        thumb = img.copy()
        thumb.thumbnail((80, 80), Image.LANCZOS)
        tk_thumb = ImageTk.PhotoImage(thumb)
        history_thumbnails.append(tk_thumb)

        btn = Button(
            history_frame,
            image=tk_thumb,
            command=lambda idx=i: restore_saved_state(idx),
            relief="raised",
            bd=2
        )
        btn.image = tk_thumb
        btn.pack(pady=3, padx=5, fill="x")

    history_canvas.update_idletasks()
    history_canvas.config(scrollregion=history_canvas.bbox("all"))

def restore_saved_state(index):
    global display_image, saved_index, blur_enabled, bw_enabled
    if index < 0 or index >= len(saved_photos):
        return
    display_image = saved_photos[index].copy()
    saved_index = index
    blur_enabled = False
    bw_enabled = False
    update_buttons()
    update_preview()

def update_buttons():
    blur_button.config(text="Blur: ON" if blur_enabled else "Blur")
    bw_button.config(text="B/W: ON" if bw_enabled else "B/W")

def can_go_back():
    return saved_index > 0

def can_go_forward():
    return saved_index < len(saved_photos) - 1

def go_back():
    global saved_index
    if can_go_back():
        saved_index -= 1
        restore_saved_state(saved_index)

def go_forward():
    global saved_index
    if can_go_forward():
        saved_index += 1
        restore_saved_state(saved_index)

def open_image():
    global original_image, display_image, saved_photos, saved_index, blur_enabled, bw_enabled
    file_path = filedialog.askopenfilename(
        title="Select Image",
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff")]
    )
    if not file_path:
        return

    try:
        original_image = Image.open(file_path).convert("RGB")
        display_image = original_image.copy()
        blur_enabled = False
        bw_enabled = False
        saved_photos = []  # Clear saved list
        saved_index = -1
        update_buttons()
        update_preview()
        update_saved_list()
    except Exception as e:
        messagebox.showerror("Error", f"Cannot open image:\n{e}")

def apply_bw():
    global display_image, bw_enabled, original_image
    if display_image is None:
        return
    bw_enabled = not bw_enabled
    display_image = ImageOps.grayscale(original_image) if bw_enabled else original_image.copy()
    update_preview()
    update_buttons()

def mirror_image():
    global display_image
    if display_image is None:
        return
    display_image = ImageOps.mirror(display_image)
    update_preview()

def rotate(angle):
    global display_image
    if display_image is None:
        return
    display_image = display_image.rotate(angle, expand=True)
    update_preview()

def toggle_blur():
    global display_image, blur_enabled, original_image
    if display_image is None:
        return
    blur_enabled = not blur_enabled
    if blur_enabled:
        display_image = original_image.filter(ImageFilter.GaussianBlur(radius=5))
    else:
        display_image = original_image.copy()
    update_preview()
    update_buttons()

def save_image():
    global saved_photos, saved_index
    if display_image is None:
        messagebox.showwarning("Save", "No image to save!")
        return
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG files", "*.png"), ("JPEG files", "*.jpg"), ("All files", "*.*")]
    )
    if file_path:
        try:
            display_image.save(file_path)
            messagebox.showinfo("Saved", f"Image saved as:\n{file_path}")

            # ✅ Add to saved photos list
            saved_photos.append(display_image.copy())
            saved_index = len(saved_photos) - 1
            update_saved_list()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save:\n{e}")

# --- Build UI ---

# Top toolbar
top_frame = Frame(root)
top_frame.pack(side="top", fill="x", padx=10, pady=10)

Button(top_frame, text="Open Image", command=open_image,
       font=("Arial", 12, "bold"), width=12, height=2).pack(side="left", padx=5)

Button(top_frame, text="Save", command=save_image,
       font=("Arial", 12, "bold"), width=10, height=2).pack(side="left", padx=5)

# Back and Forward buttons
back_btn = Button(top_frame, text="◀ Back", command=go_back, state="disabled", width=8, height=2)
forward_btn = Button(top_frame, text="Forward ▶", command=go_forward, state="disabled", width=10, height=2)
back_btn.pack(side="left", padx=5)
forward_btn.pack(side="left", padx=5)

# Update button states when saved_index changes (we'll do it in restore_saved_state and save)
def update_nav_buttons():
    back_btn.config(state="normal" if can_go_back() else "disabled")
    forward_btn.config(state="normal" if can_go_forward() else "disabled")

# Override restore_saved_state to update nav buttons
def restore_saved_state(index):
    global display_image, saved_index, blur_enabled, bw_enabled
    if index < 0 or index >= len(saved_photos):
        return
    display_image = saved_photos[index].copy()
    saved_index = index
    blur_enabled = False
    bw_enabled = False
    update_buttons()
    update_preview()
    update_nav_buttons()  # 🔁 Update Back/Forward state

# Also update nav buttons after saving
def save_image():
    global saved_photos, saved_index
    if display_image is None:
        messagebox.showwarning("Save", "No image to save!")
        return
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG files", "*.png"), ("JPEG files", "*.jpg"), ("All files", "*.*")]
    )
    if file_path:
        try:
            display_image.save(file_path)
            messagebox.showinfo("Saved", f"Image saved as:\n{file_path}")

            saved_photos.append(display_image.copy())
            saved_index = len(saved_photos) - 1
            update_saved_list()
            update_nav_buttons()  # 🔁 Enable Back if needed

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save:\n{e}")

# Main area: Preview + Saved Photos
main_frame = Frame(root)
main_frame.pack(side="top", fill="both", expand=True, padx=10, pady=5)

# Preview area (left)
preview_frame = Frame(main_frame, width=600)
preview_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

preview_label = Label(preview_frame, text="Image preview\n(Open an image to start)",
                      bg="#f0f0f0", relief="solid", bd=2, justify="center", font=("Arial", 14),
                      width=60, height=20)
preview_label.pack(fill="both", expand=True)

# Saved Photos panel (right)
history_container = Frame(main_frame, width=180)
history_container.pack(side="right", fill="y")

Label(history_container, text="Saved Photos", font=("Arial", 12, "bold")).pack(pady=(0, 5))  # Renamed!

# Scrollable saved photos
history_canvas = Canvas(history_container, width=160, bg="#fafafa")
scrollbar = Scrollbar(history_container, orient="vertical", command=history_canvas.yview)
history_canvas.configure(yscrollcommand=scrollbar.set)

history_frame = Frame(history_canvas)
history_canvas.create_window((0, 0), window=history_frame, anchor="nw")

scrollbar.pack(side="right", fill="y")
history_canvas.pack(side="left", fill="both", expand=True)

# Bottom toolbar: Edit buttons
bottom_frame = Frame(root)
bottom_frame.pack(side="bottom", fill="x", padx=20, pady=15)

btn_font = ("Arial", 15, "bold")
btn_width = 9
btn_height = 2

bw_button = Button(bottom_frame, text="B/W", command=apply_bw,
                   font=btn_font, width=btn_width, height=btn_height)
bw_button.pack(side="left", padx=6)

Button(bottom_frame, text="Mirror", command=mirror_image,
       font=btn_font, width=btn_width, height=btn_height).pack(side="left", padx=6)

Button(bottom_frame, text="↺ -90°", command=lambda: rotate(-90),
       font=btn_font, width=btn_width, height=btn_height).pack(side="left", padx=6)

Button(bottom_frame, text="↻ +90°", command=lambda: rotate(90),
       font=btn_font, width=btn_width, height=btn_height).pack(side="left", padx=6)

blur_button = Button(bottom_frame, text="Blur", command=toggle_blur,
                     font=btn_font, width=btn_width, height=btn_height)
blur_button.pack(side="left", padx=6)

# Start app
if __name__ == "__main__":
    root.mainloop()