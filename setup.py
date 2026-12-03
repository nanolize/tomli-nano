import os

from setuptools import setup

ext_modules = []
if os.environ.get("TOMLI_USE_MYPYC") == "1":
    import glob

    from mypyc.build import mypycify

    ext_modules = mypycify(glob.glob("src/**/*.py", recursive=True))

setup(ext_modules=ext_modules)
