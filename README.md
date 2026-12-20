# DeskPilot 🖥️

**A Python-based Desktop Assistant that executes text and voice commands to open and close applications, access folders, list files, delete folders, monitor system information, set reminders, and control system functions.**

## 📌 Overview

DeskPilot is a lightweight desktop assistant built using Python and Tkinter. It understands simple text and voice commands and performs desktop operations such as launching and closing applications, opening and deleting folders, listing files, monitoring battery, RAM and disk usage, setting reminders, and controlling system functions.

It uses a keyword-based command processing system to identify user instructions and execute the appropriate actions without requiring an external AI API key.

## ✨ Features

- **Application Launcher:** Open Chrome, Notepad, Calculator, VS Code, and File Explorer.
- **Application Closing:** Close supported running applications using simple text or voice commands with process management through psutil.
- **Folder Access:** Open Desktop, Downloads, Documents, and Pictures.
- **Folder Deletion:** Delete selected folders with safety checks and user confirmation, moving them to the Windows Recycle Bin using send2trash.
- **File Listing:** Display files from supported folders.
- **File Filtering:** Find files by extensions such as PDF, TXT, DOCX, XLSX, JPG, PNG, and more.
- **Voice Input:** Execute commands using microphone input.
- **Hindi & Hinglish Support:** Recognizes English and Hindi speech and converts Devanagari text into Hinglish for command processing.
- **System Controls:** Control system functions such as volume and Wi-Fi, with confirmation for sensitive operations.
- **System Information:** Monitor battery percentage, charging status, estimated remaining battery time, RAM usage, and disk storage across available drives.
- **Reminder & Alarm System:** Set time-based reminders using text or voice commands and receive native desktop notifications when the scheduled time arrives.
- **Command History:** View previously executed commands through the desktop interface.
- **History Clear Command:** Clear saved command history using text or voice commands, with confirmation before deletion.
- **Safety Restrictions:** Restricts file access to predefined allowed folders, protects important root directories from folder deletion, excludes Windows Explorer from application-closing operations, and requires confirmation before sensitive operations.

## 📸 Screenshots

### Main Interface

![DeskPilot Main Interface](screenshots/main-interface.png)

### Calculator Command

![DeskPilot Calculator Command](screenshots/calculator-command.png)

### History Clear Confirmation

![DeskPilot History Clear Confirmation](screenshots/history-clear-confirmation.png)

### History Successfully Cleared

![DeskPilot History Cleared](screenshots/history-cleared.png)

## 🛠️ Technologies Used

- Python
- Tkinter
- SpeechRecognition
- SoundDevice
- Google Speech Recognition
- psutil
- send2trash
- Regular Expressions
- OS & Subprocess Modules
- Threading

## 🎙️ Voice Input

DeskPilot supports voice-based interaction through its built-in microphone feature.

Click the **Mic: bolo** button and speak a command. Recording automatically stops after approximately 1.2 seconds of silence, with a maximum recording duration of 10 seconds.

**How It Works**

1. **Voice Recording:** Captures microphone input until the user stops speaking.
2. **Speech Recognition:** Uses Google's speech recognition service with English-India and Hindi recognition attempts.
3. **Hindi Transliteration:** Converts Devanagari text into Hinglish for better command processing.
4. **Command Execution:** Processes recognized commands through the existing brain and tools modules.
5. **Voice Confirmation:** Supports spoken yes/no responses for sensitive operations such as shutdown, restart, Wi-Fi off, and folder deletion.

**Example Voice Commands**

- "Open Chrome"
- "Chrome band karo"
- "Notepad close karo"
- "Volume 30 karo"
- "Downloads ki PDF files dikhao"
- "Battery kitna hai"
- "RAM kitni use ho rahi hai"
- "Disk space batao"
- "System info dikhao"
- "1 minut bad yad dilao paani piyo"
- "Desktop se Projects folder delete karo"
- "history saaf karo"
- "clear history"

