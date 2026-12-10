import customtkinter as ctk
from tkinter import filedialog                                  # the "open file" window
from tkinter import messagebox                                  # the "are you sure?" window
from PIL import Image, ImageOps
import os
import sys
import base64
import io
import json
import csv
import threading
from typing import Literal

import anthropic
from pydantic import BaseModel

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# ------------------ colors ------------------

HONEY = "#fbc36b"
ORANGE = "#df8f00"
CARAMEL = "#b16400"
RUST = "#853b00"
BROWN = "#4e1f00"
BG = "#FFF4E0"
WHITE = "#FFFFFF"
PAPER = "#ffdfba"


app = ctk.CTk(className="Receipt Reader")
app.title("Receipt Reader")
app.geometry("860x720")
app.resizable(False, False)                                     # fixed window size
app.configure(fg_color=BG)




fields = {
    "store": "Store",
    "afm": "AFM",
    "date": "Date",
    "net": "Net (€)",
    "vat": "VAT (€)",
    "total": "Total (€)",
}

categories = ["Food", "Fuel", "Supermarket", "Dining", "Bills", "Other"]


folder = os.path.dirname(os.path.abspath(__file__))             # the folder receipt_reader.py is in (where the images are)


# the .exe unpacks into a temp folder that gets deleted on close, and that deletes our receipts too! We want to keep the json of our receipt history, so there we save next to the .exe instead
if getattr(sys, "frozen", False):                               # sys checks info about the running program. "frozen" means for PyInstaller, that the program is running as an exe. So basically here we check whether the app runs from an exe or not
    save_folder = os.path.dirname(sys.executable)               # save the receipts.json in the same folder where the exe is!
else:
    save_folder = folder


receipts_file = os.path.join(save_folder, "receipts.json")      # where the saved receipts live
receipts = []                                                   # every saved receipt is a dictionary in here


# bring back the receipts from last time
if os.path.exists(receipts_file):
    with open(receipts_file, encoding="utf-8") as f:
        receipts = json.load(f)




# ------------------ AI ------------------

client = anthropic.Anthropic()
MODEL = "claude-opus-5-5"

PROMPT = """This is a photo of a receipt. Fill in the form with what it says.
Keep the store and product names in the language of the receipt.
For each product, write the final price of its line. Discounts are products with a minus price.
If there are many VAT rates, add them together. Write the date as DD/MM/YYYY.
If you can't find or read something, don't guess: leave the text empty or write 0."""


# the forms claude has to fill in
class Product(BaseModel):
    name: str
    price: float

class Receipt(BaseModel):
    store: str
    afm: str
    date: str
    net: float
    vat: float
    total: float
    category: Literal["Food", "Fuel", "Supermarket", "Dining", "Bills", "Other"]
    products: list[Product]




def ask_claude(data):
    photo = {"type": "image",                               # the type is a picture
             "source": {                                    # and heres where to find it:
                 "type": "base64",                          # its written as base64 text
                 "media_type": "image/jpeg",                # and was a jpeg
                 "data": data                               # and heres the photo itself
                 }
            }
    question = {"type": "text", "text": PROMPT}

    response = client.messages.parse(                       # we send our request and wait for the answer
        model=MODEL,
        max_tokens=16000,
        output_format=Receipt,                                          # "answer by filling this form"
        messages=[{"role": "user", "content": [photo, question]}],      # "messages" is what we are sending. User means it comes from us, content has the photo and the prompt question
    )
    return response.parsed_output                                       # the filled form, or None if claude didn't fill it because it couldnt read it





# ------------------ functions ------------------

