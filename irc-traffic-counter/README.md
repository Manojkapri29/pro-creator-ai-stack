# Indian IRC Traffic Survey Counter (60–100 Hour Video ATCC + Real-Time Excel)

A 100% offline, zero-admin Windows desktop web app built specifically for **Indian Highway & Urban Classified Traffic Volume Count (TVC) surveys** following **IRC:64-1990**, **IRC:106-1990**, and **IRC:SP:19-2020 / IRC:9-2022**.

## Key Features
- **60–100 Hour Multi-Video Batch Processing:** Point to an entire folder of CCTV/survey clips (`.mp4`, `.avi`, `.mkv`, `.mov`, `.ts`). Automatically sorts chronologically, skips configurable frame strides for 2–5x speed, and **auto-resumes from the exact last frame** after sleep/restart with zero double-counting (SQLite WAL + `UNIQUE` crossing constraint).
- **15 Official Indian IRC Vehicle Classes + Live PCU Formulas:**
  - `2W`, `3W_AUTO`, `E_RICKSHAW`, `CAR_JEEP`, `LCV`, `MINI_BUS`, `BUS`, `TRUCK_2A`, `TRUCK_3A`, `MAV`, `TRACTOR`, `TRACTOR_TRAILER`, `BICYCLE`, `CYCLE_RICKSHAW`, `ANIMAL_HAND_CART`.
  - Switch seamlessly between **IRC:64-1990 (Rural/Highway)**, **IRC:106-1990 (Urban 5% share)**, and **IRC:106-1990 (Urban >=10% share)**.
- **Real-Time Atomic Excel (`.xlsx`) Report:**
  - Auto-flushes every 10 seconds using atomic file replacement (safe to open/copy while a 100-hour run is in progress!).
  - 6 formula-driven sheets: `Summary_ADT_PCU`, `15Min_Direction_Up`, `15Min_Direction_Down`, `Hourly_Combined_PCU`, `PCU_Factors_Ref` (editable PCU factors linked by formulas), and `Raw_Crossings_Log`.
- **Interactive Counting Line Canvas:** Draw custom Up/Down lines directly on your video's first frame, flip directions, and label corridors (e.g. `Towards Guwahati` / `Towards Shillong`).
- **IRC:9-2022 QC Audit & 1-Click Re-Tag:** Inspect saved vehicle crops and fix any misclassified vehicle in 1 click — SQLite and Excel recalculate immediately.
- **Pluggable AI Engine:** Uses **Ultralytics YOLO** (`yolov8n`/`yolo11n` or your custom Indian-road `.pt`/`.onnx` weights) + Indian bbox/aspect refiner, with a built-in **zero-download OpenCV motion-blob fallback** and **1-Click Demo Video** generator.

---

## 1-Line Native Windows Desktop App Install (Desktop Icon + Standalone App Window — NO Admin Needed)

Normal Windows PowerShell kholein aur paste karein — yeh aapke **Desktop & Start Menu par `IRC Traffic Counter` icon** install karke seedha standalone app khol dega:

**With Ultralytics YOLO AI (Recommended for real 60–100 hr highway CCTV):**
```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\IRC-Traffic-Counter"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/irc-traffic-counter/install-desktop-app.ps1" -UseBasicParsing -OutFile "$d\install-desktop-app.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\install-desktop-app.ps1" -WithYolo
```

**Fast Instant Install (Lightweight — बिना PyTorch download, 1-click demo & motion mode):**
```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\IRC-Traffic-Counter"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/irc-traffic-counter/install-desktop-app.ps1" -UseBasicParsing -OutFile "$d\install-desktop-app.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\install-desktop-app.ps1"
```

---

## Alternative: Terminal / Browser Launch (start-irc-counter.ps1)

**With Ultralytics YOLO AI:**
```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\irc-traffic-counter"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/irc-traffic-counter/start-irc-counter.ps1" -UseBasicParsing -OutFile "$d\start-irc-counter.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\start-irc-counter.ps1" -WithYolo
```

**Fast Lightweight Launch (No PyTorch/YOLO download — tests & motion mode):**
```powershell
[Net.ServicePointManager]::SecurityProtocol='Tls12'; $d="$env:USERPROFILE\irc-traffic-counter"; mkdir $d -Force | Out-Null; iwr "https://raw.githubusercontent.com/Manojkapri29/pro-creator-ai-stack/main/irc-traffic-counter/start-irc-counter.ps1" -UseBasicParsing -OutFile "$d\start-irc-counter.ps1"; powershell -NoProfile -ExecutionPolicy Bypass -File "$d\start-irc-counter.ps1"
```

Browser automatically `http://127.0.0.1:8795` par khul jayega!
