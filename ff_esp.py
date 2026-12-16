import argparse
from offsets import load

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=("probe", "esp"))
ap.add_argument("--build", default="ffmax_2_136_1")
a = ap.parse_args()
O = load(a.build)
