# P0 +2V5/VCCAUX L4 feed trial

Status: **geometrically routed trial; canonical board unchanged**.

- Cluster rail vias: 9
- BGA VCCAUX vias: 9
- L4 segments: 80
- Total generated copper: 68.368 mm
- Longest BGA-to-tree branch: 13.900 mm
- Geometry: 0.10 mm width / 0.10 mm clearance
- Non-+2V5 via obstacles audited: 263

The trial keeps both GND planes untouched and routes only on L4.
Different-net L4 zones must refill around this tree. Promotion requires
zone-connectivity review, current-density/voltage-drop analysis, and a
fabricator confirmation that the 0.10/0.10 mm geometry is supported.
