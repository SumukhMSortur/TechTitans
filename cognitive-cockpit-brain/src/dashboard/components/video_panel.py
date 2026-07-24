"""Video Panel component for Cockpit Dashboard.

Renders annotated real-time webcam frame with bounding boxes and face landmarks overlay.
"""

from typing import Optional
import cv2
import numpy as np
import streamlit as st


def render_video_panel(frame: Optional[np.ndarray]) -> None:
    """Render annotated camera frame in Streamlit UI.

    Args:
        frame: Optional BGR opencv ndarray.
    """
    if frame is None:
        st.info("Initializing webcam stream...")
        return

    # Convert BGR (OpenCV) to RGB (Streamlit display)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    st.image(rgb_frame, channels="RGB", use_column_width=True)
