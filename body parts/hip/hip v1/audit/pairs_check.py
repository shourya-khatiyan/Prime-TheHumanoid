"""Exact boolean gap/overlap on the key interfaces (source of the overlap volumes in actuator_specs.md section 7).

Run with a CadQuery/OCP python:  python pairs_check.py <step> > pairs_check.txt
"""
import sys, cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
S=cq.importers.importStep(sys.argv[1]).solids().vals()
P=[(37,50),(37,40),(4,53),(101,3),(100,3),(91,111),(90,111),(110,3),(110,111),(8,2),(8,1),(135,0),(135,1),(136,137),(5,137),(4,5),(41,0),(42,41),(42,0),(38,35),(38,37),(39,36),(39,37),(40,41),(54,51),(55,54),(55,53),(71,53),(71,54),(90,53),(100,53),(123,111),(129,123),(3,2),(6,2),(6,137),(7,6),(136,6),(137,2),(0,1),(41,1),(41,135),(53,111),(53,3),(4,3),(5,3),(111,50),(37,3),(35,41),(36,3),(36,8),(35,8),(42,3),(110,37),(111,37),(51,111),(52,3),(52,110),(51,110),(129,52),(123,3),(137,7),(136,7),(5,2),(0,41),(1,2),(112,110),(112,3),(112,111),(9,8),(9,2),(9,1),(42,36),(4,101),(53,101),(53,91),(91,50)]
for i,j in P:
    d=BRepExtrema_DistShapeShape(S[i].wrapped,S[j].wrapped); dist=d.Value()
    v=0.0
    if dist<1e-6 and not ({i,j}&{35,36,51,52}):
        c=BRepAlgoAPI_Common(S[i].wrapped,S[j].wrapped); p=GProp_GProps(); BRepGProp.VolumeProperties_s(c.Shape(),p); v=p.Mass()
    print(f'{i:3d}-{j:3d} gap {dist:8.3f} overlap {v:9.2f}',flush=True)
