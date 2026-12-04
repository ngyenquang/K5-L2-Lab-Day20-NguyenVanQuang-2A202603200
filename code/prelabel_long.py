"""Prepare and verify Long's CVAT video pre-labels without touching group files."""

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path
from time import sleep
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw

from common import FRAMES, ROOT, read_sources
from prelabel_long_qc import validate

CLIPS = ('c01', 'c02', 'c03', 'c04')
OVERLAP = {'c01', 'c02'}
OUTPUT = ROOT / 'prelabel_long'
REPORTS = ROOT / 'reports' / 'long'
PREVIEWS = ROOT / 'previews' / 'long'
ARCHIVE = ROOT / 'LeVietLong_2A202603043_Prelabel.zip'
SCHEMA_PATH = ROOT / 'labels.json'
SCHEMA = {label['name']: label for label in json.loads(SCHEMA_PATH.read_text(encoding='utf-8'))}
SUMMARY = REPORTS / 'prelabel_summary.json'
COLORS = dict(lane='#ea64fa', drivable='#44ef7a', traffic_light='#ff624a',
              traffic_sign='#4aafff', crosswalk='#ffe24a')


def xml_path(clip):
    return OUTPUT / f'Long_{clip}_prelabel.xml'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def atomic_write(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f'.{path.name}.', delete=False) as stream:
        temp = Path(stream.name)
    try:
        write(temp)
        for attempt in range(4):
            try:
                os.replace(temp, path)
                break
            except PermissionError as error:
                if os.name != 'nt' or error.winerror not in (5, 32) or attempt == 3:
                    raise
                sleep(0.1 * (attempt + 1))
    finally:
        temp.unlink(missing_ok=True)


def save_text(path, text):
    atomic_write(path, lambda temp: temp.write_text(text, encoding='utf-8'))


def save_json(path, obj):
    save_text(path, json.dumps(obj, indent=2, ensure_ascii=False) + '\n')


def load_summary():
    return json.loads(SUMMARY.read_text(encoding='utf-8')) if SUMMARY.is_file() else {'clips': {}}


def inspect_frames():
    sources = read_sources()
    clips = {}
    seen = {row['clip_id'] for row in sources if row['overlap'] == 'yes'}
    if seen != OVERLAP:
        raise ValueError(f'Unexpected overlap clips in sources.csv: {sorted(seen)}')
    for clip in CLIPS:
        if sum(row['clip_id'] == clip for row in sources) != 1:
            raise ValueError(f'{clip}: expected one source record')
        files = sorted((FRAMES / clip).glob('*.jpg'))
        if [p.stem.rsplit('_', 2)[-2:] for p in files] != [[clip, f'{i:03d}'] for i in range(1, 21)]:
            raise ValueError(f'{clip}: expected 20 ordered JPEGs numbered 001–020')
        sizes = []
        for file in files:
            with Image.open(file) as image:
                if image.format != 'JPEG' or image.width != 1280:
                    raise ValueError(f'{file.name}: expected JPEG width 1280')
                sizes.append(image.size)
                image.verify()
        if len(set(sizes)) != 1:
            raise ValueError(f'{clip}: inconsistent frame sizes')
        if len({digest(path) for path in files}) != len(files):
            raise ValueError(f'{clip}: duplicate source image')
        clips[clip] = (files, sizes)
    return clips


def environment():
    modules = {name: importlib.util.find_spec(name) is not None
               for name in ('PIL', 'numpy', 'cv2', 'torch', 'ultralytics', 'onnxruntime')}
    cuda, torch_version = False, None
    if modules['torch']:
        import torch
        torch_version, cuda = torch.__version__, torch.cuda.is_available()
    return dict(python=sys.version.split()[0], executable=sys.executable, venv=sys.prefix != sys.base_prefix,
                modules=modules, torch=torch_version, cuda=cuda)


