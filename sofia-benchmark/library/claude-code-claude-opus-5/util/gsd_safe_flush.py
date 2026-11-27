#!/usr/bin/env python
"""Flush a hoomd.write.GSD safely.

hoomd 4.2.1 raises

    RuntimeError: The GSD file is unavailable until the simulation runs for
                  0 or more steps.

if flush() is called before the writer has been attached, i.e. before the
first sim.run().  The gelation loop inspects the state at k = 0 BEFORE any
run, so a naive periodic flush dies on the very first iteration.  Flushing is
only a convenience -- it is what lets the partial trajectory be analysed while
the job is still in the queue -- so a failure to flush must never kill a
multi-hour run.
"""


def safe_flush(writer):
    """Flush if the writer is attached; report and continue if it is not."""
    try:
        writer.flush()
        return True
    except RuntimeError:
        return False
