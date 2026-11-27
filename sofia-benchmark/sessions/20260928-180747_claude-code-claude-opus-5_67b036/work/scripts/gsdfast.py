#!/usr/bin/env python
"""Cheap random access to a GSD trajectory via the low-level gsd.fl reader.

Why this exists: gsd.hoomd's `traj[i].configuration.step` decodes a whole
Frame object.  Building the (file, frame, step) index of a 10,000-frame,
120 MB trajectory that way reads and decodes every particle array in the file;
on the shared login node that took long enough to get the analysis killed part
way through.  Reading just the `configuration/step` chunk is milliseconds per
frame.

Only the chunks the arrest analysis actually needs are exposed: the step, the
box, the positions and the image flags.

Chunks whose value does not change are written once, in frame 0, and omitted
from later frames, so every read falls back to frame 0 when the chunk is
absent from frame i.  That is GSD's documented default-value behaviour, not a
workaround.
"""
import numpy as np
import gsd.fl

STEP = 'configuration/step'
BOX = 'configuration/box'
POS = 'particles/position'
IMG = 'particles/image'


class Reader:
    """Context manager over one .gsd file."""

    def __init__(self, path):
        self.path = path
        self._f = None

    def __enter__(self):
        self._f = gsd.fl.open(name=self.path, mode='r')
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

    def image(self, i):
        try:
            return np.asarray(self._chunk(i, IMG), dtype=np.float64)
        except KeyError:
            return None
