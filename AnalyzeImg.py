"""Compare area fraction in the rendered sections with the volume fraction
written by RandSphereGen.py.

    python AnalyzeImg.py pics
"""
import argparse
import os

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image


def area_fraction(path, thresh=128):
    # sections render black on a white slab
    img = np.asarray(Image.open(path).convert("L"))
    return np.mean(img < thresh)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", help="output folder of RandSphereGen.py")
    folder = p.parse_args().folder

    volfrac = np.loadtxt(os.path.join(folder, "volfrac"), ndmin=1)
    areafrac = np.array([area_fraction(os.path.join(folder, "img%d.png" % i))
                         for i in range(len(volfrac))])

    error = 100 * np.abs(volfrac - areafrac) / volfrac
    mean_error = 100 * abs(volfrac.mean() - areafrac.mean()) / volfrac.mean()
    print("images: %d" % len(volfrac))
    print("volume fraction: mean %.4f, sigma %.4f" % (volfrac.mean(), volfrac.std()))
    print("area fraction:   mean %.4f, sigma %.4f" % (areafrac.mean(), areafrac.std()))
    print("error of the means: %.2f%%" % mean_error)

    plt.hist(error, bins=20, label="Error of the means: %.2f%%" % mean_error)
    plt.xlabel("% error")
    plt.ylabel("Frequency")
    plt.title("Error in area fraction (vf mean: %.3f, sigma: %.3f)"
              % (volfrac.mean(), volfrac.std()))
    plt.legend()
    plt.savefig(os.path.join(folder, "error_hist.png"))
    plt.show()


if __name__ == "__main__":
    main()
