"""Italic slant of one word crop: remove linework, deskew the baseline, then measure the lean of the
near-vertical strokes."""
import cv2
import numpy as np


def deskew(bw):
    ys, xs = np.where(bw > 0)
    if len(xs) < 20: return bw
    ang = cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))[2]
    if ang < -45: ang += 90
    if abs(ang) > 30: return bw
    M = cv2.getRotationMatrix2D((bw.shape[1] / 2, bw.shape[0] / 2), ang, 1.0)
    return cv2.warpAffine(bw, M, (bw.shape[1], bw.shape[0]), flags=cv2.INTER_NEAREST)


def slant_deg(gray01):
    img = (np.clip(gray01, 0, 1) * 255).astype(np.uint8)
    _, bw = cv2.threshold(255 - img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # remove long horizontal linework (roads/rules)
    hk = cv2.getStructuringElement(cv2.MORPH_RECT, (max(8, bw.shape[1] // 6), 1))
    bw = cv2.subtract(bw, cv2.morphologyEx(bw, cv2.MORPH_OPEN, hk))
    bw = deskew(bw)
    gx = cv2.Sobel(bw.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(bw.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    stroke = (np.degrees(np.arctan2(gy, gx)) + 90.0) % 180.0     # stroke dir ⟂ gradient
    m = (mag > mag.max() * 0.2) & (np.abs(stroke - 90.0) < 35)   # near-vertical strokes only
    if m.sum() < 10: return 0.0
    return float(np.average(stroke[m] - 90.0, weights=mag[m]))   # deviation from vertical = slant