def write_xml(root, path):
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def set_metadata(root, clip, sizes):
    task = root.find('meta/task')
    metadata = dict(name=f'Long_{clip}_prelabel', size=str(len(sizes)), mode='interpolation',
                    start_frame='0', stop_frame=str(len(sizes) - 1), frame_filter='')
    for child in list(task):
        task.remove(child)
    for tag, value in metadata.items():
        ET.SubElement(task, tag).text = value
    original = ET.SubElement(task, 'original_size')
    ET.SubElement(original, 'width').text = str(sizes[0][0])
    ET.SubElement(original, 'height').text = str(sizes[0][1])
    labels = ET.SubElement(task, 'labels')
    for spec in SCHEMA.values():
        label = ET.SubElement(labels, 'label')
        ET.SubElement(label, 'name').text = spec['name']
        ET.SubElement(label, 'type').text = spec['type']
        attributes = ET.SubElement(label, 'attributes')
        for attr in spec['attributes']:
            node = ET.SubElement(attributes, 'attribute')
            for tag in ('name', 'input_type', 'default_value'):
                ET.SubElement(node, tag).text = attr[tag]
            ET.SubElement(node, 'mutable').text = str(attr['mutable']).lower()
            ET.SubElement(node, 'values').text = '\n'.join(attr['values'])


def run_clip(clip, inputs, args, summary, env):
    files, sizes = inputs
    base = ROOT / 'prelabel' / f'teamQ_{clip}_prelabel.xml'
    output = xml_path(clip)
    key = dict(source=digest(base), schema=digest(SCHEMA_PATH), frames=[digest(p) for p in files],
               code=[digest(Path(__file__).with_name(name)) for name in
                     ('prelabel_long.py', 'prelabel_long_qc.py', 'prelabel_long_cv.py')],
               device=args.device, weights=digest(args.yolo) if args.yolo else None,
               lane=args.lane, crosswalk=args.crosswalk,
               opencv_available=env['modules']['cv2'] if args.lane or args.crosswalk else None)
    previous = summary['clips'].get(clip, {})
    if (not args.force and previous.get('input') == key and previous.get('output_sha256') == digest(output)
            and validate(output, SCHEMA, sizes)[0]['status'] != 'ERROR'):
        print(f'{clip}: resume, verified XML retained')
        return False

    source, _ = validate(base, SCHEMA, sizes)
    missing_boxes = {name for name in ('traffic_light', 'traffic_sign') if not source['tracks'][name]}
    if source['status'] == 'ERROR':
        if not args.yolo:
            raise ValueError(f'{clip}: invalid/missing group XML; provide --yolo for fallback. {source["issues"]}')
        root = ET.Element('annotations')
        ET.SubElement(root, 'version').text = '1.1'
        ET.SubElement(ET.SubElement(root, 'meta'), 'task')
        missing_boxes = {'traffic_light', 'traffic_sign'}
    else:
        root = ET.parse(base).getroot()

    fallback = None
    if args.yolo and missing_boxes:
        from prelabel import write_xml as write_detector_tracks
        from prelabel_long_cv import detect_boxes

        tracks, device = detect_boxes(files, args.yolo, args.device, missing_boxes)
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            candidate = Path(scratch) / 'tracks.xml'
            write_detector_tracks(tracks, len(files), candidate)
            next_id = max((int(t.attrib['id']) for t in root.findall('track')), default=-1) + 1
            for index, track in enumerate(ET.parse(candidate).getroot().findall('track'), next_id):
                track.set('id', str(index))
                root.append(track)
        fallback = dict(device=device, tracks=len(tracks), model=args.yolo.name)

    experiments = {}
    if args.lane or args.crosswalk:
        if env['modules']['cv2']:
            from prelabel_long_cv import experiments as try_opencv
            experiments = try_opencv(files, args.lane, args.crosswalk)
        else:
            experiments = {'status': 'not run', 'reason': 'OpenCV unavailable in the selected Python environment'}

    set_metadata(root, clip, sizes)

    def write_checked(temp):
        write_xml(root, temp)
        qc, _ = validate(temp, SCHEMA, sizes)
        if qc['status'] == 'ERROR':
            raise ValueError(f'{clip}: generated XML failed QC: {qc["issues"]}')

    atomic_write(output, write_checked)
    qc, _ = validate(output, SCHEMA, sizes)
    summary['clips'][clip] = dict(input=key, output_sha256=digest(output), frames=len(files),
                                 usage='experiment_only' if clip in OVERLAP else 'private_clip_prelabel',
                                 source=str(base.relative_to(ROOT)), source_qc=source['status'],
                                 source_tracks=source['tracks'], tracks=qc['tracks'], qc=qc['status'],
                                 needs_manual_if_present=[n for n, count in qc['tracks'].items() if not count],
                                 experiments=experiments, fallback=fallback)
    print(f'{clip}: {qc["status"]}, {sum(qc["tracks"].values())} tracks, {len(qc["issues"])} QC findings')
    return True


