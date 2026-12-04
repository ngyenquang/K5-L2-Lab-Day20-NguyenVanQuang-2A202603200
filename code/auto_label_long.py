"""Run fresh YOLO26 and YOLOP inference and produce CVAT 1.1 video tracks."""

import argparse
import importlib.util
import os
import site
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from prelabel_long import (CLIPS, OVERLAP, ROOT, SCHEMA, atomic_write, digest, inspect_frames,
                           previews, save_json, set_metadata, validate, write_xml)
from prelabel_long_cv import detect_boxes

OUTPUT = ROOT / 'prelabel_long_model'
REPORT = ROOT / 'reports' / 'long' / 'model_run.json'
ARCHIVE = ROOT / 'Long_auto_CVAT.zip'


def open_yolop(weights, device):
    bundled_deps = ROOT / '.venv' / 'auto-label-deps'
    if importlib.util.find_spec('onnxruntime') is None and bundled_deps.is_dir():
        site.addsitedir(str(bundled_deps))
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = min(4, os.cpu_count() or 1)
    providers = ['CPUExecutionProvider']
    if device != 'cpu' and 'CUDAExecutionProvider' in ort.get_available_providers():
        providers.insert(0, 'CUDAExecutionProvider')
    session = ort.InferenceSession(str(weights), sess_options=options, providers=providers)
    if device == 'cuda' and session.get_providers()[0] != 'CUDAExecutionProvider':
        raise RuntimeError('YOLOP could not load CUDAExecutionProvider. Use --device auto for CPU fallback.')
    return session


def road_tracks(session, files, clip):
    import cv2
    import road_seg as road
    from prelabel import NO_LABEL_BOTTOM

    areas, lanes = [], []
    for path in files:
        image = cv2.imread(str(path))
        h, w = image.shape[:2]
        cut = min(NO_LABEL_BOTTOM.get(clip, h), h)
        road_mask, lane_mask = road.yolop_masks(session, image)
        areas.append(road.drivable_polygons(road_mask, cut))
        lanes.append(road.lane_polylines(lane_mask, image, cut))

    tracks = []
    linked = road.link(areas, lambda a, b: -road.polygon_iou(a, b, (h, w)),
                       lambda score, gap: score <= -0.35 and gap == 1)
    for track in linked:
        frames = track['frames']
        if len(frames) >= 3:
            tracks.append(dict(label='drivable', kind='polygon', frames=frames, attrs={}))
    linked = road.link(lanes, lambda a, b: road.polyline_dist(a['points'], b['points']),
                       lambda distance, gap: distance <= 20 and gap == 1)
    for track in linked:
        items = track['frames']
        if len(items) < 3:
            continue
        attrs = {name: Counter(lane[name] for lane in items.values()).most_common(1)[0][0]
                 for name in ('style', 'color')}
        tracks.append(dict(label='lane', kind='polyline',
                           frames={frame: lane['points'] for frame, lane in items.items()},
                           attrs={frame: attrs for frame in items}))
    return tracks


def build_xml(clip, sizes, tracks):
    from prelabel import write_xml as write_tracks

    output = OUTPUT / f'Long_{clip}_prelabel.xml'
    with TemporaryDirectory(dir=ROOT) as folder:
        staging = Path(folder) / 'tracks.xml'
        write_tracks(tracks, len(sizes), staging)
        root = ET.parse(staging).getroot()
    set_metadata(root, clip, sizes)

    def checked_write(temp):
        write_xml(root, temp)
        info, _ = validate(temp, SCHEMA, sizes)
        if info['status'] == 'ERROR':
            raise ValueError(f'{clip}: {info["issues"]}')

    atomic_write(output, checked_write)
    return output, validate(output, SCHEMA, sizes)[0]


def package(outputs):
    def build(temp):
        with ZipFile(temp, 'w', ZIP_DEFLATED) as bundle:
            for path in outputs:
                bundle.write(path, path.name)
        with ZipFile(temp) as bundle:
            if bundle.testzip() or set(bundle.namelist()) != {path.name for path in outputs}:
                raise ValueError('ZIP verification failed.')
            for path in outputs:
                if bundle.read(path.name) != path.read_bytes():
                    raise ValueError(f'ZIP contains an unexpected version of {path.name}.')

    atomic_write(ARCHIVE, build)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--yolo', type=Path, required=True, help='local YOLO26 COCO checkpoint')
    parser.add_argument('--yolop', type=Path, help='official YOLOP 640x640 ONNX checkpoint')
    parser.add_argument('--clips', choices=CLIPS, nargs='+', default=CLIPS)
    parser.add_argument('--device', choices=('auto', 'cpu', 'cuda'), default='auto')
    args = parser.parse_args()
    for weights in filter(None, (args.yolo, args.yolop)):
        if not weights.is_file():
            parser.error(f'Local weights not found: {weights}')
    try:
        local_venv = ROOT / '.venv'
        if local_venv.is_dir():
            os.environ.setdefault('YOLO_CONFIG_DIR', str(local_venv))
        clips = inspect_frames()
        selected = {clip: clips[clip] for clip in dict.fromkeys(args.clips)}
        complete_set = set(selected) == set(CLIPS)
        session = open_yolop(args.yolop, args.device) if args.yolop else None
        provider = session.get_providers()[0] if session else None
        results, outputs = {}, []
        for clip, (files, sizes) in selected.items():
            tracks, device = detect_boxes(files, args.yolo, args.device, {'traffic_light', 'traffic_sign'})
            if session:
                tracks.extend(road_tracks(session, files, clip))
            output, qc = build_xml(clip, sizes, tracks)
            outputs.append(output)
            results[clip] = dict(frames=len(files), usage='experiment_only' if clip in OVERLAP else 'private_clip',
                                 xml=output.name, detector_device=device, **qc)
            print(f'{clip}: {qc["status"]}, {qc["tracks"]} | YOLO {device}, YOLOP {provider or "off"}', flush=True)
        previews(selected, source_dir=OUTPUT, preview_dir=ROOT / 'previews' / 'long' / 'model')
        report_path = REPORT if complete_set else REPORT.with_stem('model_run_' + '_'.join(selected))
        save_json(report_path, dict(frames=sum(row['frames'] for row in results.values()),
                                    yolo_weights=args.yolo.name, yolo_sha256=digest(args.yolo),
                                    yolop_weights=args.yolop.name if args.yolop else None,
                                    yolop_sha256=digest(args.yolop) if args.yolop else None,
                                    yolop_provider=provider, clips=results,
                                    limitations=['COCO traffic_sign coverage is STOP candidates only.',
                                                 'Crosswalk requires manual review/annotation.',
                                                 'Overlap XMLs are AI experiments, separate from independent human IAA.']))
        if complete_set:
            package(outputs)
            print(ARCHIVE)
    except (OSError, ValueError, ImportError, RuntimeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