**Note:** Voice recognition requires an active internet connection and microphone permission in Windows Settings > Privacy > Microphone.

## 🖥️ System Information

DeskPilot provides system monitoring functionality to retrieve real-time information about battery status, RAM usage, and disk storage using the psutil library.

**Supported System Information Commands**

- `battery kitna hai`
- `ram kitni use ho rahi hai`
- `disk space batao`
- `C drive kitna bhara hai`
- `system info dikhao`

**How It Works**

1. **Battery Monitoring:** Retrieves battery percentage, charging status, and estimated remaining battery time when available.
2. **RAM Monitoring:** Displays RAM utilization percentage along with used, total, and available memory in GB.
3. **Disk Monitoring:** Retrieves storage information for all available drives or a specific drive.
4. **Combined System Information:** Combines battery, RAM, and disk information into a single system information response.
5. **Command Processing:** Identifies system information requests through keyword-based command parsing in the brain module.

**Key Functions**

- `battery_status()` – Retrieves battery information.
- `ram_status()` – Retrieves RAM usage statistics.
- `disk_status(drive=None)` – Retrieves disk storage information for all drives or a specified drive.
- `system_info()` – Combines battery, RAM, and disk information.

**Note:** Battery information and estimated remaining battery time depend on hardware availability. Battery monitoring is primarily applicable to laptops.

## ⏰ Reminder & Alarm System

DeskPilot includes a time-based reminder system that allows users to schedule reminders through simple text or voice commands.

Users can specify a time interval and a reminder message. Once the scheduled time is reached, DeskPilot displays a native desktop notification containing the reminder.

**Example Reminder Command**

`1 minut bad yad dilao paani piyo`

**How It Works**

1. **Command Recognition:** Identifies reminder-related keywords such as `yaad`, `reminder`, and `alarm`.
2. **Time Extraction:** Extracts the specified time interval from the user's command, supporting minutes and hours.
3. **Message Extraction:** Identifies the reminder message that needs to be displayed.
4. **Background Timer:** Uses Python's `threading.Timer` to schedule the reminder without blocking the main application.
5. **Desktop Notification:** Displays a native system notification when the scheduled time arrives.

**Key Functions**

- `set_reminder(minutes, message)` – Schedules a reminder using a background timer.
- `_notify(title, message)` – Displays a native desktop notification based on the operating system.

**Platform Support**

- **Windows:** Uses the native Windows MessageBox notification.
- **macOS:** Uses the system notification mechanism.
- **Linux:** Uses `notify-send` for desktop notifications.

**Note:** Reminders are handled using background timers and are not persistent across application restarts. The application must remain running for scheduled reminders to trigger.

## 🗑️ History Management

DeskPilot allows users to clear their saved command history using simple text or voice commands.

**Supported History Commands**

- `history saaf karo`
- `clear history`
- `history hatao`
- `history reset`
- `हिस्ट्री साफ करो`

**How It Works**

1. Enter or speak a supported history-clear command.
2. DeskPilot asks for confirmation before deleting the saved history.
3. Type or say `haan` to confirm.
4. Type or say `nahi` to cancel the operation.
5. Upon confirmation, the saved history is cleared and the command counter resets to zero.

The history-clear functionality also remains accessible through the **History saaf karo** button in the desktop interface.

## 📂 Application Management

DeskPilot supports opening and closing supported desktop applications through simple text or voice commands.

**Application Closing Commands**

- `chrome band karo`
- `chrome close karo`
- `notepad close karo`
- `vscode band kro`
- `calculator band karo`

**How It Works**

1. DeskPilot identifies the application name and closing keyword.
2. The command processor detects whether the user wants to open or close an application.
3. The `close_app()` function uses psutil to identify and terminate the corresponding application process.
4. Supported application processes are mapped using the `APP_PROCESSES` dictionary.

**Safety Note:** Windows Explorer is excluded from application-closing operations to prevent potential Windows desktop and taskbar disruption.

## 🗑️ Folder Management