def write_summary(summary):
    save_json(SUMMARY, summary)
    parts = ['# Pre-label cá nhân của Lê Việt Long', '',
             'Các XML là nhãn gợi ý. Rà lại từng track và bổ sung đối tượng bị bỏ sót trên CVAT.', '',
             '## Kết quả từng clip', '',
             '| Clip | Frame | Lane | Drivable | Đèn | Biển | Crosswalk | Phạm vi |',
             '|---|---:|---:|---:|---:|---:|---:|---|']
    for clip, row in sorted(summary['clips'].items()):
        counts = ' | '.join(str(row['tracks'][label]) for label in SCHEMA)
        usage = 'Thử nghiệm riêng, tách khỏi IAA' if clip in OVERLAP else 'Gợi ý cho clip riêng'
        parts.append(f'| {clip} | {row["frames"]} | {counts} | {usage} |')
    parts.extend(['', '## Việc cần rà và bổ sung', ''])
    for clip, row in sorted(summary['clips'].items()):
        manual = ', '.join(f'`{label}`' for label in row['needs_manual_if_present'])
        if manual:
            parts.append(f'- {clip}: bổ sung thủ công các lớp {manual} nếu xuất hiện.')
        for method, experiment in row['experiments'].items():
            if isinstance(experiment, dict):
                parts.append(f'- {clip}, OpenCV {method}: {experiment["candidates"]} ứng viên theo frame, '
                             f'{experiment["stable_tracks"]} track kéo dài ít nhất 4 frame, 0 track đưa vào XML.')
        if row['experiments'].get('status') == 'not run':
            parts.append(f'- {clip}: thử nghiệm OpenCV chưa chạy vì môi trường thiếu OpenCV.')
    parts.extend(['', '## Nguồn và giới hạn', '',
                  '- Tái sử dụng XML nhóm đã kiểm cấu trúc. Các polygon/polyline có sẵn đến từ pipeline nhóm, '
                  'gồm YOLOP và Mask2Former. Môi trường hiện tại chưa có trọng số YOLOP cục bộ được xác nhận, '
                  'nên lớp `drivable` còn thiếu được chuyển sang gán thủ công.',
                  '- Bộ dò YOLO COCO dự phòng chỉ hỗ trợ `traffic light` và `stop sign`. '
                  'Cần rà thêm biển Việt Nam và các thuộc tính trên CVAT.',
                  '- Các heuristic OpenCV chỉ ghi số ứng viên. Cần đối chiếu thủ công trước khi dùng chúng làm nhãn.',
                  '- Bản `c01` và `c02` dành cho thử nghiệm riêng. Giữ job đo IAA độc lập và giữ nguyên XML của từng người.',
                  '- AutoQC kiểm kỹ thuật và phát tín hiệu cần review. Chưa đo độ chính xác, tỷ lệ giữ/sửa/xoá hoặc IAA.', ''])
    save_text(REPORTS / 'prelabel_report.md', '\n'.join(parts))


def qc_all(clips):
    rows = {clip: validate(xml_path(clip), SCHEMA, sizes)[0] for clip, (_, sizes) in clips.items()}
    levels = Counter(row['status'] for row in rows.values())
    status = 'ERROR' if levels['ERROR'] else 'WARNING' if levels['WARNING'] else 'PASS'
    report = dict(status=status, frames=sum(len(files) for files, _ in clips.values()), clips=rows)
    save_json(REPORTS / 'qc_report.json', report)
    lines = ['# AutoQC', '', f'**{status}** · {len(rows)} clip · {report["frames"]} frame', '',
             'Số frame có nhãn dùng nội suy xấp xỉ để rà nhanh. WARNING cần người gán kiểm tra trên CVAT.', '']
    for clip, row in rows.items():
        lines += [f'## {clip} · {row["status"]}', '',
                  '| Lớp | Track | Nhãn theo frame |', '|---|---:|---:|']
        lines += [f'| {label} | {n} | {row["frame_labels"][label]} |' for label, n in row['tracks'].items()]
        lines += [''] + [f'- **{i["level"]} {i["code"]}** · {i["message"]}' for i in row['issues']] + ['']
    save_text(REPORTS / 'qc_report.md', '\n'.join(lines))
    print(f'AutoQC: {status}, {dict(levels)}')
    return status


