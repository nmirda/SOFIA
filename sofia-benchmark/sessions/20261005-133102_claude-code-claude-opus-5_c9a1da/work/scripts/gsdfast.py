#!/usr/bin/env python
"""Cheap random access to a GSD trajectory via the low-level gsd.fl reader.

Why this exists: gsd.hoomd's `traj[i].configuration.step` decodes a whole
Frame object.  Building the (file, frame, step) index of a 10,000-frame,
120 MB trajectory that way reads and decodes every particle array in the file;
on the shared login node that took long enough to get the analysis killed part
way through.  Reading just the `configuration/step` chunk is milliseconds per
frame.

Only the chunks the analysis actually needs are exposed: the step, the box, the
positions, the image flags, the diameters, and the per-frame log scalars.

GSD omits a chunk from a frame when its value has not changed, so every read
falls back to frame 0 when the chunk is absent from frame i.  That is GSD's
documented default-value behaviour, not a workaround.

bd-arrest-matched additions:
  * log_names() / log() / log_series(), so the FULL per-frame thermodynamic
    series can be read without decoding the particle arrays.  At N = 3000 and
    20,001 frames the particle arrays are 2.8 GB and the thermo series is
    3 MB; reading the latter should not cost the former.
  * image() now distinguishes "this trajectory has no image flags at all"
    (return None -- the MSD genuinely cannot be unwrapped) from "this FRAME
    omits them because they are still at their default of zero" (return
    zeros).  The reference equilibration trajectory is the second case: it
    omits particles/image from frame 0, where every image is zero, and writes
    it from frame 1 on.  Returning None there threw away a perfectly
    unwrappable trajectory and killed every row of an interim arrest table.
"""
import numpy as np
import gsd.fl

STEP = 'configuration/step'
BOX = 'configuration/box'
POS = 'particles/position'
IMG = 'particles/image'
DIAM = 'particles/diameter'


class Reader:
    """Context manager over one .gsd file."""

    def __init__(self, path):
        self.path = path
        self._f = None
        self._logmap = None
        self._has_img = None

    def __enter__(self):
        self._f = gsd.fl.open(name=self.path, mode='r')
        self._logmap = None
        self._has_img = None
        return self

    def __exit__(self, *exc):
        self._f.close()
        self._f = None
        return False

    @property
    def nframes(self):
        return int(self._f.nframes)

    def _chunk(self, frame, name):
        if self._f.chunk_exists(frame=frame, name=name):
            return self._f.read_chunk(frame=frame, name=name)
        if frame != 0 and self._f.chunk_exists(frame=0, name=name):
            return self._f.read_chunk(frame=0, name=name)
        raise KeyError(f'{name} absent from {self.path} frame {frame}')

    def step(self, i):
        try:
            return int(np.asarray(self._chunk(i, STEP)).ravel()[0])
        except KeyError:
            return 0

    def steps(self):
        return np.array([self.step(i) for i in range(self.nframes)],
                        dtype=np.int64)

    def box(self, i=0):
        return np.asarray(self._chunk(i, BOX), dtype=np.float64).ravel()[:3]

    def position(self, i):
        return np.asarray(self._chunk(i, POS), dtype=np.float64)

    def has_image(self):
        """True if particles/image appears anywhere in the file."""
        if self._has_img is None:
            self._has_img = bool(self._f.find_matching_chunk_names(IMG))
        return self._has_img

    def image(self, i):
        """Image flags at frame i, or None if the file has none at all.

        A frame that omits the chunk while the file has it elsewhere is GSD's
        default-value encoding, and the default for particles/image is zero.
        """
        try:
            return np.asarray(self._chunk(i, IMG), dtype=np.float64)
        except KeyError:
            if self.has_image():
                return np.zeros_like(self.position(i))
            return None

    def diameter(self, i=0):
        try:
            return np.asarray(self._chunk(i, DIAM), dtype=np.float64)
        except KeyError:
            return None

    # ------------------------------------------------------------------
    # per-frame log scalars
    # ------------------------------------------------------------------
    def log_names(self):
        """{short name -> full chunk name} for every log/ chunk in the file.

        The short name is the last path element, e.g.
        'log/md/compute/ThermodynamicQuantities/potential_energy' ->
        'potential_energy'.  Collisions would be ambiguous, so the full name
        is kept too and the first match wins.
        """
        if self._logmap is None:
            self._logmap = {}
            for full in self._f.find_matching_chunk_names('log/'):
                self._logmap.setdefault(full.split('/')[-1], full)
        return dict(self._logmap)

    def log(self, i, short):
        """First element of a log chunk at frame i, NaN if absent."""
        full = self.log_names().get(short)
        if full is None:
            return float('nan')
        if not self._f.chunk_exists(frame=i, name=full):
            return float('nan')
        arr = np.asarray(self._f.read_chunk(frame=i, name=full)).ravel()
        return float(arr[0]) if arr.size else float('nan')

    def log_series(self, shorts):
        """{short -> array over all frames} read without touching positions."""
        names = self.log_names()
        nf = self.nframes
        out = {s: np.full(nf, np.nan) for s in shorts}
        for s in shorts:
            full = names.get(s)
            if full is None:
                continue
            col = out[s]
            for i in range(nf):
                if self._f.chunk_exists(frame=i, name=full):
                    arr = np.asarray(self._f.read_chunk(frame=i, name=full)).ravel()
                    if arr.size:
                        col[i] = float(arr[0])
        return out
