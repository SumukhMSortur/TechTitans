"""CLI Script to enroll a new driver into the Cognitive Cockpit Brain v2 system.

Captures 5 reference photos from webcam, saves to backend/profiles/enrolled_faces/<driver_id>/,
and registers the driver in backend/profiles/profiles.json.

Usage:
    python scripts/enroll_driver.py
"""

import json
import sys
import time
from pathlib import Path

# Ensure project root is in path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import cv2


def enroll_driver() -> None:
    """Interactive CLI wizard for driver face enrollment."""
    print("=" * 60)
    print("  STELLANTIS COGNITIVE COCKPIT BRAIN — DRIVER ENROLLMENT")
    print("=" * 60)

    driver_id = input("\nEnter a unique Driver ID (e.g. driver_1, driver_3): ").strip()
    if not driver_id:
        print("ERROR: Driver ID cannot be empty. Exiting.")
        return

    driver_name = input(f"Enter display name for '{driver_id}' (e.g. Alex Mercer): ").strip()
    if not driver_name:
        driver_name = driver_id.capitalize()

    playlist = input("Preferred music playlist (e.g. Synthwave FM): ").strip() or "Stellantis Radio"
    temp_pref = input("Preferred cabin temperature in °C (default 21.5): ").strip()
    try:
        temp_pref = float(temp_pref)
    except ValueError:
        temp_pref = 21.5

    # Create driver image directory
    enrolled_dir = ROOT / "backend" / "profiles" / "enrolled_faces" / driver_id
    enrolled_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[INFO] Driver folder: {enrolled_dir}")
    print("\nOpening webcam. Position your face centrally in frame.")
    print("Press [SPACEBAR] to capture each photo. Press [Q] to cancel.\n")

    # Determine camera index from env or default
    cam_index = 0
    cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(cam_index)
    if not cap.isOpened():
        cap = cv2.VideoCapture(cam_index)

    if not cap.isOpened():
        print(f"ERROR: Cannot open camera at index {cam_index}. Exiting.")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    count = 0
    TARGET = 5

    while count < TARGET:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("ERROR: Failed to read frame from camera.")
            break

        display = frame.copy()
        cv2.putText(
            display,
            f"Photo {count + 1} of {TARGET}  |  Press SPACE to capture",
            (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 217, 255), 2
        )
        cv2.rectangle(display, (160, 60), (480, 420), (0, 217, 255), 2)  # Face guide box

        cv2.imshow(f"Driver Enrollment — {driver_name}", display)
        key = cv2.waitKey(1) & 0xFF

        if key == ord(' '):
            photo_path = enrolled_dir / f"ref_{count + 1}.jpg"
            cv2.imwrite(str(photo_path), frame)
            count += 1
            print(f"  ✓ [{count}/{TARGET}] Saved: {photo_path.name}")
            time.sleep(0.4)  # Brief pause between captures

        elif key == ord('q') or key == 27:
            print("\nEnrollment cancelled by user.")
            break

    cap.release()
    cv2.destroyAllWindows()

    if count < TARGET:
        print(f"\nOnly {count}/{TARGET} photos captured. Enrollment incomplete.")
        return

    # ─── Update profiles.json ────────────────────────────────────────────────
    profiles_path = ROOT / "backend" / "profiles" / "profiles.json"
    profiles: dict = {}

    if profiles_path.exists():
        try:
            with open(profiles_path, "r", encoding="utf-8") as f:
                profiles = json.load(f)
        except json.JSONDecodeError:
            profiles = {}

    profiles[driver_id] = {
        "name": driver_name,
        "theme": "CYBER_NEON",
        "playlist": playlist,
        "temp_pref": temp_pref,
        "driving_history_summary": (
            f"Driver {driver_name} enrolled. "
            "Reference biometric images registered. Standard safety envelope active."
        )
    }

    with open(profiles_path, "w", encoding="utf-8") as f:
        json.dump(profiles, f, indent=2, ensure_ascii=False)

    print(f"\n✅  SUCCESS: Driver '{driver_name}' ({driver_id}) enrolled with {TARGET} reference images.")
    print(f"   Profile saved to: {profiles_path}")
    print("\n   Restart the backend server for identity matching to pick up the new driver.\n")


if __name__ == "__main__":
    enroll_driver()
