# 🎥 Smart People Monitor

Turn your phone into a smart camera that detects people, counts them, and measures how long they stay in view.

A small project for practicing IoT and computer vision with **Python**, **OpenCV**, and **YOLO**.

## ✨ Features

- 👥 Detects and tracks multiple people at once, each with a separate ID
- 🔢 Counts people currently present, total entries, and total exits
- ⏱️ Records entry time, exit time, and duration
- 🟠 Warning after 30 seconds and 🔴 alert after 60 seconds
- 📝 Persian text overlay on the video
- 📲 Optional Telegram messages and photos

## ⚙️ How It Works

```text
Phone camera  ->  OpenCV  ->  YOLO + ByteTrack  ->  Screen / Telegram
```

The phone streams video over the local network. YOLO detects people, and ByteTrack assigns each one an ID so their time can be measured individually.

## 📋 Requirements

- Python 3.10 or newer
- An Android phone with the **IP Webcam** app
- Phone and computer on the same Wi-Fi network
- Internet access for installation and the first run (model download)

## 🚀 Getting Started

### 1. Clone the project

```bash
git clone <REPOSITORY_URL>
cd <PROJECT_FOLDER>
```

### 2. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
.venv\Scripts\activate           # Windows

pip install -U ultralytics opencv-python pillow arabic-reshaper python-bidi requests "lap>=0.5.12"
```

### 3. Set up the camera

In the IP Webcam app, tap **Start server**, then put the address it shows into `human_monitor.py`:

```python
CAMERA_URL = "http://192.168.1.3:8080/video"
```

### 4. Run

```bash
python human_monitor.py
```

Press `q` in the video window to quit.

## 📲 Telegram (Optional)

1. Create a bot with `@BotFather` and copy its token.
2. Send your bot a message, then find your `chat.id` at:

   ```text
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```

3. Set the environment variables:

   ```bash
   # Linux / macOS
   export TELEGRAM_BOT_TOKEN="..."
   export TELEGRAM_CHAT_ID="..."
   export TELEGRAM_PROXY="http://127.0.0.1:PORT"   # optional
   ```

   ```powershell
   # Windows PowerShell
   $env:TELEGRAM_BOT_TOKEN="..."
   $env:TELEGRAM_CHAT_ID="..."
   $env:TELEGRAM_PROXY="http://127.0.0.1:PORT"     # optional
   ```

If the token and chat ID are not set, Telegram stays off.

## 🔧 Configuration

These values are at the top of `human_monitor.py`:

| Variable | Default | Description |
|---|---|---|
| `PERSON_CLASS_ID` | `0` | ID of the object class to detect |
| `TRACK_CONFIDENCE` | `0.1` | Minimum confidence to keep tracking |
| `ENTER_CONFIDENCE` | `0.5` | Minimum confidence to register someone new |
| `ENTER_FRAMES` | `3` | Confident detections needed to register an entry |
| `EXIT_SECONDS` | `3.0` | Time unseen before an exit is recorded |
| `WARNING_SECONDS` | `30` | Time before a warning |
| `ALERT_SECONDS` | `60` | Time before an alert |
| `MESSAGE_SECONDS` | `10` | How long messages stay on screen |

## 🔢 Object Class IDs

The model is trained on the COCO dataset and recognizes 80 object classes. To detect something else, change the ID. For example, for cats:

```python
PERSON_CLASS_ID = 15
```

> **Note:** The counting and timing logic then applies to the new object. The variable keeps its name.

<details>
<summary><b>Show all 80 classes</b></summary>

| ID | Class | ID | Class |
|---|---|---|---|
| 0 | person | 40 | wine glass |
| 1 | bicycle | 41 | cup |
| 2 | car | 42 | fork |
| 3 | motorcycle | 43 | knife |
| 4 | airplane | 44 | spoon |
| 5 | bus | 45 | bowl |
| 6 | train | 46 | banana |
| 7 | truck | 47 | apple |
| 8 | boat | 48 | sandwich |
| 9 | traffic light | 49 | orange |
| 10 | fire hydrant | 50 | broccoli |
| 11 | stop sign | 51 | carrot |
| 12 | parking meter | 52 | hot dog |
| 13 | bench | 53 | pizza |
| 14 | bird | 54 | donut |
| 15 | cat | 55 | cake |
| 16 | dog | 56 | chair |
| 17 | horse | 57 | couch |
| 18 | sheep | 58 | potted plant |
| 19 | cow | 59 | bed |
| 20 | elephant | 60 | dining table |
| 21 | bear | 61 | toilet |
| 22 | zebra | 62 | tv |
| 23 | giraffe | 63 | laptop |
| 24 | backpack | 64 | mouse |
| 25 | umbrella | 65 | remote |
| 26 | handbag | 66 | keyboard |
| 27 | tie | 67 | cell phone |
| 28 | suitcase | 68 | microwave |
| 29 | frisbee | 69 | oven |
| 30 | skis | 70 | toaster |
| 31 | snowboard | 71 | sink |
| 32 | sports ball | 72 | refrigerator |
| 33 | kite | 73 | book |
| 34 | baseball bat | 74 | clock |
| 35 | baseball glove | 75 | vase |
| 36 | skateboard | 76 | scissors |
| 37 | surfboard | 77 | teddy bear |
| 38 | tennis racket | 78 | hair drier |
| 39 | bottle | 79 | toothbrush |

</details>

## ⚠️ Limitations

- Photos, posters, mannequins, or people on a TV screen may be detected as real people.
- Low light and long distance reduce accuracy.
- Someone who leaves and comes back gets a new ID.
- Nothing is saved to a database; counts reset when the program closes.
- This is an educational project, not a replacement for a security system.

## 🔒 Security and Privacy

- Never write your Telegram token in the code or commit it to Git.
- Set a username and password in IP Webcam, and use them in the camera URL.
- If you record other people, let them know.

## 📄 Library License

The `ultralytics` library is released under **AGPL-3.0**. Check its terms before any commercial use.