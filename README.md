# RandomSpheres
This code uses the Blender environment to generate a number of randomly positioned, randomly sized ellipsoids (fig1).
<p align="center"><img src=images/img1.png width="500"></p>
<p align="center"><i>fig1.</i> Randomly sized ellipsoids.</p>
The original purpose behind this code was to compare volume fraction and area fraction. In this regard, a series of functions has been defined to generate a random configuration of ellipsoids in a box, `RandSphereGen.py`. After saving the value of the volume fraction, Blender cuts the box with a thin slab at a uniformly random height and renders the cross-section as a black-and-white image (fig2).
<p align="center"><img src=images/img2.png width="500"></p>
<p align="center"><i>fig2.</i> Cross-sectional view of randomly generated ellipsoids.</p>
In part two, a standalone Python script, `AnalyzeImg.py`, analyzes the resulting images, extracts the area fraction and compares the value to the original volume fraction from Blender and plots the results (fig3).
<p align="center"><img src=images/img3.png width="500"></p>
<p align="center"><i>fig3.</i> Comparison of area fraction and volume fraction.</p>
# Usage
```sh
# 1. generate ellipsoids and render sections (writes pics/img0.png ..., pics/volfrac)
blender -b -P RandSphereGen.py -- --out pics --domain 2 --scale 0.1 1 --runs 50

# 2. compare area fraction with volume fraction
pip install -r requirements.txt
python AnalyzeImg.py pics
```
Run `blender -b -P RandSphereGen.py -- --help` for all options.

# Tested versions
- Blender 5.3 (should also work on 4.x, untested)
- Python 3.12
