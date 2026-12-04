"""Synthetic self-test suite for K5-L2-Lab-Day20-NguyenVanQuang-2A202603200 tools."""

from __future__ import annotations

import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_tracks  # noqa: E402
import cvat_xml  # noqa: E402
import gold_compare  # noqa: E402
import iaa_video  # noqa: E402
import make_clips  # noqa: E402
import prelabel_acceptance  # noqa: E402


def _write_cvat_xml(path: Path, tracks: list[dict]) -> None:
    """Write a minimal CVAT Video 1.1 XML file from a list of track dicts."""
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    for tr in tracks:
        t_el = ET.SubElement(root, "track", id=str(tr["id"]), label=tr["label"])
        for sh in tr["shapes"]:
            stype = sh["type"]
            attrs = {
                "frame": str(sh["frame"]),
                "occluded": "1" if sh.get("occluded") else "0",
                "outside": "1" if sh.get("outside") else "0",
                "keyframe": "1",
            }
            if stype == "box":
                x1, y1, x2, y2 = sh["coords"]
                attrs.update({"xtl": f"{x1}", "ytl": f"{y1}", "xbr": f"{x2}", "ybr": f"{y2}"})
            else:
                pts = ";".join(f"{x},{y}" for x, y in sh["coords"])
                attrs["points"] = pts
            s_el = ET.SubElement(t_el, stype, **attrs)
            for k, v in sh.get("attrs", {}).items():
                a_el = ET.SubElement(s_el, "attribute", name=k)
                a_el.text = str(v)
    tree = ET.ElementTree(root)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def _write_qc_csv(path: Path, rows: list[dict]) -> None:
    fieldnames = ["sample_id", "clip", "frame", "track_id", "label", "qc_code", "severity", "status", "note"]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


class TestGeometryAndMetrics(unittest.TestCase):
    def test_box_and_polygon_iou(self) -> None:
        self.assertAlmostEqual(cvat_xml.box_iou([(0, 0), (10, 10)], [(0, 0), (10, 10)]), 1.0)
        self.assertAlmostEqual(cvat_xml.box_iou([(0, 0), (10, 10)], [(20, 20), (30, 30)]), 0.0)

        sq_a = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        sq_b = [(5.0, 0.0), (15.0, 0.0), (15.0, 10.0), (5.0, 10.0)]
        # Intersection = 50, Union = 150 -> IoU = 1/3
        self.assertAlmostEqual(cvat_xml.polygon_iou(sq_a, sq_b, num_rows=100), 1.0 / 3.0, places=2)

    def test_polyline_deviation(self) -> None:
        line_a = [(100.0, 0.0), (100.0, 100.0)]
        line_b = [(103.0, 0.0), (103.0, 100.0)]
        dev = cvat_xml.polyline_row_deviation(line_a, line_b)
        self.assertIsNotNone(dev)
        self.assertAlmostEqual(dev, 3.0, places=2)

    def test_cohens_kappa_and_flicker(self) -> None:
        self.assertAlmostEqual(cvat_xml.cohens_kappa(["red", "green"], ["red", "green"]), 1.0)
        k_partial = cvat_xml.cohens_kappa(
            ["red", "red", "green", "green"],
            ["red", "green", "green", "green"],
        )
        self.assertIsNotNone(k_partial)
        self.assertAlmostEqual(k_partial, 0.5, places=4)

        # [red, red, red, green, red, green, green, green] -> 3 transitions, 2 distinct -> 2 flickers
        flickers, transitions = cvat_xml.count_attribute_flickers(
            ["red", "red", "red", "green", "red", "green", "green", "green"]
        )
        self.assertEqual(transitions, 3)
        self.assertEqual(flickers, 2)

        flickers_ok, _ = cvat_xml.count_attribute_flickers(["red", "red", "green", "green"])
        self.assertEqual(flickers_ok, 0)


