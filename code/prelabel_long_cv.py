"""Optional OpenCV tests and a lightweight detector fallback."""

from collections import Counter


def experiments(files, lane, crosswalk):
    import cv2
    import numpy as np
    import road_seg as road

    lanes, crossings = [], []
    for file in files:
        img = cv2.imread(str(file))
        h, w = img.shape[:2]
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        white = cv2.inRange(hsv, (0, 0, 172), (179, 65, 255))
        roi = np.zeros((h, w), np.uint8)
        cv2.fillPoly(roi, [np.array([(80, h - 26), (w * 2 // 5, h * 53 // 100),
                                    (w * 3 // 5, h * 53 // 100), (w - 80, h - 26)])], 255)
        white &= roi
        if lane:
            yellow = cv2.inRange(hsv, (12, 70, 125), (39, 255, 255)) & roi
            paint = white | yellow
            segments = cv2.HoughLinesP(cv2.Canny(paint, 45, 120), 1, np.pi / 180, 24,
                                       minLineLength=35, maxLineGap=12)
            supported = np.zeros_like(paint)
            for x1, y1, x2, y2 in segments.reshape(-1, 4) if segments is not None else ():
                if abs(y2 - y1) >= 0.30 * abs(x2 - x1):
                    cv2.line(supported, (int(x1), int(y1)), (int(x2), int(y2)), 255, 13)
            candidates = road.lane_polylines((supported & paint) // 255, img, h - 26)
            lanes.append([item['points'] for item in candidates if item['coverage'] >= 0.6])
        if crosswalk:
            stripes = []
            contours, _ = cv2.findContours(white, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                (_, _), (a, b), _ = cv2.minAreaRect(contour)
                if min(a, b) >= 3 and max(a, b) >= 20 and 2 <= max(a, b) / min(a, b) <= 12:
                    stripes.append(contour)
            stripe_mask = np.zeros_like(white)
            cv2.drawContours(stripe_mask, stripes, -1, 255, cv2.FILLED)
            groups, _ = cv2.findContours(cv2.dilate(stripe_mask, np.ones((13, 35), np.uint8)),
                                         cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            polygons = []
            for group in groups:
                members = [p for p in stripes if cv2.pointPolygonTest(group, tuple(map(float, p[0, 0])), False) >= 0]
                if len(members) < 4:
                    continue
                hull = cv2.convexHull(np.concatenate(members))
                if cv2.contourArea(hull) >= 1500:
                    polygons.append(road.simplify(hull, 3.0).tolist())
            crossings.append(polygons)
    results = {}
    if lane:
        tracks = road.link(lanes, road.polyline_dist, lambda dist, gap: dist <= 20 and gap <= 2)
        results['lane'] = summarize_candidates(lanes, tracks)
    if crosswalk:
        tracks = road.link(crossings, lambda a, b: -road.polygon_iou(a, b, (h, w)),
                           lambda score, gap: score <= -0.35 and gap <= 2)
        results['crosswalk'] = summarize_candidates(crossings, tracks)
    return results


def summarize_candidates(frames, tracks):
    stable = sum(len(track['frames']) >= 4 for track in tracks)
    return dict(candidates=sum(map(len, frames)), stable_tracks=stable, promoted=0)


def detect_boxes(files, weights, device, labels):
    import cv2
    import torch
    from ultralytics import YOLO

    import attr_guess as attrs
    from prelabel import MIN_TRACK_FRAMES, box_keyframes, link_boxes

    if device == 'cuda' and not torch.cuda.is_available():
        raise ValueError('CUDA requested but unavailable in PyTorch.')
    target = 0 if device == 'cuda' or (device == 'auto' and torch.cuda.is_available()) else 'cpu'
    model = YOLO(str(weights))
    classes = {index: {'traffic light': 'traffic_light', 'stop sign': 'traffic_sign'}[name]
               for index, name in model.names.items() if name in ('traffic light', 'stop sign')}
    classes = {index: label for index, label in classes.items() if label in labels}
    if not classes:
        raise ValueError('The local detector does not expose the missing COCO classes.')
    detections = []
    for path in files:
        prediction = model.predict(str(path), conf=0.30, classes=list(classes), device=target,
                                   imgsz=640, verbose=False)[0]
        detections.append([(classes[int(category)], tuple(rect))
                           for category, rect in zip(prediction.boxes.cls.tolist(), prediction.boxes.xyxy.tolist())
                           if min(rect[2] - rect[0], rect[3] - rect[1]) >= 12])
    images = [cv2.imread(str(path)) for path in files]
    tracks = []
    for track in link_boxes(detections):
        label, boxes = track['label'], track['boxes']
        if len(boxes) < MIN_TRACK_FRAMES[label]:
            continue
        frames = sorted(boxes)
        if label == 'traffic_light':
            colors = [attrs.light_color(images[f], boxes[f]) for f in frames]
            if not any(color != 'off' for color in colors):
                continue
            values = attrs.stable_sequence(colors)
            attributes = {f: {'color': color} for f, color in zip(frames, values)}
        else:
            group = Counter(attrs.sign_group(images[f], boxes[f]) for f in frames).most_common(1)[0][0]
            attributes = {f: {'group': group} for f in frames}
        changes = {b for a, b in zip(frames, frames[1:]) if attributes[a] != attributes[b]}
        tracks.append(dict(label=label, kind='box', frames=boxes, attrs=attributes,
                           keys=box_keyframes(boxes, changes)))
    return tracks, 'cuda:0' if target == 0 else target
