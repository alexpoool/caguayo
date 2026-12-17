#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Punto de entrada único para ejecutar los ocho bloques de Fase 1."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
runpy.run_path(str(HERE / "ejecutar_fase1_integral.py"), run_name="__main__")
