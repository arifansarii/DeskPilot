# DeskPilot 🖥️

**A Python-based Desktop Assistant that executes text commands to open applications, access folders, and list files.**

## 📌 Overview

DeskPilot is a lightweight desktop assistant built using Python and Tkinter. It understands simple text commands and performs desktop operations such as launching applications, opening folders, and listing files.

It uses a keyword-based command processing system to identify user instructions and execute the appropriate actions without requiring an external AI API key.

## ✨ Features

- **Application Launcher:** Open Chrome, Notepad, Calculator, VS Code, and File Explorer.
- **Folder Access:** Open Desktop, Downloads, Documents, and Pictures.
- **File Listing:** Display files from supported folders.
- **File Filtering:** Find files by extensions such as PDF, TXT, DOCX, XLSX, JPG, PNG, and more.
- **Command History:** View previous commands through the desktop interface.
- **Safety Restrictions:** Restricts file access to predefined allowed folders.

## 📸 Screenshots

### Main Interface

![DeskPilot Main Interface](screenshots/main-interface.png)

### Application Launcher

![DeskPilot Application Launcher](screenshots/app-launcher.png)

## 🛠️ Technologies Used

- Python
- Tkinter
- Regular Expressions
- OS & Subprocess Modules

## 📂 Project Structure

```text
DeskPilot/
│
├── screenshots/
│   ├── main-interface.png
│   └── app-launcher.png
│
├── main.py           # Desktop GUI
├── brain.py          # Command processing logic
├── tools.py          # Desktop operation functions
├── requirements.txt  # Project dependencies
├── .gitignore        # Git ignore rules
└── README.md         # Project documentation
```

## ⚙️ Installation & Setup

**1. Clone the repository**

```bash
git clone https://github.com/arifansarii/DeskPilot.git
```

**2. Navigate to the project folder**

```bash
cd DeskPilot
```

**3. Create a virtual environment**

```bash
python -m venv .venv
```

**4. Activate the virtual environment**

Windows:

```bash
.venv\Scripts\activate
```

**5. Run the application**

```bash
python main.py
```

## 💻 Supported Commands

| Command | Action |
|---|---|
| `chrome kholo` | Opens Google Chrome |
| `notepad kholo` | Opens Notepad |
| `calculator chalao` | Opens Calculator |
| `vscode kholo` | Opens VS Code |
| `Downloads kholo` | Opens Downloads folder |
| `Desktop kholo` | Opens Desktop folder |
| `Downloads ki files dikhao` | Lists Downloads files |
| `Documents mein pdf files dikhao` | Lists PDF files |

## 🚀 Future Enhancements

- Create and organize folders.
- Move and manage files.
- Screenshot capture functionality.
- Confirmation-based file deletion.
- System controls for volume, brightness, and Wi-Fi.
- Voice command integration.
- AI-powered natural language understanding.
- Improved user interface and desktop automation.

## 👨‍💻 Author

**Arif Ansari**

Computer Science & Engineering (AI & ML)

- **GitHub:** [@arifansarii](https://github.com/arifansarii)
- **Project Repository:** [DeskPilot](https://github.com/arifansarii/DeskPilot)

---

*DeskPilot – Making desktop interaction simpler, smarter, and more accessible.*