# gives back the photo (for the preview) and the same photo as base64 text (for claude)
def load_image(path):
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)                          # phone photos can show up sideways without this
    img = img.convert("RGB")                                    # so that all of our images are rgb and not something else (for consistency reasons grrrr)
    img.thumbnail((1568, 1568))                                 # shrink it because the ai doesn't need a huge photo

    buffer = io.BytesIO()                                       # a pretend file that will live in memory and not in our disk
    img.save(buffer, format="JPEG", quality=85)                 # then we save our image into that pretend fake aahh file we made in memory
    data = base64.b64encode(buffer.getvalue()).decode()         # takes out everything from the pretend file and writes it in a way for claude to be able to read the image
    return img, data



def open_receipt():
    path = filedialog.askopenfilename(title="Open Receipt",
                                      filetypes=[("Images", "*.jpg *.jpeg *.png *.webp *.JPG *.JPEG *.PNG *.WEBP")])
    
    # pressed cancel
    if not path:
        return

    try:
        img, data = load_image(path)
    except Exception as e:
        print(e)
        lbl_status.configure(text="Can't open that photo, try another one!")
        return


    # make it fit in the 300x400 box without stretching it
    scale = min(280 / img.width, 380 / img.height)
    preview = ctk.CTkImage(img, size=(int(img.width * scale), int(img.height * scale)))
    lbl_img.configure(image=preview, text="")
    
    #clear_form()                                                # so the old receipt's data doesn't stay next to the new photo


    if not os.environ.get("ANTHROPIC_API_KEY"):
        lbl_status.configure(text="No API key found! Set ANTHROPIC_API_KEY first.")
        return

    btn_open.configure(state="disabled")
    btn_save.configure(state="disabled")                        # no saving while claude is still reading
    lbl_status.configure(text="Claude is reading your receipt...")

    # I FRICKING LOVE THREADS GRAAAOUUUUU : ask claude in the background
    result = {"receipt": None, "error": ""}
    thread = threading.Thread(target=get_receipt, args=(data, result), daemon=True)
    thread.start()

    wait_for_claude(thread, result)



# THREAD: ask claude, don't touch the UI in here
def get_receipt(data, result):
    try:
        result["receipt"] = ask_claude(data)
        if not result["receipt"]:
            result["error"] = "Claude couldn't read that one, try another photo!"
    except anthropic.AuthenticationError:
        result["error"] = "Your API key doesn't work."
    except anthropic.RateLimitError:
        result["error"] = "Too many requests, wait a bit."
    except anthropic.APIConnectionError:
        result["error"] = "Can't reach Claude, check your internet."
    except Exception as e:
        print(e)
        result["error"] = "Something went wrong, try again!"




def wait_for_claude(thread, result):
    if thread.is_alive():
        app.after(100, lambda: wait_for_claude(thread, result))         # still reading, check again in 0.1 secs
        return

    btn_open.configure(state="normal")
    btn_save.configure(state="normal")

    if result["error"]:
        lbl_status.configure(text=result["error"])
        return

    show_receipt(result["receipt"])                                     # NOW we call show_receipt to display the receipt info
    lbl_status.configure(text="Done! Check the data before you save.")




# helps empty the entires that were filled from the older receipts
def clear_form():
    for key in fields:                          # for every key inside fields, aka "Store", "AFM". "Date", ...
        entries[key].delete(0, "end")
    cb_category.set("Other")
    txt_products.delete("1.0", "end")



def show_receipt(receipt):
    clear_form()

    entries["store"].insert(0, receipt.store)
    entries["afm"].insert(0, receipt.afm)
    entries["date"].insert(0, receipt.date)
    entries["net"].insert(0, f"{receipt.net:.2f}")              # .2f = always 2 decimals
    entries["vat"].insert(0, f"{receipt.vat:.2f}")
    entries["total"].insert(0, f"{receipt.total:.2f}")
    cb_category.set(receipt.category)

    for product in receipt.products:
        txt_products.insert("end", f"{product.name} - {product.price:.2f}\n")



# ------------------ save receipts ------------------



# entries from our tkinter form gives us back answers only in string, so in order to make the total from our products we needs to make them in float aka numbers
def to_number(text):
    return float(text.replace(",", "."))



