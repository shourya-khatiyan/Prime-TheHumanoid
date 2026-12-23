"""Writes view.html: the real CAD parts in a web page, with see-through, exploded and open-door views.

Run after gen_gun.py (it reads the stored parts). Drag to turn, scroll to zoom.
"""
import base64
import json
import math
import os

import numpy as np

import gen_gun as G
import parts as P
from cadkit import occ

names = {}
for line in open(os.path.join(G.HERE, "names.json"), encoding="utf-8"):
    names.update(json.loads(line))
EXPL = {"P01": (0, 0, 90), "P02": (0, 0, -90), "P03": (0, 70, 0), "P04": (0, -40, 90), "P05": (0, 70, 0), "P06": (-90, -90, 0), "P07": (0, -110, -60), "P08": (0, -110, 110),
        "P09": (-110, 150, 0), "P10": (0, 150, 0), "P11": (0, 230, 0), "P12": (100, 150, 0), "P13": (270, 150, 0), "P14": (50, 210, 0), "P15": (0, -60, 0), "P16": (95, -290, 0), "P28": (0, 150, 60), "P29": (0, 150, -60), "P30": (0, 0, -130),
        "P17": (-10, -80, 0), "P18": (-40, -110, 0), "P19": (0, 0, 60), "P20": (0, 0, 170), "P21": (0, 0, -150), "P22": (110, 0, 0), "P23": (180, 0, 0), "P24": (240, 0, 0),
        "P25": (-110, 0, 0), "P26": (-60, 0, 0), "P27": (-80, -40, 0), "S02": (-170, 0, 0), "B01": (0, -110, 30), "B02": (-20, -110, 30), "B07": (60, -200, 0),
        "P31": (175, 150, 0), "B06": (175, 150, 0), "B13": (175, 150, 0)}
data = []
for k, (name, mat) in names.items():
    v, t = occ.tessellate(G.load(os.path.join(G.CACHE, k + ".brep")), 0.08, 0.3)
    data.append(dict(k=k, n=name, c=G.COLORS[mat], m=mat, e=EXPL.get(k, (0, 0, 0)),
                     v=base64.b64encode(np.asarray(v, "<f4").tobytes()).decode(), t=base64.b64encode(np.asarray(t, "<u4").tobytes()).decode()))
hinge = dict(can=[P.HINGE_C, 0.0], top=list(P.HINGE_L))
page = open(os.path.join(G.HERE, "view_template.html"), encoding="utf-8").read()
page = page.replace("/*DATA*/", "const DATA=" + json.dumps(data) + ";const HINGE=" + json.dumps(hinge) + ";")
open(os.path.join(G.HERE, "view.html"), "w", encoding="utf-8").write(page)
print(round(len(page) / 1e6, 1), "MB")