DeskPilot supports deleting selected folders through simple text or voice commands with a confirmation-based safety mechanism.

**Supported Folder Deletion Commands**

- `Desktop se Projects folder delete karo`
- `Downloads se Backup folder delete karo`
- `Documents se Reports folder delete karo`
- `Pictures se Old Photos folder delete karo`

**How It Works**

1. **Folder Identification:** Identifies the parent directory and target folder from the user's command.
2. **Folder Validation:** Searches for the specified folder and verifies that it exists.
3. **Safety Checks:** Prevents deletion of protected root directories such as Desktop, Downloads, Documents, and Pictures.
4. **Deletion Preview:** Displays the selected folder and asks the user for confirmation.
5. **User Confirmation:** Type or say `haan` to proceed or `nahi` to cancel.
6. **Recycle Bin Integration:** Uses the `send2trash` library to move the selected folder to the Windows Recycle Bin instead of permanently deleting it.

**Key Functions**

- `plan_delete_folder(parent, name)` – Locates the target folder, performs safety checks, and prepares the deletion preview.
- `do_delete_folder(plan)` – Moves the confirmed folder to the Windows Recycle Bin.

**Safety Note:** Folder deletion requires explicit user confirmation. Protected root directories cannot be deleted through this functionality. Deleted folders can be restored from the Windows Recycle Bin while they remain there.

## 📂 Project Structure

```text
DeskPilot/
│
├── screenshots/
│   ├── main-interface.png
│   ├── calculator-command.png
│   ├── history-clear-confirmation.png
│   └── history-cleared.png
│
├── main.py           # Desktop GUI
├── brain.py          # Command processing logic
├── tools.py          # Desktop operation functions
├── voice.py          # Voice recording and speech recognition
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

```powershell
.venv\Scripts\activate
```

**5. Install the required dependencies**

```bash
python -m pip install -r requirements.txt
```

**6. Run the application**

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
| `chrome band karo` | Closes Google Chrome |
| `chrome close karo` | Closes Google Chrome |
| `notepad close karo` | Closes Notepad |
| `vscode band kro` | Closes VS Code |
| `calculator band karo` | Closes Calculator |
| `Downloads kholo` | Opens Downloads folder |
| `Desktop kholo` | Opens Desktop folder |
| `Downloads ki files dikhao` | Lists Downloads files |
| `Documents mein pdf files dikhao` | Lists PDF files |
| `Desktop se Projects folder delete karo` | Requests confirmation to move the Projects folder from Desktop to the Recycle Bin |
| `Downloads se Backup folder delete karo` | Requests confirmation to move the Backup folder from Downloads to the Recycle Bin |
| `volume 30 karo` | Adjusts system volume |
| `shutdown` | Initiates shutdown after confirmation |
| `restart` | Initiates restart after confirmation |
| `wifi off` | Turns off Wi-Fi after confirmation |
| `battery kitna hai` | Displays battery information |
| `ram kitni use ho rahi hai` | Displays RAM usage |
| `disk space batao` | Displays storage information for available drives |
| `C drive kitna bhara hai` | Displays C drive storage information |
| `system info dikhao` | Displays combined battery, RAM, and disk information |
| `1 minut bad yad dilao paani piyo` | Sets a reminder to drink water after one minute |
| `history saaf karo` | Requests confirmation to clear command history |
| `clear history` | Requests confirmation to clear command history |
| `history hatao` | Requests confirmation to clear command history |
| `history reset` | Requests confirmation to clear command history |

Commands can be entered through text input or spoken using the microphone.

## 🚀 Future Enhancements

- Screenshot capture functionality.
- AI-powered natural language understanding.
- Improved user interface and desktop automation.

## 👨‍💻 Author

**Arif Ansari**

Computer Science & Engineering (AI & ML)

- **GitHub:** [@arifansarii](https://github.com/arifansarii)
- **Project Repository:** [DeskPilot](https://github.com/arifansarii/DeskPilot)

---

*DeskPilot – Command. Control. Automate.*