"""One colour for each thing drawn, the same in every view.

| Thing | Colour |
| --- | --- |
| Physics ribbon (predicted) | yellow |
| Trailing-chain ribbon (predicted) | pink |
| Path memory: the last ribbon-length of the tip's path | blue |
| Ribbon read from a video | green |
| Stick tip | white |
| Stick | red |
| Tip path | grey; in the arm view, purple where the joints hold the tip back most, through to cyan where it is freest |
| Ribbon hanging still at the start (arm view) | dark grey |
| Arm drawn as lines, when the real shape is not fetched | light grey |
"""
PHYSICS = [255, 200, 40]
CHAIN = [255, 60, 200]
MEMORY = [70, 130, 255]
READ = [60, 220, 120]
TIP = [255, 255, 255]
STICK = [235, 60, 50]
PATH = [110, 110, 110]
PATH_SLOW, PATH_FREE = [130, 70, 200], [70, 225, 230]
HANGING = [80, 80, 80]
ARM_LINES = [200, 200, 200]
