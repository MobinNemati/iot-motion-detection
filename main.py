

import os
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime

import arabic_reshaper
import cv2
import numpy as np
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLO

CAMERA_URL = "http://192.168.1.3:8080/video"
MODEL_NAME = "yolo26n.pt"
PERSON_CLASS_ID = 0

TRACK_CONFIDENCE = 0.1  # ردیاب از تشخیص‌های ضعیف هم برای حفظ شناسه استفاده می‌کند
ENTER_CONFIDENCE = 0.5  # حداقل اطمینان برای تأیید یک فرد جدید
ENTER_FRAMES = 3  # تعداد تشخیص مطمئن برای ثبت ورود
EXIT_SECONDS = 3.0  # چند ثانیه دیده نشدن یعنی خروج
WARNING_SECONDS = 30  # هشدار
ALERT_SECONDS = 60  # اخطار

MESSAGE_SECONDS = 10  # مدت ماندن هر پیام روی تصویر
WINDOW_NAME = "IoT Camera"
FONT_PATHS = [
    "C:/Windows/Fonts/tahoma.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]

PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
# رنگ‌ها به ترتیب RGB
GREEN, ORANGE, RED, WHITE = (0, 170, 0), (230, 130, 0), (220, 0, 0), (255, 255, 255)


def fa(value):
    return str(value).translate(PERSIAN_DIGITS)


def format_duration(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes:02d}:{seconds:02d}"


def format_clock(moment):
    return moment.strftime("%H:%M:%S")


class LatestFrameCamera:
    def __init__(self, url):
        self._url = url
        self._capture = cv2.VideoCapture(url)
        self._frame = None
        self._lock = threading.Lock()
        self._running = self._capture.isOpened()
        self._thread = threading.Thread(target=self._reader, daemon=True)

    @property
    def is_opened(self):
        return self._running

    def start(self):
        self._thread.start()

    def _reader(self):
        while self._running:
            success, frame = self._capture.read()
            if not success:
                print("Connection lost, retrying...")
                self._capture.release()
                time.sleep(2)
                self._capture = cv2.VideoCapture(self._url)
                continue
            with self._lock:
                self._frame = frame

    def pop_frame(self):
        with self._lock:
            frame, self._frame = self._frame, None
        return frame

    def stop(self):
        self._running = False
        if self._thread.is_alive():
            self._thread.join(timeout=5)
        if not self._thread.is_alive():
            self._capture.release()


@dataclass
class Person:
    first_seen: float
    last_seen: float
    entered_at: datetime
    left_at: datetime
    hits: int = 0
    number: int | None = None
    level: int = 0
    box: tuple | None = None

    @property
    def duration(self):
        return self.last_seen - self.first_seen


class PeopleMonitor:

    def __init__(self):
        self._people = {}
        self.entered_count = 0
        self.left_count = 0

    @property
    def present(self):
        return [p for p in self._people.values() if p.number is not None]

    def update(self, detections, now, wall_time):
        events = []
        for person in self._people.values():
            person.box = None

        for track_id, confidence, box in detections:
            person = self._people.get(track_id)
            if person is None:
                if confidence < ENTER_CONFIDENCE:
                    continue
                person = self._people[track_id] = Person(now, now, wall_time, wall_time)

            person.last_seen = now
            person.left_at = wall_time
            person.box = box

            if person.number is None:
                person.hits += confidence >= ENTER_CONFIDENCE
                if person.hits >= ENTER_FRAMES:
                    self.entered_count += 1
                    person.number = self.entered_count
                    events.append(("entered", person))
                continue

            if person.level < 1 and person.duration >= WARNING_SECONDS:
                person.level = 1
                events.append(("warning", person))
            if person.level < 2 and person.duration >= ALERT_SECONDS:
                person.level = 2
                events.append(("alert", person))

        for track_id, person in list(self._people.items()):
            if now - person.last_seen >= EXIT_SECONDS:
                del self._people[track_id]
                if person.number is not None:
                    self.left_count += 1
                    events.append(("left", person))

        return events


def describe(event, person):
    number, entry = person.number, format_clock(person.entered_at)

    if event == "entered":
        return (
            f"شناسه {fa(number)} وارد شد | ورود: {fa(entry)}",
            f"ID {number} entered at {entry}",
            GREEN,
        )
    if event == "warning":
        return (
            f"هشدار: شناسه {fa(number)} بیش از {fa(WARNING_SECONDS)} ثانیه مانده است",
            f"WARNING: ID {number} stayed more than {WARNING_SECONDS}s",
            ORANGE,
        )
    if event == "alert":
        return (
            f"شناسه {fa(number)} اخطار دریافت کرد (بیش از {fa(ALERT_SECONDS)} ثانیه)",
            f"ALERT: ID {number} stayed more than {ALERT_SECONDS}s",
            RED,
        )

    leave = format_clock(person.left_at)
    duration = format_duration(person.duration)
    return (
        f"شناسه {fa(number)} خارج شد | ورود: {fa(entry)} | "
        f"خروج: {fa(leave)} | مدت: {fa(duration)}",
        f"ID {number} left | in {entry} | out {leave} | duration {duration}",
        WHITE,
    )


class PersianCanvas:
    """نوشتن متن فارسی روی تصویر (cv2.putText فارسی را پشتیبانی نمی‌کند)."""

    def __init__(self):
        self._font_path = next((p for p in FONT_PATHS if os.path.exists(p)), None)
        if self._font_path is None:
            raise FileNotFoundError("مسیر یک فونت فارسی را به FONT_PATHS اضافه کنید")
        self._fonts = {}

    def _font(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(
                self._font_path, size, layout_engine=ImageFont.Layout.BASIC
            )
        return self._fonts[size]

    def render(self, frame, monitor, messages):
        image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(image)
        size = max(16, image.height // 32)

        for person in monitor.present:
            if person.box is None:
                continue
            x1, y1, x2, y2 = person.box
            color = (GREEN, ORANGE, RED)[person.level]
            status = ("", " | هشدار", " | اخطار")[person.level]
            draw.rectangle((x1, y1, x2, y2), outline=color, width=3)
            label = (
                f"شناسه {fa(person.number)} | "
                f"{fa(format_duration(person.duration))}{status}"
            )
            self._text(draw, label, x1, max(0, y1 - int(size * 1.6)), size, color)

        summary = (
            f"حاضر: {fa(len(monitor.present))} | "
            f"ورود: {fa(monitor.entered_count)} | خروج: {fa(monitor.left_count)}"
        )
        right = image.width - 10
        self._text(draw, summary, right, 10, size, (30, 30, 30), align_right=True)

        for row, (_, text, color) in enumerate(messages):
            y = image.height - int(size * 1.7) * (len(messages) - row)
            text_color = (0, 0, 0) if color == WHITE else WHITE
            self._text(draw, text, right, y, size, color, text_color, align_right=True)

        return cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

    def _text(self, draw, text, x, y, size, background,
              color=WHITE, align_right=False):
        shaped = get_display(arabic_reshaper.reshape(text), base_dir="R")
        font = self._font(size)
        width = draw.textlength(shaped, font=font)
        if align_right:
            x -= width + 10
        x = max(0, min(x, draw.im.size[0] - width - 10))
        draw.rectangle((x, y, x + width + 10, y + int(size * 1.5)), fill=background)
        draw.text((x + 5, y + size // 8), shaped, font=font, fill=color)

def detect_people(model, frame):
    result = model.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        classes=[PERSON_CLASS_ID],
        conf=TRACK_CONFIDENCE,
        verbose=False,
    )[0]
    boxes = result.boxes
    if boxes.id is None:
        return []
    return [
        (int(track_id), float(conf), tuple(int(v) for v in xyxy))
        for track_id, conf, xyxy in zip(boxes.id, boxes.conf, boxes.xyxy)
    ]


def main():
    model = YOLO(MODEL_NAME)
    canvas = PersianCanvas()
    monitor = PeopleMonitor()
    camera = LatestFrameCamera(CAMERA_URL)

    if not camera.is_opened:
        print("Error: Cannot connect to camera")
        return

    print("Camera connected successfully!")
    camera.start()
    messages = deque(maxlen=5)
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

    try:
        while True:
            frame = camera.pop_frame()

            if frame is not None:
                detections = detect_people(model, frame)
                now = time.monotonic()
                events = monitor.update(detections, now, datetime.now())

                while messages and messages[0][0] <= now:
                    messages.popleft()

                described = [(event, *describe(event, person))
                             for event, person in events]
                for _, text, log, color in described:
                    print(log)
                    messages.append((now + MESSAGE_SECONDS, text, color))

                view = canvas.render(frame, monitor, messages)

                for event, text, _, _ in described:
                    with_photo = event in ("warning", "alert")
                    notifier.send(text, view if with_photo else None)

                cv2.imshow(WINDOW_NAME, view)

            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
    finally:
        camera.stop()
        cv2.destroyAllWindows()
        print(f"Total entered: {monitor.entered_count}, left: {monitor.left_count}")


if __name__ == "__main__":
    main()