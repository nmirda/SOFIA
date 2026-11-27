import sys
print("exe:", sys.executable)
print("cwd:", __import__("os").getcwd())
for p in sys.path:
    print("path:", repr(p))
try:
    import gsd.hoomd
    print("gsd OK", gsd.__file__)
except Exception as e:
    print("gsd FAIL", type(e).__name__, e)
