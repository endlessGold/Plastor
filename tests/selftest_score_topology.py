# R-122: mh score reports topology for closed and open analytic meshes.
"""Run with python3 after cargo build --release in rust/."""

import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
MH = ROOT / "rust" / "target" / "release" / ("mh.exe" if os.name == "nt" else "mh")


def sphere(rows=8, sectors=12):
    radius, height = 0.075, 0.25
    vertices = [(0, 0, height + radius)]
    for row in range(1, rows):
        theta = math.pi * row / rows
        for sector in range(sectors):
            phi = math.tau * sector / sectors
            radial = radius * math.sin(theta)
            vertices.append((radial * math.cos(phi), radial * math.sin(phi),
                             height + radius * math.cos(theta)))
    vertices.append((0, 0, height - radius))
    faces = []
    for sector in range(sectors):
        nxt = (sector + 1) % sectors
        faces.append((0, 1 + sector, 1 + nxt))
        for ring in range(rows - 2):
            a, b = 1 + ring * sectors + sector, 1 + ring * sectors + nxt
            faces.extend(((a, a + sectors, b), (b, a + sectors, b + sectors)))
        last = 1 + (rows - 2) * sectors
        faces.append((len(vertices) - 1, last + nxt, last + sector))
    return vertices, faces


def torus(rings=12, slices=8):
    vertices, faces = [], []
    for ring in range(rings):
        u = math.tau * ring / rings
        for sector in range(slices):
            v = math.tau * sector / slices
            radial = 0.08 + 0.03 * math.cos(v)
            vertices.append((radial * math.cos(u), radial * math.sin(u),
                             0.25 + 0.03 * math.sin(v)))
            a = ring * slices + sector
            b = ((ring + 1) % rings) * slices + sector
            c = ring * slices + (sector + 1) % slices
            d = ((ring + 1) % rings) * slices + (sector + 1) % slices
            faces.extend(((a, b, c), (c, b, d)))
    return vertices, faces


def mh(tool, args, expected):
    run = subprocess.run([str(MH), tool, json.dumps(args)], cwd=ROOT, text=True,
                         encoding="utf-8", capture_output=True)
    if run.returncode != expected:
        raise AssertionError(f"mh {tool}: exit {run.returncode}: {run.stdout} {run.stderr}")
    return json.loads(run.stdout)["요약"]


class ScoreTopology(unittest.TestCase):
    def test_closed_sphere_punctured_sphere_and_torus(self):
        sphere_vertices, sphere_faces = sphere()
        cases = [
            ("sphere", sphere_vertices, sphere_faces, True, 2),
            ("punctured sphere", sphere_vertices, sphere_faces[1:], False, 1),
            ("torus", *torus(), True, 0),
        ]
        with TemporaryDirectory(prefix="mh-topology-") as scratch:
            root = Path(scratch)
            mh("bundle", {"out": str(root / "tasks"), "prefix": "topology",
                          "start": 1000, "count": 1}, 0)
            task = root / "tasks" / "topology_1000"
            obj = root / "shape.obj"
            for name, vertices, faces, closed, euler in cases:
                with self.subTest(shape=name):
                    with obj.open("w", encoding="utf-8") as out:
                        for x, y, z in vertices:
                            print(f"v {x:.8f} {y:.8f} {z:.8f}", file=out)
                        for a, b, c in faces:
                            print(f"f {a + 1} {b + 1} {c + 1}", file=out)
                    report = mh("score", {"frame": str(task / "meta.json"), "obj": str(obj),
                                          "truth": str(task / "truth_all.npz")}, 2)
                    self.assertEqual(report["몸_수"], 1)
                    self.assertIs(report["닫힘"], closed)
                    self.assertEqual(report["오일러"], euler)


if __name__ == "__main__":
    unittest.main()
