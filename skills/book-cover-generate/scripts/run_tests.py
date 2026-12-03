#!/usr/bin/env python3
from __future__ import annotations
import os
import unittest

suite = unittest.TestLoader().discover('tests')
result = unittest.TextTestRunner(verbosity=2).run(suite)
os._exit(0 if result.wasSuccessful() else 1)
