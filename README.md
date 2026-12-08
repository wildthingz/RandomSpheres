# RandomSpheres

Is the area fraction of particles seen on a 2D cross-section a good estimate of their 3D volume fraction? This project checks that numerically. Blender packs random ellipsoids into a box, slices the box, and a Python script measures the slices.

<p align="center"><img src="images/img1.png" width="500"><br><i>Fig. 1: Randomly sized, non-overlapping ellipsoids packed in a box.</i></p>

## How it works

1. **Generate** (`RandSphereGen.py`, runs inside Blender)
   - Scatters ellipsoids with random semi-axes in a cube and pushes them apart until none overlap. Ellipsoids that can't find a free spot are dropped.
   - Records the exact **volume fraction** of the packing.
   - Cuts the cube with a thin slab at a uniformly random height and renders the section as a black-and-white image: black pixels are particle sections.

   <p align="center"><img src="images/img2.png" width="350"><br><i>Fig. 2: A rendered cross-section.</i></p>

2. **Analyze** (`AnalyzeImg.py`, plain Python)
   - Measures the **area fraction** of each image (share of black pixels).
   - Compares it with the volume fraction and plots the per-image error.

   <p align="center"><img src="images/img3.png" width="500"><br><i>Fig. 3: Per-image error over 100 sections (box half-width 2, semi-axes 0.1–1).</i></p>

## Results

The mean area fraction over 100 sections came within about 7% of the mean volume fraction, which is about one standard error at that sample size. That agrees with the [Delesse principle](https://en.wikipedia.org/wiki/Stereology): averaged over randomly placed sections, area fraction equals volume fraction.

A single section is a poor estimate. Per-image errors are often 50–100%, because one slice through a sparse packing may hit only a few particles, or none at all (the spike at 100% in Fig. 3).

## Usage

Requires [Blender](https://www.blender.org/download/) on your `PATH`.

```sh
# 1. Generate ellipsoids and render sections -> pics/img0.png ... and pics/volfrac
blender -b -P RandSphereGen.py -- --out pics --runs 50

# 2. Compare area fraction with volume fraction -> prints stats, saves pics/error_hist.png
pip install -r requirements.txt
python AnalyzeImg.py pics
```

### Options for `RandSphereGen.py`

| Option | Default | Meaning |
|---|---|---|
| `--out` | `pics` | Output folder |
| `--domain` | `2` | Half-width of the box |
| `--scale MIN MAX` | `0.1 1` | Range of ellipsoid semi-axes |
| `--runs` | `2` | Number of packings and sections to generate |
| `--count` | `200` | Ellipsoids to try to place per run |
| `--only-spheres` | off | Use spheres instead of ellipsoids |

## Tested with

- Blender 5.3 (should also work on 4.x, untested)
- Python 3.12

## License

MIT, see [LICENSE](LICENSE).
