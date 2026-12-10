# 🧾 · · Receipt Reader

![Python](https://img.shields.io/badge/Python-3.12-853b00?style=for-the-badge&logo=python&logoColor=fbc36b&labelColor=4e1f00)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-6.0-b16400?style=for-the-badge&labelColor=4e1f00)
![Claude](https://img.shields.io/badge/Claude-API-df8f00?style=for-the-badge&logo=claude&logoColor=fbc36b&labelColor=4e1f00)
![Pydantic](https://img.shields.io/badge/Pydantic-2.12-fbc36b?style=for-the-badge&logo=pydantic&logoColor=fbc36b&labelColor=4e1f00)
![Pillow](https://img.shields.io/badge/Pillow-12.1-853b00?style=for-the-badge&labelColor=4e1f00)

[![Website](https://img.shields.io/badge/My_Website-Visit-df8f00?style=for-the-badge&logo=librewolf&logoColor=white&labelColor=4e1f00)](https://code.gemmiewow.com)

A small receipt reader made with Python and CustomTkinter.
Open a photo of a receipt and Claude reads the store, date, prices and products for you through the Anthropic API.
Every receipt you save is kept in a JSON file, so you can export them all later and open them in Excel to keep track of your purchases.

## 🌅 · · Screenshots

![screenshot1](screenshots/screenshot1.jpg)
![screenshot2](screenshots/screenshot2.png)

## 🥞 · · Features

- Reads the store, AFM, date, net, VAT, total and every product from a receipt photo
- Picks a category for each receipt (Food, Fuel, Supermarket, Dining, Bills, Other)
- Keeps the store and product names in the receipt's language
- You can fix anything Claude got wrong before you save
- Your saved receipts are still there the next time you open the app
- Shows how many receipts you saved and how much you spent
- Export everything as **JSON** or **CSV** (opens in Excel)
- The window stays responsive while Claude is reading

## 🧸 · · Requirements

- An Anthropic API key ([get one here](https://console.anthropic.com/))
- Python 3.10 or newer (only if you run it from source)

Each receipt uses a little of your API credit, usually around 1 or 2 cents.
Claude can misread a blurry or crumpled receipt, so check the form before you save.
Your receipt photos are sent to Anthropic to be read, so don't upload anything you'd rather keep private.

## 🌸 · · Download

Grab the latest version from the [Releases page](../../releases/latest), no Python needed!

- **Windows**: download `Receipt-Reader-windows.exe` and double-click it.
  If Windows shows "Windows protected your PC", click **More info → Run anyway** (the app just isn't signed).
- **Linux** (64-bit, Ubuntu 22.04 / Debian 12 or newer): download `Receipt-Reader-linux`, then make it runnable and start it:
  ```bash
  chmod +x Receipt-Reader-linux
  ./Receipt-Reader-linux
  ```

**The app needs your API key.** Save it once so the app finds it every time you open it:

- **Windows** (Command Prompt or PowerShell), then reopen the app:
  ```
  setx ANTHROPIC_API_KEY "your-key-here"
  ```
- **Linux**: add this line to the end of `~/.profile`, then log out and back in:
  ```bash
  export ANTHROPIC_API_KEY="your-key-here"
  ```

## 🌾 · · Run from source

1. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Set your API key as an environment variable:

   ```bash
   # Linux / macOS
   export ANTHROPIC_API_KEY="your-key-here"

   # Windows (PowerShell)
   $env:ANTHROPIC_API_KEY="your-key-here"
   ```

3. Run the app from the same terminal:

   ```bash
   python receipt_reader.py
   ```

## 🍯 · · How to use

1. Click **Open Receipt** and choose a photo (jpg, png or webp).
2. Wait a few seconds while Claude fills in the form.
3. Check the data and fix anything that looks wrong.
   Products go one per line, like `Milk - 1.50`.
4. Click **Save Receipt**. It's added to `receipts.json` next to the app.
5. When you're done, choose **JSON** or **CSV** at the bottom and click **Export**.

The CSV uses `;` between columns and UTF-8, so Greek text shows up correctly in Excel.
If your AFM loses its leading zero in Excel, import the file with **Data → From Text/CSV** and set that column to **Text**.


## 🧡 · · Built With

- 🐍 Python
- 🎨 [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) for the interface
- 🧠 [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) to read the receipts
- 📋 [Pydantic](https://github.com/pydantic/pydantic) to keep Claude's answers in the right format
- 🖼️ [Pillow](https://github.com/python-pillow/Pillow) for the photos and the background
# Receipt-Reader