class TestIAAVideo(unittest.TestCase):
    def test_f1_20_vs_16_with_12_matches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p_a = Path(tmp) / "a.xml"
            p_b = Path(tmp) / "b.xml"
            tracks_a = [
                {
                    "id": str(i),
                    "label": "traffic_sign",
                    "shapes": [{"type": "box", "frame": 0, "coords": [i * 30, 0, i * 30 + 20, 20]}],
                }
                for i in range(20)
            ]
            # 12 matching boxes + 4 non-overlapping extra boxes
            tracks_b = [
                {
                    "id": str(i),
                    "label": "traffic_sign",
                    "shapes": [{"type": "box", "frame": 0, "coords": [i * 30, 0, i * 30 + 20, 20]}],
                }
                for i in range(12)
            ] + [
                {
                    "id": str(100 + j),
                    "label": "traffic_sign",
                    "shapes": [{"type": "box", "frame": 0, "coords": [j * 30, 100, j * 30 + 20, 120]}],
                }
                for j in range(4)
            ]
            _write_cvat_xml(p_a, tracks_a)
            _write_cvat_xml(p_b, tracks_b)

            rep = iaa_video.evaluate_files([p_a, p_b], iou_thresh=0.5)
            self.assertAlmostEqual(rep["summary"]["mean_f1"], 0.6667, places=2)

    def test_id_switch_and_polyline_dev(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p_a = Path(tmp) / "a.xml"
            p_b = Path(tmp) / "b.xml"
            _write_cvat_xml(
                p_a,
                [
                    {
                        "id": "1",
                        "label": "lane",
                        "shapes": [
                            {"type": "polyline", "frame": 0, "coords": [(100, 0), (100, 100)], "attrs": {"color": "white"}},
                            {"type": "polyline", "frame": 1, "coords": [(100, 0), (100, 100)], "attrs": {"color": "white"}},
                        ],
                    }
                ],
            )
            # Annotator B switches track ID from 10 -> 11 at frame 1
            _write_cvat_xml(
                p_b,
                [
                    {
                        "id": "10",
                        "label": "lane",
                        "shapes": [{"type": "polyline", "frame": 0, "coords": [(103, 0), (103, 100)], "attrs": {"color": "white"}}],
                    },
                    {
                        "id": "11",
                        "label": "lane",
                        "shapes": [{"type": "polyline", "frame": 1, "coords": [(103, 0), (103, 100)], "attrs": {"color": "white"}}],
                    },
                ],
            )
            rep = iaa_video.evaluate_files([p_a, p_b])
            self.assertEqual(rep["summary"]["total_id_switches"], 1)
            self.assertAlmostEqual(rep["summary"]["mean_polyline_dev_px"], 3.0, places=2)


class TestPrelabelAcceptance(unittest.TestCase):
    def test_accept_edit_delete_missed_and_id_switch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pre = Path(tmp) / "pre.xml"
            rev = Path(tmp) / "rev.xml"
            _write_cvat_xml(
                pre,
                [
                    {
                        "id": "p1",
                        "label": "traffic_light",
                        "shapes": [
                            {"type": "box", "frame": 0, "coords": [10, 10, 50, 50], "attrs": {"color": "red"}},
                            {"type": "box", "frame": 1, "coords": [10, 10, 50, 50], "attrs": {"color": "red"}},
                        ],
                    },
                    {
                        "id": "p2",
                        "label": "traffic_sign",
                        "shapes": [
                            {"type": "box", "frame": 0, "coords": [100, 10, 140, 50], "attrs": {"group": "warning"}},
                            {"type": "box", "frame": 1, "coords": [100, 10, 140, 50], "attrs": {"group": "warning"}},
                        ],
                    },
                    {
                        "id": "p3",
                        "label": "traffic_sign",
                        "shapes": [{"type": "box", "frame": 0, "coords": [300, 300, 340, 340]}],
                    },
                    {
                        "id": "p2_split",
                        "label": "traffic_sign",
                        "shapes": [{"type": "box", "frame": 2, "coords": [100, 10, 140, 50], "attrs": {"group": "prohibition"}}],
                    },
                ],
            )
            _write_cvat_xml(
                rev,
                [
                    {
                        "id": "r1",
                        "label": "traffic_light",
                        "shapes": [
                            {"type": "box", "frame": 0, "coords": [10, 10, 50, 50], "attrs": {"color": "red"}},
                            {"type": "box", "frame": 1, "coords": [10, 10, 50, 50], "attrs": {"color": "red"}},
                        ],
                    },
                    {
                        "id": "r2",
                        "label": "traffic_sign",
                        "shapes": [
                            {"type": "box", "frame": 0, "coords": [100, 10, 140, 50], "attrs": {"group": "prohibition"}},
                            {"type": "box", "frame": 1, "coords": [100, 10, 140, 50], "attrs": {"group": "prohibition"}},
                            {"type": "box", "frame": 2, "coords": [100, 10, 140, 50], "attrs": {"group": "prohibition"}},
                        ],
                    },
                    {
                        "id": "r_missed",
                        "label": "lane",
                        "shapes": [{"type": "polyline", "frame": 0, "coords": [(200, 0), (200, 100)]}],
                    },
                ],
            )

            rep = prelabel_acceptance.evaluate_prelabel(pre, rev)
            t = rep["totals"]
            self.assertEqual(t["accept"], 1)
            self.assertEqual(t["edit"], 1)
            self.assertEqual(t["delete"], 2)  # p3 + p2_split (secondary fragment not primary-matched)
            self.assertEqual(t["missed"], 1)
            self.assertEqual(t["prelabel_id_switches"], 1)


class TestCheckTracks(unittest.TestCase):
    def test_qcv_21_to_24(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "qc.xml"
            _write_cvat_xml(
                p,
                [
                    {
                        "id": "1",
                        "label": "traffic_light",
                        "shapes": [
                            {"type": "box", "frame": 0, "coords": [10, 10, 30, 30], "attrs": {"color": "red"}},
                            {"type": "box", "frame": 1, "coords": [10, 10, 30, 30], "attrs": {"color": "green"}},
                            {"type": "box", "frame": 2, "coords": [10, 10, 30, 30], "attrs": {"color": "red"}},
                        ],
                    },
                    {
                        "id": "2",
                        "label": "lane",
                        "shapes": [
                            {"type": "polyline", "frame": 0, "coords": [(100, 0), (100, 100)]},
                            {"type": "polyline", "frame": 1, "coords": [(115, 0), (115, 100)]},  # 15px jump -> QCV-23
                            {"type": "polyline", "frame": 4, "coords": [(115, 0), (115, 100)]},  # gap without occluded -> QCV-24
                        ],
                    },
                    {
                        "id": "3",
                        "label": "traffic_sign",
                        "shapes": [{"type": "box", "frame": 1, "coords": [200, 10, 230, 40]}],  # stray 1-frame -> QCV-24
                    },
                    {
                        "id": "4",
                        "label": "traffic_sign",
                        "shapes": [
                            {"type": "box", "frame": 0, "coords": [300, 10, 340, 50]},
                            {"type": "box", "frame": 1, "coords": [500, 200, 540, 240]},  # teleport -> QCV-21
                        ],
                    },
                ],
            )
            rep = check_tracks.check_annotation_tracks(p, jump_px=10.0)
            c = rep["counts_by_code"]
            self.assertGreaterEqual(c["QCV-21"], 1)
            self.assertGreaterEqual(c["QCV-22"], 1)
            self.assertGreaterEqual(c["QCV-23"], 1)
            self.assertGreaterEqual(c["QCV-24"], 2)


class TestGoldCompareAndRules(unittest.TestCase):
    def test_all_five_decision_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gold = Path(tmp) / "gold.xml"
            ann = Path(tmp) / "ann.xml"
            _write_cvat_xml(
                gold,
                [{"id": "1", "label": "traffic_sign", "shapes": [{"type": "box", "frame": 0, "coords": [0, 0, 20, 20]}]}],
            )
            _write_cvat_xml(
                ann,
                [{"id": "1", "label": "traffic_sign", "shapes": [{"type": "box", "frame": 0, "coords": [0, 0, 20, 20]}]}],
            )

            def make_rows(n: int, sev_list: list[str], status_list: list[str] | None = None) -> list[dict]:
                out = []
                for i in range(n):
                    out.append(
                        {
                            "sample_id": f"S-{i+1}",
                            "clip": "clip_02",
                            "frame": "f01",
                            "track_id": "1",
                            "label": "lane",
                            "qc_code": "OK" if sev_list[i] == "ok" else "QCV-21",
                            "severity": sev_list[i],
                            "status": status_list[i] if status_list else "closed",
                            "note": "",
                        }
                    )
                return out

            qc_path = Path(tmp) / "qc.csv"

            # 1. < 60 samples -> NEED_MORE_SAMPLES
            _write_qc_csv(qc_path, make_rows(30, ["ok"] * 30))
            self.assertEqual(gold_compare.evaluate_gold_and_qa(gold, [ann], qc_path)["decision"], "NEED_MORE_SAMPLES")

            # 2. >= 1 critical -> Rework
            _write_qc_csv(qc_path, make_rows(60, ["nặng"] + ["ok"] * 59))
            self.assertEqual(gold_compare.evaluate_gold_and_qa(gold, [ann], qc_path)["decision"], "Rework")

            # 3. major > 5% (4/60 = 6.7%) -> Rework
            _write_qc_csv(qc_path, make_rows(60, ["chính"] * 4 + ["ok"] * 56))
            self.assertEqual(gold_compare.evaluate_gold_and_qa(gold, [ann], qc_path)["decision"], "Rework")

            # 4. open ambiguous -> Hold
            _write_qc_csv(qc_path, make_rows(60, ["ok"] * 60, ["hold"] + ["closed"] * 59))
            self.assertEqual(gold_compare.evaluate_gold_and_qa(gold, [ann], qc_path)["decision"], "Hold")

            # 5. <= 5% major (3/60 = 5.0%), 0 critical, 0 open -> Release
            _write_qc_csv(qc_path, make_rows(60, ["chính"] * 3 + ["ok"] * 57))
            rep = gold_compare.evaluate_gold_and_qa(gold, [ann], qc_path, team="Nhóm 1")
            self.assertEqual(rep["decision"], "Release")
            self.assertAlmostEqual(rep["summary_vs_gold"]["mean_f1"], 1.0)


class TestMakeClipsAndCLISmoke(unittest.TestCase):
    def test_command_builders(self) -> None:
        cut_cmd = make_clips.build_cut_cmd("in.mp4", start="00:00:10", output_path="out.mp4")
        self.assertEqual(
            cut_cmd,
            ["ffmpeg", "-y", "-ss", "00:00:10", "-t", "10.0", "-i", "in.mp4", "-vf", "fps=5,scale=1280:-2", "-an", "-c:v", "libx264", "-crf", "20", "out.mp4"],
        )
        probe_cmd = make_clips.build_probe_cmd("in.mp4")
        self.assertEqual(probe_cmd[0], "ffprobe")
        cs_cmd = make_clips.build_contact_sheet_cmd("in.mp4", "sheet.jpg")
        self.assertIn("tile=5x2", " ".join(cs_cmd))

    def test_cli_subprocess_smoke(self) -> None:
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "a.xml"
            p2 = Path(tmp) / "b.xml"
            qc = Path(tmp) / "qc.csv"
            _write_cvat_xml(p1, [{"id": "1", "label": "lane", "shapes": [{"type": "polyline", "frame": 0, "coords": [(10, 0), (10, 50)]}]}])
            _write_cvat_xml(p2, [{"id": "1", "label": "lane", "shapes": [{"type": "polyline", "frame": 0, "coords": [(11, 0), (11, 50)]}]}])
            _write_qc_csv(
                qc,
                [
                    {"sample_id": f"S-{i}", "clip": "c1", "frame": "f0", "track_id": "1", "label": "lane", "qc_code": "OK", "severity": "ok", "status": "closed", "note": ""}
                    for i in range(60)
                ],
            )

            cmds = [
                [sys.executable, str(SCRIPTS_DIR / "iaa_video.py"), str(p1), str(p2)],
                [sys.executable, str(SCRIPTS_DIR / "prelabel_acceptance.py"), "--prelabel", str(p1), "--reviewed", str(p2)],
                [sys.executable, str(SCRIPTS_DIR / "check_tracks.py"), str(p1)],
                [sys.executable, str(SCRIPTS_DIR / "gold_compare.py"), "--gold", str(p1), "--annotators", str(p2), "--qc", str(qc)],
                [sys.executable, str(SCRIPTS_DIR / "make_clips.py"), "cut", "raw.mp4", "--start", "0", "--output", "clip.mp4", "--dry-run"],
            ]
            for cmd in cmds:
                proc = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 0, msg=f"Command failed: {cmd}\n{proc.stderr}")


if __name__ == "__main__":
    unittest.main()
