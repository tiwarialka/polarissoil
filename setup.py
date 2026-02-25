#
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

from __future__ import print_function
from setuptools import setup, find_packages
# from distutils.core import setup
import os
import stat
import shutil
import platform
import sys
import site
import glob


# -- file paths --
long_description="""Creating the Soil Data"""
setup(
    name='polarissoil',
    version='100.100.100',
    description='A python implementation to process Polaris Soil',
    long_description=long_description,
    url='https://github.com/tiwari13',
    author='',
    author_email='',
    license='MIT',
    keywords='',
    install_requires=[''],
    package_dir={"": "lib"},
    packages=find_packages("lib"),
)