def previews(clips, source_dir=OUTPUT, preview_dir=PREVIEWS):
    for clip, (files, sizes) in clips.items():
        qc, frames = validate(source_dir / xml_path(clip).name, SCHEMA, sizes)
        if qc['status'] == 'ERROR':
            raise ValueError(f'{clip}: preview requires valid XML')
        directory = preview_dir / clip
        directory.mkdir(parents=True, exist_ok=True)
        for i, file in enumerate(files):
            with Image.open(file) as image:
                overlay = image.convert('RGB')
            draw = ImageDraw.Draw(overlay)
            for tid, label, kind, geom, _ in frames[i]:
                color = COLORS[label]
                if kind == 'box':
                    draw.rectangle(geom, outline=color, width=3)
                    anchor = geom[:2]
                else:
                    points = [tuple(p) for p in geom]
                    draw.line(points + points[:1] if kind == 'polygon' else points, fill=color, width=3)
                    anchor = points[0]
                draw.text(anchor, f'{label} #{tid}', fill=color, stroke_width=2, stroke_fill='black')
            note = ' | IAA EXPERIMENT ONLY' if clip in OVERLAP else ''
            draw.text((12, 12), f'{clip} | CVAT frame {i:02d}{note}', fill='white', stroke_width=2, stroke_fill='black')
            overlay.save(directory / f'frame_{i + 1:03d}.jpg', quality=88)
        print(f'{clip}: {len(files)} previews')


def export(clips):
    if qc_all(clips) == 'ERROR':
        raise ValueError('ZIP refused because at least one XML failed AutoQC.')

    def archive(temp):
        with ZipFile(temp, 'w', ZIP_DEFLATED) as bundle:
            for clip in CLIPS:
                path = xml_path(clip)
                bundle.write(path, path.name)
        with ZipFile(temp) as bundle:
            if bundle.testzip() or set(bundle.namelist()) != {xml_path(clip).name for clip in CLIPS}:
                raise ValueError('Archive verification failed')
            for clip in CLIPS:
                path = xml_path(clip)
                if bundle.read(path.name) != path.read_bytes():
                    raise ValueError(f'{path.name}: archive entry differs from checked XML')

    atomic_write(ARCHIVE, archive)
    print(ARCHIVE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check', 'run', 'qc', 'preview', 'export', 'all'))
    parser.add_argument('--clips', choices=CLIPS, nargs='+', help='limit run or preview')
    parser.add_argument('--device', choices=('auto', 'cpu', 'cuda'), default='auto')
    parser.add_argument('--yolo', type=Path, help='optional local COCO weights for missing boxes')
    parser.add_argument('--lane', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--crosswalk', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    if args.clips and args.command not in ('run', 'preview'):
        parser.error('--clips applies only to run or preview')
    if args.yolo and not args.yolo.is_file():
        parser.error('--yolo must point to an existing local model file')
    try:
        clips = inspect_frames()
        chosen = {clip: clips[clip] for clip in dict.fromkeys(args.clips or CLIPS)}
        if args.command == 'check':
            print(json.dumps(environment(), indent=2))
            errors = 0
            for clip, (_, sizes) in clips.items():
                report, _ = validate(ROOT / 'prelabel' / f'teamQ_{clip}_prelabel.xml', SCHEMA, sizes)
                errors += report['status'] == 'ERROR'
                print(f'{clip}: {len(sizes)} frame {sizes[0]}, source {report["status"]}, {report["tracks"]}')
                for issue in report['issues']:
                    print(f'  {issue["level"]} {issue["code"]}: {issue["message"]}')
            return int(errors > 0)
        if args.command in ('run', 'all'):
            env = environment()
            summary = load_summary()
            summary['environment'] = env
            for clip, inputs in chosen.items():
                if run_clip(clip, inputs, args, summary, env):
                    write_summary(summary)
        if args.command == 'qc':
            return int(qc_all(clips) == 'ERROR')
        if args.command in ('preview', 'all'):
            previews(chosen)
        if args.command in ('export', 'all'):
            export(clips)
    except (OSError, ValueError, ImportError, RuntimeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