# turns the lines of the products box into a list of dictionaries
def read_products():
    products = []                                               # products is a list here and inside its gonna contain a dictionary
    for line in txt_products.get("1.0", "end").splitlines():    # go through all the entries in the form
        if not line.strip():                                    # skip the empty lines
            continue
        name, price = line.rsplit(" - ", 1)                     # we separate the name of the product with the price
        products.append({"name": name.strip(), "price": to_number(price)})
    return products




def save_receipt():
    if not entries["store"].get().strip():                                      # if the "store" entry is empty, there is nothing to save
        lbl_status.configure(text="Nothing to save! The store is empty.")
        return


    try:
        receipt = {                                                             # we read the boxes and not claude's form, so that our corrections count
            "store": entries["store"].get().strip(),
            "afm": entries["afm"].get().strip(),
            "date": entries["date"].get().strip(),
            "net": to_number(entries["net"].get()),
            "vat": to_number(entries["vat"].get()),
            "total": to_number(entries["total"].get()),
            "category": cb_category.get(),                                      # get the store category
            "products": read_products(),
        }
    except ValueError:                                                          # a price isn't a number, or a product line has no " - ", aka just error check since the products entry can be edited by the user as well
        lbl_status.configure(text="Check the prices! Products should look like: Milk - 1.50")
        return

    receipts.append(receipt)                                                    # add the receipt in our list
    write_json(receipts_file)                                                   # write a json named "receipts"
    update_total()                                                              # and update the total

    clear_form()                                                                # then clear the form, so we can input the next one
    lbl_img.configure(image="", text="No receipt yet")
    lbl_status.configure(text=f"Saved: {receipt['store']}")




def update_total():
    total = 0
    for receipt in receipts:
        total = total + receipt["total"]
    lbl_sum.configure(text=f"Receipts: {len(receipts)}   Total: {total:.2f} €")  # change the UI label to show how many receipts were read and what the total is



# deletes every saved receipt, so we ask first
def clear_receipts():
    if not receipts:
        lbl_status.configure(text="There are no receipts to clear!")
        return

    sure = messagebox.askyesno("Clear Receipts",
                               f"Delete all {len(receipts)} saved receipts?\nExport them first if you want to keep them!")
    if not sure:                                                                # pressed "No"
        return

    receipts.clear()                                                            # empty the list (the same list, so every function sees it)
    write_json(receipts_file)                                                   # save the empty list, or they'd come back next time
    update_total()
    lbl_status.configure(text="All receipts cleared!")



# ----------------------- EXPORT CSV AND JSON PART --------------------------


def export():
    if not receipts:                                                            # if the receipts list is empty, there is nothing to export
        lbl_status.configure(text="No saved receipts to export yet!")
        return

    file_type = btn_format.get()                                                # get "JSON" or "CSV" from the segmented button
    ending = "." + file_type.lower()                                            # ".json" or ".csv"
    path = filedialog.asksaveasfilename(title="Export Receipts",
                                        initialfile="my_receipts" + ending,
                                        defaultextension=ending,
                                        filetypes=[(file_type, "*" + ending)])

    # pressed cancel
    if not path:
        return


    try:
        if file_type == "JSON":                                                 # if the user wishes to export in JSON...
            write_json(path)
        else:                                                                   # or wishes to export in CSV!
            write_csv(path)
    
    except OSError as e:                                                        # in case the file is still open in excel
        print(e)
        lbl_status.configure(text="Can't save there! Is the file open somewhere else?")
        return

    lbl_status.configure(text=f"Exported: {os.path.basename(path)}")




def write_json(path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(receipts, f, ensure_ascii=False, indent=4)                    # ensure_ascii=False keeps the greek letters readable





# one row for each receipt
def write_csv(path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:                # utf-8-sig so that excel shows greek correctly
        writer = csv.writer(f, delimiter=";")                                   # split the columns with ;
        writer.writerow(list(fields.values()) + ["Category", "Products"])

        for receipt in receipts:
            products = []
            for product in receipt["products"]:
                products.append(f"{product['name']}: {product['price']}")

            writer.writerow([
                receipt["store"],
                receipt["afm"],
                receipt["date"],
                (receipt["net"]),
                (receipt["vat"]),
                (receipt["total"]),
                receipt["category"],
                " | ".join(products),                                   # all the products in one cell
            ])





# ------------------ widgets/ UI ------------------

img_bg = ctk.CTkImage(Image.open(os.path.join(folder, "images", "bg.png")), size=(860, 720))
lbl_bg = ctk.CTkLabel(app, image=img_bg, text="")                                               # load the background
lbl_bg.place(x=0, y=0)


lbl_title = ctk.CTkLabel(app, text="Receipt Reader",
                         font=("Courier", 32, "bold"),
                         text_color=HONEY,
                         fg_color=BROWN,
                         width=340,
                         height=60)
lbl_title.pack(pady=(20,15))


tk_main = ctk.CTkFrame(app, fg_color=BG)                        # holds the two cards side by side
tk_main.pack()





# ------------------ LEFT CARD: the photo ------------------

tk_photo = ctk.CTkFrame(tk_main, fg_color=WHITE,
                        border_color=BROWN,
                        border_width=2,
                        width=340,
                        height=490)
tk_photo.pack(side="left", padx=(0,20))
tk_photo.pack_propagate(False)                                  # keeps the card size we gave above



lbl_img = ctk.CTkLabel(tk_photo, text="No receipt yet",         # the photo will go in here
                       font=("Arial", 16, "italic"),
                       text_color=RUST,
                       fg_color=BG,
                       width=300,
                       height=400)
lbl_img.pack(pady=(20,15))



btn_open = ctk.CTkButton(tk_photo, text="Open Receipt",
                         font=("Courier", 18, "bold"),
                         text_color=BROWN,
                         text_color_disabled=CARAMEL,
                         fg_color=ORANGE,
                         hover_color=HONEY,
                         corner_radius=0,
                         width=300,
                         height=45,
                         command=open_receipt)
btn_open.pack()





# ------------------ RIGHT CARD aka the receipt data ------------------


tk_form = ctk.CTkFrame(tk_main, fg_color=PAPER,                 # the labels copy this color, so they blend in with the paper
                       corner_radius=0,
                       width=440,
                       height=500)
tk_form.pack(side="left")
tk_form.grid_propagate(False)                                   # same as pack_propagate, but this card uses grid


img_paper = ctk.CTkImage(Image.open(os.path.join(folder, "images", "paper.png")), size=(440, 500))
lbl_paper = ctk.CTkLabel(tk_form, image=img_paper, text="")     # made first, so everything else sits on top of it
lbl_paper.place(x=0, y=0)


entries = {}                                                    # key -> its entry box

# makes a label and an entry box for each field
for row, key in enumerate(fields):
    lbl_field = ctk.CTkLabel(tk_form, text=fields[key],
                             font=("Courier", 16),
                             text_color=BROWN)
    lbl_field.grid(row=row, column=0, padx=(20,10), pady=(20 if row == 0 else 4, 4), sticky="w")

    entry = ctk.CTkEntry(tk_form,
                         font=("Arial", 16),
                         text_color=BROWN,
                         fg_color=BG,
                         border_color=HONEY,
                         corner_radius=0,
                         width=290,
                         height=34)
    entry.grid(row=row, column=1, pady=(20 if row == 0 else 4, 4))
    entries[key] = entry



lbl_category = ctk.CTkLabel(tk_form, text="Category",
                            font=("Courier", 16),
                            text_color=BROWN)
lbl_category.grid(row=6, column=0, padx=(20,10), pady=4, sticky="w")



cb_category = ctk.CTkComboBox(tk_form,
                              values=categories,
                              state="readonly",                 # pick from the list, no typing
                              font=("Arial", 16),
                              dropdown_font=("Arial", 14),
                              text_color=BROWN,
                              fg_color=BG,
                              border_color=HONEY,
                              button_color=HONEY,
                              button_hover_color=ORANGE,
                              dropdown_fg_color=WHITE,
                              dropdown_text_color=BROWN,
                              dropdown_hover_color=HONEY,
                              corner_radius=0,
                              width=290,
                              height=34)
cb_category.set("Other")                                        # set default value
cb_category.grid(row=6, column=1, pady=4)



lbl_products = ctk.CTkLabel(tk_form, text="Products",
                            font=("Courier", 16),
                            text_color=BROWN)
lbl_products.grid(row=7, column=0, padx=(20,10), pady=4, sticky="nw")



txt_products = ctk.CTkTextbox(tk_form,                          # one product per line
                              font=("Arial", 14),
                              text_color=BROWN,
                              fg_color=BG,
                              border_color=HONEY,
                              border_width=2,
                              scrollbar_button_color=HONEY,
                              scrollbar_button_hover_color=ORANGE,
                              corner_radius=0,
                              width=290,
                              height=105)
txt_products.grid(row=7, column=1, pady=4)



btn_save = ctk.CTkButton(tk_form, text="Save Receipt",
                         font=("Courier", 18, "bold"),
                         text_color=WHITE,
                         fg_color=RUST,
                         hover_color=CARAMEL,
                         corner_radius=0,
                         width=400,
                         height=45,
                         command=save_receipt)
btn_save.grid(row=8, column=0, columnspan=2, padx=(20,0), pady=(8,0))





# ------------------ BOTTOM BAR: total and export ------------------


tk_bottom = ctk.CTkFrame(app, fg_color=HONEY,
                         corner_radius=0,
                         width=800,
                         height=60)
tk_bottom.pack(pady=(15,5))
tk_bottom.pack_propagate(False)



lbl_sum = ctk.CTkLabel(tk_bottom, text="Receipts: 0   Total: 0.00 €",
                       font=("Courier", 16, "bold"),
                       text_color=BROWN)
lbl_sum.pack(side="left", padx=20)
update_total()                                                  # show the receipts from last time



btn_clear = ctk.CTkButton(tk_bottom, text="Clear",
                          font=("Courier", 16, "bold"),
                          text_color=BROWN,
                          fg_color=HONEY,                       # same as the bar, so only the border shows
                          hover_color=ORANGE,
                          border_color=BROWN,
                          border_width=2,
                          corner_radius=0,
                          width=80,
                          height=36,
                          command=clear_receipts)
btn_clear.pack(side="left")



btn_export = ctk.CTkButton(tk_bottom, text="Export",
                           font=("Courier", 16, "bold"),
                           text_color=WHITE,
                           fg_color=BROWN,
                           hover_color=RUST,
                           corner_radius=0,
                           width=110,
                           height=36,
                           command=export)
btn_export.pack(side="right", padx=(10,15))



btn_format = ctk.CTkSegmentedButton(tk_bottom,
                                    values=["JSON", "CSV"],
                                    font=("Arial", 14, "bold"),
                                    text_color=WHITE,
                                    fg_color=CARAMEL,
                                    unselected_color=CARAMEL,
                                    unselected_hover_color=RUST,
                                    selected_color=BROWN,
                                    selected_hover_color=BROWN,
                                    corner_radius=0,
                                    height=36)
btn_format.set("JSON")                                          # set default value
btn_format.pack(side="right")



lbl_status = ctk.CTkLabel(app, text="Open a receipt to start!",
                          font=("Arial", 14, "bold"),
                          text_color=RUST)
lbl_status.pack()




if __name__ == "__main__":
    app.mainloop()
